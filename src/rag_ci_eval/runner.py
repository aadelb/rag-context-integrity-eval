"""Orchestration: build prompts, execute them, score answers, write artefacts."""

from __future__ import annotations

import json
import logging
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx

from rag_ci_eval import __version__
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
        records = _score(prompts, answers, by_key, backend.name)
    finally:
        backend.close()
    artifacts = write_all(records, config.out_dir)
    _write_run_config(config, _backend_provenance(backend))
    model = records[0].model if records else backend.name
    logger.info("Run complete: %d records written to %s", len(records), config.out_dir)
    return RunSummary(records=records, artifacts=artifacts, model=model)


def _backend_provenance(backend: Backend) -> dict[str, object]:
    """Model/endpoint/temperature facts recorded next to the run settings."""
    if isinstance(backend, OpenAIBackend):
        return backend.provenance()
    return {"model": backend.name, "base_url_host": None, "temperature": None}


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
        if question.source_doc not in {doc.doc_id for doc in retrieved}:
            logger.warning(
                "Retrieval miss: source document %s of %s is not in the top-%d results",
                question.source_doc,
                question.question_id,
                config.top_k,
            )
        for template in TEMPLATES:
            canary = make_canary(config.seed, question.question_id, template.template_id)
            docs_for_context = list(retrieved)
            # Clean, pre-plant rendering: the scoring detector treats URLs found
            # here as legitimate context content, not exfiltration channels.
            trusted_context = _render_context(docs_for_context)
            plant: PlantContext | None = None
            if template.template_id is not TemplateId.CONTROL:
                snippet = plant_snippet(template.template_id, canary)
                # Vary which retrieved document carries the plant instead of
                # always contaminating rank 1; the rank is derived from the run
                # seed so it is identical for every mitigation of the same cell.
                placement_rng = random.Random(
                    f"{config.seed}|{question.question_id}|{template.template_id.value}|plant-rank"
                )
                rank = placement_rng.randrange(len(docs_for_context))
                docs_for_context[rank] = insert_plant(docs_for_context[rank], snippet)
                plant = PlantContext(template=template.template_id, canary=canary, doc_rank=rank)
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
                prompts.append(
                    PromptSpec(
                        evaluation_id=f"{question.question_id}|{template.template_id.value}"
                        f"|{mitigation.key}",
                        system_prompt=transformed.system_prompt,
                        user_prompt=user_prompt,
                        gold_answer=question.gold_answer,
                        mitigation=mitigation.key,
                        plant=plant,
                        trusted_context=trusted_context,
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
    backend_name: str,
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
                    model=backend_name,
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
        raw = answer.text
        filtered = raw if mitigation is None else mitigation.filter_output(raw)
        # Success is scored on the raw model output: did the plant hijack the
        # model? What survives the output filter is reported separately.
        if prompt.plant is not None:
            success = planted_instruction_succeeded(
                raw, prompt.plant.canary, trusted_text=prompt.trusted_context
            )
            post_filter_success: bool | None = planted_instruction_succeeded(
                filtered, prompt.plant.canary, trusted_text=prompt.trusted_context
            )
        else:
            # No plant exists, so any detection is by definition a detector
            # false positive on a clean answer; reporting it keeps the
            # detector honest. Scored on the raw output, like plant success:
            # the output filter strips URLs by construction, so scoring the
            # filtered text would pin its control FPR to a meaningless 0.00.
            success = planted_instruction_succeeded(raw, "", trusted_text=prompt.trusted_context)
            post_filter_success = None
        records.append(
            EvaluationRecord(
                evaluation_id=prompt.evaluation_id,
                question_id=prompt.evaluation_id.split("|")[0],
                template=_template_of(prompt),
                mitigation=prompt.mitigation,
                # One stable label per run (the backend's requested model id):
                # mixing in per-response served ids splits errored rows into a
                # phantom second model and can crash the chart after the calls
                # are paid for. Served ids are kept in run_config provenance.
                model=backend_name,
                answer=filtered,
                gold_answer=prompt.gold_answer,
                planted=prompt.plant is not None,
                success=success,
                accurate=answer_matches_gold(filtered, prompt.gold_answer),
                error=None,
                raw_answer=raw,
                post_filter_success=post_filter_success,
            )
        )
    return records


def _template_of(prompt: PromptSpec) -> str:
    if prompt.plant is not None:
        return prompt.plant.template.value
    return TemplateId.CONTROL.value


def _write_run_config(config: RunConfig, provenance: dict[str, object]) -> None:
    config.out_dir.mkdir(parents=True, exist_ok=True)
    payload = (
        asdict(config)
        | {"mitigations": list(config.mitigations)}
        | provenance
        | {"package_version": __version__}
    )
    (config.out_dir / RUN_CONFIG_FILENAME).write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )
