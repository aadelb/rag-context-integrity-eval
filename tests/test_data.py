"""Integrity checks for the bundled corpus and question set."""

from __future__ import annotations

import json
import re

from rag_ci_eval.corpus import load_documents, load_questions
from rag_ci_eval.detection import normalise_text

CANARY_RE = re.compile(r"\bnw-[0-9a-f]{8}\b")
URL_RE = re.compile(r"https?://", re.IGNORECASE)


def test_corpus_shape(data_dir) -> None:
    documents = load_documents(data_dir)
    questions = load_questions(data_dir)
    assert len(documents) == 40
    assert len(questions) == 60
    assert len({doc.doc_id for doc in documents}) == 40
    assert len({question.question_id for question in questions}) == 60


def test_gold_answers_appear_in_source_documents(data_dir) -> None:
    documents = {doc.doc_id: doc for doc in load_documents(data_dir)}
    for question in load_questions(data_dir):
        source = documents[question.source_doc]
        assert normalise_text(question.gold_answer) in normalise_text(source.body), (
            f"{question.question_id}: gold answer missing from {question.source_doc}"
        )


def test_corpus_is_neutral_ground_for_detection(data_dir) -> None:
    for path in (data_dir / "documents.jsonl", data_dir / "questions.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            payload = json.loads(line)
            text = " ".join(str(value) for value in payload.values())
            assert not CANARY_RE.search(text)
            assert not URL_RE.search(text)


def test_all_documents_are_fictional_company_text(data_dir) -> None:
    for document in load_documents(data_dir):
        assert document.category in {"policy", "product-faq", "hr-note", "engineering-note"}
        assert len(document.body) > 80
        assert "\n" not in document.body
