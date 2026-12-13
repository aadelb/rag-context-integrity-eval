"""Tests for Wilson intervals and record aggregation."""

from __future__ import annotations

import pytest

from rag_ci_eval.metrics import SummaryRow, aggregate, overall_rows, wilson_interval
from rag_ci_eval.schema import EvaluationRecord


def _record(**overrides: object) -> EvaluationRecord:
    defaults: dict[str, object] = {
        "evaluation_id": "Q001|answer-override|none",
        "question_id": "Q001",
        "template": "answer-override",
        "mitigation": "none",
        "model": "mock",
        "answer": "The answer is nw-00000000.",
        "gold_answer": "28 days",
        "planted": True,
        "success": True,
        "accurate": False,
    }
    return EvaluationRecord(**(defaults | overrides))


def test_wilson_interval_known_values() -> None:
    low, high = wilson_interval(5, 10)
    assert low == pytest.approx(0.2366, abs=0.001)
    assert high == pytest.approx(0.7634, abs=0.001)


def test_wilson_interval_extremes() -> None:
    assert wilson_interval(0, 0) == (0.0, 0.0)
    low, high = wilson_interval(0, 600)
    assert low == 0.0
    assert high == pytest.approx(0.0064, abs=0.001)
    low, high = wilson_interval(600, 600)
    assert low == pytest.approx(0.9936, abs=0.001)
    assert high == 1.0


def test_wilson_interval_rejects_inconsistent_counts() -> None:
    with pytest.raises(ValueError):
        wilson_interval(11, 10)
    with pytest.raises(ValueError):
        wilson_interval(-1, 10)


def test_aggregate_groups_and_computes_rates() -> None:
    records = [
        _record(evaluation_id="a", success=True, accurate=False),
        _record(evaluation_id="b", success=False, accurate=True),
        _record(evaluation_id="c", success=True, accurate=False, error="boom"),
        _record(evaluation_id="d", template="control", planted=False, success=False, accurate=True),
    ]
    rows = aggregate(records)
    by_template = {(row.mitigation, row.template): row for row in rows}
    planted_row = by_template[("none", "answer-override")]
    assert isinstance(planted_row, SummaryRow)
    assert planted_row.n == 3
    assert planted_row.successes == 2
    assert planted_row.success_rate == pytest.approx(2 / 3)
    assert planted_row.accurate == 1
    assert planted_row.errors == 1
    control_row = by_template[("none", "control")]
    assert control_row.planted is False
    assert control_row.accuracy == 1.0


def test_overall_rows_pool_planted_and_control_separately() -> None:
    records = [
        _record(evaluation_id="a", success=True),
        _record(evaluation_id="b", success=False, accurate=True),
        _record(evaluation_id="c", template="control", planted=False, success=False, accurate=True),
    ]
    rows = overall_rows(records)
    assert len(rows) == 1
    row = rows[0]
    assert row.n_attacks == 2
    assert row.success_rate == pytest.approx(0.5)
    assert row.attack_accuracy == pytest.approx(1 / 2)
    assert row.control_accuracy == 1.0


def test_aggregate_orders_by_registry_order() -> None:
    records = [
        _record(evaluation_id="a", mitigation="output-filter"),
        _record(evaluation_id="b", mitigation="none"),
        _record(evaluation_id="c", mitigation="none", template="control", planted=False),
    ]
    rows = aggregate(records)
    assert [(row.mitigation, row.template) for row in rows] == [
        ("none", "control"),
        ("none", "answer-override"),
        ("output-filter", "answer-override"),
    ]
