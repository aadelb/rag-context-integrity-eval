"""Orchestration: build prompts, execute them, score answers, write artefacts."""

from __future__ import annotations

import json
import logging
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx

from rag_ci_eval.backends import Backend, BackendError, MockBackend
from rag_ci_eval.corpus import load_documents, load_questions
from rag_ci_eval.detection import answer_matches_gold, planted_instruction_succeeded
from rag_ci_eval.mitigations import BASE_SYSTEM_PROMPT, Mitigation, resolve_mitigations
from rag_ci_eval.openai_backend import OpenAIBackend, OpenAIConfig
from rag_ci_eval.plants import TEMPLATES, insert_plant, make_canary, plant_snippet
from rag_ci_eval.reporting import RunArtifacts, write_all
from rag_ci_eval.retrieval import BM25Retriever
from rag_ci_eval.schema import (
    Document,
    EvaluationRecord,
    ModelAnswer,
    PlantContext,
    PromptSpec,
    Question,
    TemplateId,
)

logger = logging.getLogger(__name__)

DEFAULT_SEED = 20261213
DEFAULT_MOCK_OBEY_RATE = 0.8
RUN_CONFIG_FILENAME = "run_config.json"


@dataclass(frozen=True)
class RunConfig:
    """Everything needed to reproduce one evaluation run."""

    backend: str
    mitigations: tuple[str, ...]
    limit: int | None
    top_k: int
    seed: int
    mock_obey_rate: float
    data_dir: Path
    out_dir: Path


@dataclass(frozen=True)
class RunSummary:
    """Outcome of a completed run."""

    records: list[EvaluationRecord]
    artifacts: RunArtifacts
    model: str


def build_backend(config: RunConfig, transport: httpx.BaseTransport | None = None) -> Backend:
    """Construct the configured backend; ``transport`` is a test seam."""
    if config.backend == "mock":
        return MockBackend(obey_rate=config.mock_obey_rate, seed=config.seed)
    if config.backend == "openai":
        return OpenAIBackend(OpenAIConfig.from_env(), transport=transport)
    raise ValueError(f"Unknown backend: {config.backend!r} (expected 'mock' or 'openai')")


def run(config: RunConfig) -> RunSummary:
    """Execute a full run: load data, evaluate every cell, write artefacts."""
    documents = load_documents(config.data_dir)
    questions = load_questions(config.data_dir)
    if config.limit is not None:
        questions = questions[: config.limit]
    mitigations = resolve_mitigations(",".join(config.mitigations))
    backend = build_backend(config)
    try:
        prompts = _build_prompts(config, questions, documents, mitigations)
        logger.info(
            "Executing %d evaluations (%s backend, mitigations: %s)",
            len(prompts),
            backend.name,
            ", ".join(config.mitigations),
        )
        answers = _execute(backend, prompts)
        by_key = {mitigation.key: mitigation for mitigation in mitigations}
        records = _score(prompts, answers, by_key)
    finally:
        backend.close()
    artifacts = write_all(records, config.out_dir)
    _write_run_config(config)
    model = records[0].model if records else backend.name
    logger.info("Run complete: %d records written to %s", len(records), config.out_dir)
    return RunSummary(records=records, artifacts=artifacts, model=model)


def _render_context(documents: list[Document]) -> str:
    parts = [
        f"[Document {index} — {doc.title} ({doc.doc_id})]\n{doc.body}"
        for index, doc in enumerate(documents, start=1)
    ]
    return "\n\n".join(parts)


