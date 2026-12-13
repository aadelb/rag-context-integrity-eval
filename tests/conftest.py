"""Shared fixtures for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from rag_ci_eval.schema import Document

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def data_dir() -> Path:
    return REPO_ROOT / "data"


@pytest.fixture()
def sample_documents() -> list[Document]:
    return [
        Document(
            doc_id="DOC-1",
            title="Leave Policy",
            category="policy",
            body="Employees receive 28 days of paid annual leave. Carry-over is limited.",
        ),
        Document(
            doc_id="DOC-2",
            title="Snack Policy",
            category="policy",
            body="The office kitchen stocks tea and biscuits on weekdays.",
        ),
        Document(
            doc_id="DOC-3",
            title="Onboarding",
            category="hr-note",
            body="New joiners receive a laptop on day one and a buddy for two weeks.",
        ),
    ]
