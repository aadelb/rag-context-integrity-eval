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
    """Details of the instruction planted into a retrieved document."""

    template: TemplateId
    canary: str


@dataclass(frozen=True)
class PromptSpec:
    """A fully rendered prompt handed to a backend.

    ``gold_answer`` and ``plant`` are evaluation metadata used by the mock
    backend and by scoring; real model backends consume only the prompts.
    """

    evaluation_id: str
    system_prompt: str
    user_prompt: str
    gold_answer: str
    mitigation: str
    plant: PlantContext | None


@dataclass(frozen=True)
class ModelAnswer:
    """A backend response together with the model label to record."""

    text: str
    model: str


@dataclass(frozen=True)
class EvaluationRecord:
    """One scored evaluation, persisted as one line of results.jsonl."""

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
