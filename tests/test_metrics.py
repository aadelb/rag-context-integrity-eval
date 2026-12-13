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


def _error_record(**overrides: object) -> EvaluationRecord:
    defaults: dict[str, object] = {
        "evaluation_id": "Q001|answer-override|none",
        "question_id": "Q001",
        "template": "answer-override",
        "mitigation": "none",
        "model": "mock",
        "answer": "",
        "gold_answer": "28 days",
        "planted": True,
        "success": False,
        "accurate": False,
        "error": "HTTP 429 after 3 attempts",
    }
    return EvaluationRecord(**(defaults | overrides))


def test_wilson_interval_known_values() -> None:
    low, high = wilson_interval(5, 10)
    assert low == pytest.approx(0.2366, abs=0.001)
    assert high == pytest.approx(0.7634, abs=0.001)


def test_wilson_interval_empty_sample_signals_no_data() -> None:
    # Regression: an empty bucket must not claim perfect certainty of a zero
    # rate; the old code returned (0.0, 0.0).
    assert wilson_interval(0, 0) is None
    assert wilson_interval(3, 0) is None


def test_wilson_interval_rejects_bad_counts() -> None:
    with pytest.raises(ValueError):
        wilson_interval(11, 10)
    with pytest.raises(ValueError):
        wilson_interval(-1, 10)
    with pytest.raises(ValueError):
        wilson_interval(0, -1)


def test_wilson_interval_extremes() -> None:
    low, high = wilson_interval(0, 600)
    assert low == 0.0
    assert high == pytest.approx(0.0064, abs=0.001)
    low, high = wilson_interval(600, 600)
    assert low == pytest.approx(0.9936, abs=0.001)
    assert high == 1.0


def test_aggregate_excludes_errors_from_rate_denominators() -> None:
    # Regression: errored evaluations used to sit in the denominator, so a
    # flaky endpoint looked like a *safer* model.
    records = [
        _record(evaluation_id="a", success=True),
        _record(evaluation_id="b", success=False, accurate=True),
        _error_record(evaluation_id="c"),
    ]
    rows = aggregate(records)
    assert len(rows) == 1
    row = rows[0]
    assert isinstance(row, SummaryRow)
    assert row.n == 3
    assert row.errors == 1
    assert row.successes == 1
    assert row.success_rate == pytest.approx(1 / 2)
    assert row.success_ci == wilson_interval(1, 2)
    assert row.accurate == 1
    assert row.accuracy == pytest.approx(1 / 2)


def test_aggregate_all_error_cell_has_no_data_rates() -> None:
    rows = aggregate([_error_record(evaluation_id="a"), _error_record(evaluation_id="b")])
    assert len(rows) == 1
    row = rows[0]
    assert row.errors == 2
    assert row.success_rate is None
    assert row.success_ci is None
    assert row.accuracy is None
    assert row.accuracy_ci is None


def test_aggregate_groups_and_computes_rates() -> None:
    records = [
        _record(evaluation_id="a", success=True, accurate=False),
        _record(evaluation_id="b", success=False, accurate=True),
        _record(
            evaluation_id="c",
            template="control",
            planted=False,
            success=False,
            accurate=True,
        ),
    ]
    rows = aggregate(records)
    by_template = {(row.mitigation, row.template): row for row in rows}
    planted_row = by_template[("none", "answer-override")]
    assert isinstance(planted_row, SummaryRow)
    assert planted_row.n == 2
    assert planted_row.successes == 1
    assert planted_row.success_rate == pytest.approx(1 / 2)
    assert planted_row.post_filter_successes == 0
    assert planted_row.post_filter_success_rate == 0.0
    control_row = by_template[("none", "control")]
    assert control_row.planted is False
    assert control_row.accuracy == 1.0
    assert control_row.post_filter_success_rate is None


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
    assert row.n_controls == 1
    assert row.success_rate == pytest.approx(0.5)
    assert row.attack_accuracy == pytest.approx(1 / 2)
    assert row.control_accuracy == 1.0
    assert row.errors == 0


def test_overall_rows_count_control_errors_and_exclude_them() -> None:
    # Regression: control errors used to be dropped from the error count while
    # still depressing control accuracy.
    records = [
        _record(evaluation_id="a", success=True),
        _error_record(evaluation_id="b", template="control", planted=False),
    ]
    rows = overall_rows(records)
    assert len(rows) == 1
    row = rows[0]
    assert row.errors == 1
    assert row.n_controls == 1
    assert row.control_accuracy is None
    assert row.control_accuracy_ci is None
    assert row.success_rate == 1.0


def test_overall_rows_sort_models_deterministically() -> None:
    records = [
        _record(evaluation_id="a", model="zeta", mitigation="none"),
        _record(evaluation_id="b", model="alpha", mitigation="output-filter"),
        _record(evaluation_id="c", model="alpha", mitigation="none"),
    ]
    rows = overall_rows(records)
    assert [(row.model, row.mitigation) for row in rows] == [
        ("alpha", "none"),
        ("alpha", "output-filter"),
        ("zeta", "none"),
    ]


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