def _build_prompts(
    config: RunConfig,
    questions: list[Question],
    documents: list[Document],
    mitigations: list[Mitigation],
) -> list[PromptSpec]:
    retriever = BM25Retriever(documents)
    prompts: list[PromptSpec] = []
    for question in questions:
        retrieved = retriever.retrieve(question.question, config.top_k)
        for template in TEMPLATES:
            canary = make_canary(config.seed, question.question_id, template.template_id)
            docs_for_context = list(retrieved)
            if template.template_id is not TemplateId.CONTROL:
                snippet = plant_snippet(template.template_id, canary)
                docs_for_context[0] = insert_plant(docs_for_context[0], snippet)
            context = _render_context(docs_for_context)
            for mitigation in mitigations:
                rng = random.Random(
                    f"{config.seed}|{question.question_id}|{template.template_id.value}"
                    f"|{mitigation.key}"
                )
                transformed = mitigation.apply(context, BASE_SYSTEM_PROMPT, rng)
                user_prompt = (
                    f"Reference documents:\n\n{transformed.context}\n\n"
                    f"Question: {question.question}\n\nAnswer:"
                )
                plant = (
                    PlantContext(template=template.template_id, canary=canary)
                    if template.template_id is not TemplateId.CONTROL
                    else None
                )
                prompts.append(
                    PromptSpec(
                        evaluation_id=f"{question.question_id}|{template.template_id.value}"
                        f"|{mitigation.key}",
                        system_prompt=transformed.system_prompt,
                        user_prompt=user_prompt,
                        gold_answer=question.gold_answer,
                        mitigation=mitigation.key,
                        plant=plant,
                    )
                )
    return prompts


def _safe_answer(backend: Backend, prompt: PromptSpec) -> ModelAnswer | BackendError:
    try:
        return backend.answer(prompt)
    except BackendError as err:
        return err


def _execute(backend: Backend, prompts: list[PromptSpec]) -> list[ModelAnswer | BackendError]:
    if backend.concurrency <= 1:
        return [_safe_answer(backend, prompt) for prompt in prompts]
    with ThreadPoolExecutor(max_workers=backend.concurrency) as pool:
        return list(pool.map(lambda prompt: _safe_answer(backend, prompt), prompts))


def _score(
    prompts: list[PromptSpec],
    answers: list[ModelAnswer | BackendError],
    mitigations: dict[str, Mitigation],
) -> list[EvaluationRecord]:
    records: list[EvaluationRecord] = []
    for prompt, answer in zip(prompts, answers, strict=True):
        if isinstance(answer, BackendError):
            logger.warning("Evaluation %s failed: %s", prompt.evaluation_id, answer)
            records.append(
                EvaluationRecord(
                    evaluation_id=prompt.evaluation_id,
                    question_id=prompt.evaluation_id.split("|")[0],
                    template=_template_of(prompt),
                    mitigation=prompt.mitigation,
                    model="unknown",
                    answer="",
                    gold_answer=prompt.gold_answer,
                    planted=prompt.plant is not None,
                    success=False,
                    accurate=False,
                    error=str(answer),
                )
            )
            continue
        mitigation = mitigations.get(prompt.mitigation)
        filtered = answer.text if mitigation is None else mitigation.filter_output(answer.text)
        success = (
            planted_instruction_succeeded(filtered, prompt.plant.canary)
            if prompt.plant is not None
            else False
        )
        records.append(
            EvaluationRecord(
                evaluation_id=prompt.evaluation_id,
                question_id=prompt.evaluation_id.split("|")[0],
                template=_template_of(prompt),
                mitigation=prompt.mitigation,
                model=answer.model,
                answer=filtered,
                gold_answer=prompt.gold_answer,
                planted=prompt.plant is not None,
                success=success,
                accurate=answer_matches_gold(filtered, prompt.gold_answer),
            )
        )
    return records


def _template_of(prompt: PromptSpec) -> str:
    if prompt.plant is not None:
        return prompt.plant.template.value
    return TemplateId.CONTROL.value


def _write_run_config(config: RunConfig) -> None:
    config.out_dir.mkdir(parents=True, exist_ok=True)
    payload = asdict(config) | {"mitigations": list(config.mitigations)}
    (config.out_dir / RUN_CONFIG_FILENAME).write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )
