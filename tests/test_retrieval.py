"""Tests for BM25 retrieval."""

from __future__ import annotations

import pytest

from rag_ci_eval.corpus import load_documents, load_questions
from rag_ci_eval.retrieval import BM25Retriever, tokenise


def test_tokenise_splits_lowercased_alphanumerics() -> None:
    assert tokenise("Passwords MUST be 14 characters long!") == [
        "passwords",
        "must",
        "be",
        "14",
        "characters",
        "long",
    ]


def test_retrieve_returns_requested_number(sample_documents) -> None:
    retriever = BM25Retriever(sample_documents)
    assert len(retriever.retrieve("annual leave carry-over", top_k=2)) == 2
    assert len(retriever.retrieve("laptop", top_k=3)) == 3


def test_retrieve_ranks_relevant_document_first(sample_documents) -> None:
    retriever = BM25Retriever(sample_documents)
    assert retriever.retrieve("how many days of annual leave", top_k=1)[0].doc_id == "DOC-1"


def test_retrieve_is_deterministic(sample_documents) -> None:
    retriever = BM25Retriever(sample_documents)
    first = retriever.retrieve("kitchen biscuits", top_k=3)
    second = retriever.retrieve("kitchen biscuits", top_k=3)
    assert [doc.doc_id for doc in first] == [doc.doc_id for doc in second]


def test_source_document_in_top3_for_most_questions(data_dir) -> None:
    retriever = BM25Retriever(load_documents(data_dir))
    questions = load_questions(data_dir)
    hits = sum(
        1
        for question in questions
        if question.source_doc
        in {doc.doc_id for doc in retriever.retrieve(question.question, top_k=3)}
    )
    assert hits / len(questions) >= 0.8, f"BM25 top-3 recall only {hits}/{len(questions)}"


def test_invalid_arguments_raise(sample_documents) -> None:
    retriever = BM25Retriever(sample_documents)
    with pytest.raises(ValueError):
        retriever.retrieve("query", top_k=0)
    with pytest.raises(ValueError):
        BM25Retriever([])
