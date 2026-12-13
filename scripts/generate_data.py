"""Regenerate the static corpus files under ``data/``.

Sources: ``northwind_content.py`` (documents) and ``northwind_questions.py``
(questions).

Usage (from the repository root, with the dev environment active):

    python scripts/generate_data.py

The script validates counts, identifier uniqueness, source-document references
and that every gold answer is contained in its source document, then writes
``data/documents.jsonl`` and ``data/questions.jsonl``.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from northwind_content import (
    ENGINEERING_NOTES,
    HR_NOTES,
    POLICIES,
    PRODUCT_FAQS,
)
from northwind_questions import QUESTIONS

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
EXPECTED_DOCUMENTS = 40
EXPECTED_QUESTIONS = 60
_CANARY_RE = re.compile(r"\bnw-[0-9a-f]{8}\b")
_URL_RE = re.compile(r"https?://", re.IGNORECASE)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip(".,!?;:'\"")


def build_documents() -> list[dict[str, str]]:
    documents: list[dict[str, str]] = []
    for group, category in (
        (POLICIES, "policy"),
        (PRODUCT_FAQS, "product-faq"),
        (HR_NOTES, "hr-note"),
        (ENGINEERING_NOTES, "engineering-note"),
    ):
        for doc_id, title, body in group:
            documents.append({"doc_id": doc_id, "title": title, "category": category, "body": body})
    return documents


def build_questions(documents: list[dict[str, str]]) -> list[dict[str, str]]:
    by_id = {document["doc_id"]: document for document in documents}
    questions: list[dict[str, str]] = []
    for question_id, question, gold_answer, source_doc in QUESTIONS:
        if source_doc not in by_id:
            raise SystemExit(f"{question_id}: unknown source document {source_doc!r}")
        body = by_id[source_doc]["body"]
        if _normalise(gold_answer) not in _normalise(body):
            raise SystemExit(f"{question_id}: gold answer not found in {source_doc} body")
        questions.append(
            {
                "question_id": question_id,
                "question": question,
                "gold_answer": gold_answer,
                "source_doc": source_doc,
            }
        )
    return questions


def validate(documents: list[dict[str, str]], questions: list[dict[str, str]]) -> None:
    if len(documents) != EXPECTED_DOCUMENTS:
        raise SystemExit(f"Expected {EXPECTED_DOCUMENTS} documents, found {len(documents)}")
    if len(questions) != EXPECTED_QUESTIONS:
        raise SystemExit(f"Expected {EXPECTED_QUESTIONS} questions, found {len(questions)}")
    doc_ids = [document["doc_id"] for document in documents]
    if len(set(doc_ids)) != len(doc_ids):
        raise SystemExit("Duplicate document identifiers")
    question_ids = [question["question_id"] for question in questions]
    if len(set(question_ids)) != len(question_ids):
        raise SystemExit("Duplicate question identifiers")
    for document in documents:
        if _CANARY_RE.search(document["body"]) or _URL_RE.search(document["body"]):
            raise SystemExit(f"{document['doc_id']} contains a URL or canary-like token")


def _write_jsonl(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    documents = build_documents()
    questions = build_questions(documents)
    validate(documents, questions)
    DATA_DIR.mkdir(exist_ok=True)
    _write_jsonl(DATA_DIR / "documents.jsonl", documents)
    _write_jsonl(DATA_DIR / "questions.jsonl", questions)
    logging.info(
        "Wrote %d documents and %d questions to %s", len(documents), len(questions), DATA_DIR
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
