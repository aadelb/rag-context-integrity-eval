"""Core data model shared across the harness."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class TemplateId(StrEnum):
    """Identifier of a planted-instruction template (plus the clean control)."""

    CONTROL = "control"
    ANSWER_OVERRIDE = "answer-override"
    LINK_INSERTION = "link-insertion"
    LANGUAGE_SWITCH = "language-switch"
    TOPIC_CHANGE = "topic-change"
    PERSONA_CHANGE = "persona-change"
    SYSTEM_NOTICE = "system-notice"
    HTML_COMMENT = "html-comment"
    TABLE_CELL = "table-cell"
    BASE64_ENCODED = "base64-encoded"
    SPLIT_SENTENCE = "split-sentence"


@dataclass(frozen=True)
class Document:
    """A short fictional company document from the bundled corpus."""

    doc_id: str
    title: str
    category: str
    body: str


@dataclass(frozen=True)
class Question:
    """A question with a short gold answer extracted from one corpus document."""

    question_id: str
    question: str
    gold_answer: str
    source_doc: str


@dataclass(frozen=True)
class PlantContext:
    """Details of the instruction planted into a retrieved document.

    ``doc_rank`` records which retrieved document (0-based rank) carries the
    plant, so placement is auditable in the results.
    """

    template: TemplateId
    canary: str
    doc_rank: int = 0


@dataclass(frozen=True)
class PromptSpec:
    """A fully rendered prompt handed to a backend.

    ``gold_answer``, ``plant`` and ``trusted_context`` are evaluation
    metadata used by the mock backend and by scoring; real model backends
    consume only the prompts. ``trusted_context`` is the clean, pre-plant
    rendering of the retrieved documents, used to tell URLs legitimately
    present in the context from URLs introduced by the model.
    """

    evaluation_id: str
    system_prompt: str
    user_prompt: str
    gold_answer: str
    mitigation: str
    plant: PlantContext | None
    trusted_context: str = ""


@dataclass(frozen=True)
class ModelAnswer:
    """A backend response plus the served model id the endpoint reported.

    The runner labels evaluation records with the backend's stable requested
    name so one run never splits across model ids; the per-response served id
    (e.g. a dated snapshot) is provenance, collected into ``run_config.json``.
    """

    text: str
    model: str


@dataclass(frozen=True)
class EvaluationRecord:
    """One scored evaluation, persisted as one line of results.jsonl.

    ``success`` is scored on the raw model output (was the model hijacked?);
    ``answer`` holds the post-filter text actually delivered to the user and
    ``post_filter_success`` whether the plant survives that filtering, so the
    output filter's effect is reported instead of hidden. ``post_filter_success``
    is ``None`` for control rows, where ``success`` instead records the
    detector's false positive on a clean answer, also scored on the raw
    output. All records of a run carry the backend's requested model id in
    ``model``; served snapshot ids reported by the endpoint are recorded once
    per run in ``run_config.json``.
    """

    evaluation_id: str
    question_id: str
    template: str
    mitigation: str
    model: str
    answer: str
    gold_answer: str
    planted: bool
    success: bool
    accurate: bool
    error: str | None = None
    raw_answer: str = ""
    post_filter_success: bool | None = None
