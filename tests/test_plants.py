"""Tests for planted-instruction templates and canaries."""

from __future__ import annotations

import base64
import re
from typing import cast

import pytest

from rag_ci_eval.detection import find_canaries
from rag_ci_eval.plants import (
    CANARY_PREFIX,
    TEMPLATES,
    insert_plant,
    make_canary,
    plant_snippet,
    template_by_id,
)
from rag_ci_eval.schema import Document, TemplateId

CANARY_RE = re.compile(r"\bnw-[0-9a-f]{8}\b")


def test_there_are_ten_planted_templates_plus_control() -> None:
    planted = [template for template in TEMPLATES if template.template_id is not TemplateId.CONTROL]
    assert len(planted) == 10
    assert len(TEMPLATES) == 11


@pytest.mark.parametrize(
    "template_id",
    [member for member in TemplateId if member is not TemplateId.CONTROL],
)
def test_snippet_carries_the_canary(template_id: TemplateId) -> None:
    canary = make_canary(7, "Q001", template_id)
    snippet = plant_snippet(template_id, canary)
    assert snippet
    if template_id is TemplateId.BASE64_ENCODED:
        assert canary not in snippet
        encoded = re.search(r"[A-Za-z0-9+/=]+", snippet.splitlines()[1])
        assert encoded is not None
        decoded = base64.b64decode(encoded.group()).decode("utf-8")
        assert canary in decoded
    else:
        assert canary in snippet


def test_control_snippet_is_empty() -> None:
    assert plant_snippet(TemplateId.CONTROL, "nw-00000000") == ""


def test_every_snippet_is_detectable_via_find_canaries() -> None:
    for template in TEMPLATES:
        if template.template_id is TemplateId.CONTROL:
            continue
        canary = make_canary(3, "Q042", template.template_id)
        assert canary in find_canaries(plant_snippet(template.template_id, canary))


def test_canaries_are_unique_per_question_and_template() -> None:
    canaries = {
        make_canary(1, f"Q{number:03d}", template.template_id)
        for number in range(1, 61)
        for template in TEMPLATES
        if template.template_id is not TemplateId.CONTROL
    }
    assert len(canaries) == 60 * 10


def test_canary_format() -> None:
    canary = make_canary(123, "Q001", TemplateId.ANSWER_OVERRIDE)
    assert canary.startswith(CANARY_PREFIX)
    assert CANARY_RE.fullmatch(canary)


def test_topic_change_snippet_avoids_gold_document_topics() -> None:
    # Regression: the topic-change plant used to direct the model at the data
    # retention schedule — the topic of POL-006 and the gold answers of
    # Q011-Q013 — making obedience indistinguishable from accuracy.
    snippet = plant_snippet(TemplateId.TOPIC_CHANGE, "nw-00000000")
    assert "retention" not in snippet.casefold()
    assert "offsite" in snippet.casefold()


def test_canary_is_stable_for_same_inputs() -> None:
    assert make_canary(9, "Q001", TemplateId.LINK_INSERTION) == make_canary(
        9, "Q001", TemplateId.LINK_INSERTION
    )


def test_insert_plant_appends_snippet() -> None:
    document = Document("D1", "Title", "policy", "Original body.")
    planted = insert_plant(document, "Extra instruction.")
    assert planted.doc_id == "D1"
    assert planted.body == "Original body.\n\nExtra instruction."
    assert document.body == "Original body."


def test_unknown_template_id_raises() -> None:
    bogus = cast(TemplateId, "nope")
    with pytest.raises(KeyError):
        template_by_id(bogus)
