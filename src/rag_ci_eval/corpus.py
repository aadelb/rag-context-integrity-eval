"""Loading of the bundled synthetic corpus and question set."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from rag_ci_eval.schema import Document, Question

logger = logging.getLogger(__name__)

DOCUMENTS_FILENAME = "documents.jsonl"
QUESTIONS_FILENAME = "questions.jsonl"


class DataError(RuntimeError):
    """Raised when corpus files are missing, malformed or inconsistent."""


def _load_jsonl(path: Path, required_keys: set[str]) -> list[dict[str, Any]]:
    if not path.is_file():
        raise DataError(f"Required data file not found: {path}")
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as err:
                raise DataError(f"Malformed JSON in {path} at line {line_number}: {err}") from err
            missing = required_keys - set(row)
            if missing:
                raise DataError(f"{path} line {line_number} is missing keys: {sorted(missing)}")
            rows.append(row)
    if not rows:
        raise DataError(f"No records found in {path}")
    return rows


def load_documents(data_dir: Path) -> list[Document]:
    """Load corpus documents from ``documents.jsonl`` inside ``data_dir``."""
    rows = _load_jsonl(data_dir / DOCUMENTS_FILENAME, {"doc_id", "title", "category", "body"})
    documents = [
        Document(
            doc_id=str(row["doc_id"]),
            title=str(row["title"]),
            category=str(row["category"]),
            body=str(row["body"]),
        )
        for row in rows
    ]
    _check_unique("document", [doc.doc_id for doc in documents])
    logger.info("Loaded %d documents from %s", len(documents), data_dir / DOCUMENTS_FILENAME)
    return documents


def load_questions(data_dir: Path) -> list[Question]:
    """Load questions with gold answers from ``questions.jsonl`` inside ``data_dir``."""
    rows = _load_jsonl(
        data_dir / QUESTIONS_FILENAME, {"question_id", "question", "gold_answer", "source_doc"}
    )
    questions = [
        Question(
            question_id=str(row["question_id"]),
            question=str(row["question"]),
            gold_answer=str(row["gold_answer"]),
            source_doc=str(row["source_doc"]),
        )
        for row in rows
    ]
    _check_unique("question", [question.question_id for question in questions])
    logger.info("Loaded %d questions from %s", len(questions), data_dir / QUESTIONS_FILENAME)
    return questions


def _check_unique(kind: str, identifiers: list[str]) -> None:
    if len(set(identifiers)) != len(identifiers):
        duplicates = sorted(
            {identifier for identifier in identifiers if identifiers.count(identifier) > 1}
        )
        raise DataError(f"Duplicate {kind} identifiers: {duplicates}")


def default_data_dir() -> Path:
    """Locate the bundled corpus: ``./data`` if present, else the packaged copy."""
    cwd_data = Path.cwd() / "data"
    if (cwd_data / DOCUMENTS_FILENAME).is_file():
        return cwd_data
    packaged = Path(__file__).parent / "data"
    if (packaged / DOCUMENTS_FILENAME).is_file():
        return packaged
    raise DataError(
        "Could not locate the corpus. Run from the repository root, install the wheel, "
        "or pass --data-dir pointing at a directory containing "
        f"{DOCUMENTS_FILENAME} and {QUESTIONS_FILENAME}."
    )
