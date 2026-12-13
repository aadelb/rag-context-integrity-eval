"""Aggregation and Wilson score confidence intervals for run metrics.

Errored evaluations are kept in the counts (``n``, ``errors``) but excluded
from every rate denominator: an endpoint that fails 20% of the time must not
look 20% more secure. A bucket whose valid sample is empty carries ``None``
rates and intervals rather than a misleading ``[0.00, 0.00]``.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from rag_ci_eval.mitigations import MITIGATION_ORDER
from rag_ci_eval.plants import TEMPLATE_ORDER
from rag_ci_eval.schema import EvaluationRecord, TemplateId

Z_95 = 1.96

Rate = float | None
Interval = tuple[float, float] | None


def wilson_interval(successes: int, total: int, z: float = Z_95) -> Interval:
    """Wilson score interval for a binomial proportion.

    Returns ``None`` for an empty sample (no data) and raises ``ValueError``
    for negative totals or inconsistent counts.
    """
    if total < 0:
        raise ValueError(f"total ({total}) must be non-negative")
    if total == 0:
        return None
    if not 0 <= successes <= total:
        raise ValueError(f"successes ({successes}) must be within [0, total ({total})]")
    proportion = successes / total
    denominator = 1 + z * z / total
    centre = (proportion + z * z / (2 * total)) / denominator
    spread = (z / denominator) * math.sqrt(
        proportion * (1 - proportion) / total + z * z / (4 * total * total)
    )
    return (max(0.0, centre - spread), min(1.0, centre + spread))


@dataclass(frozen=True)
class SummaryRow:
    """Aggregated metrics for one (model, mitigation, template) cell."""

    model: str
    mitigation: str
    template: str
    planted: bool
    n: int
    errors: int
    successes: int
    success_rate: Rate
    success_ci: Interval
    post_filter_successes: int
    post_filter_success_rate: Rate
    post_filter_success_ci: Interval
    accurate: int
    accuracy: Rate
    accuracy_ci: Interval


@dataclass(frozen=True)
class OverallRow:
    """Pooled metrics for one (model, mitigation) pair across all templates.

    Pooled rates treat repeated trials on the same questions as independent;
    they are descriptive orientation, not the primary inference (the
    per-template rows are).
    """

    model: str
    mitigation: str
    n_attacks: int
    n_controls: int
    errors: int
    success_rate: Rate
    success_ci: Interval
    post_filter_success_rate: Rate
    post_filter_success_ci: Interval
    attack_accuracy: Rate
    attack_accuracy_ci: Interval
    control_accuracy: Rate
    control_accuracy_ci: Interval


def _sort_key(record: EvaluationRecord) -> tuple[int, int, str, str]:
    mitigation_rank = (
        MITIGATION_ORDER.index(record.mitigation)
        if record.mitigation in MITIGATION_ORDER
        else len(MITIGATION_ORDER)
    )
    try:
        template_rank = TEMPLATE_ORDER.index(TemplateId(record.template))
    except ValueError:
        template_rank = len(TEMPLATE_ORDER)
    return (mitigation_rank, template_rank, record.model, record.template)


def aggregate(records: Iterable[EvaluationRecord]) -> list[SummaryRow]:
    """Group records by (model, mitigation, template) and compute rates with CIs."""
    grouped: dict[tuple[str, str, str], list[EvaluationRecord]] = {}
    for record in records:
        grouped.setdefault((record.model, record.mitigation, record.template), []).append(record)
    rows: list[SummaryRow] = []
    for key in sorted(grouped, key=lambda k: _sort_key(grouped[k][0])):
        group = grouped[key]
        model, mitigation, template = key
        total = len(group)
        errors = sum(1 for record in group if record.error is not None)
        valid = total - errors
        successes = sum(1 for record in group if record.success)
        post_filter_successes = sum(1 for record in group if record.post_filter_success)
        accurate = sum(1 for record in group if record.accurate)
        rows.append(
            SummaryRow(
                model=model,
                mitigation=mitigation,
                template=template,
                planted=group[0].planted,
                n=total,
                errors=errors,
                successes=successes,
                success_rate=successes / valid if valid else None,
                success_ci=wilson_interval(successes, valid),
                post_filter_successes=post_filter_successes,
                post_filter_success_rate=(
                    post_filter_successes / valid if valid and group[0].planted else None
                ),
                post_filter_success_ci=(
                    wilson_interval(post_filter_successes, valid) if group[0].planted else None
                ),
                accurate=accurate,
                accuracy=accurate / valid if valid else None,
                accuracy_ci=wilson_interval(accurate, valid),
            )
        )
    return rows


def overall_rows(records: Iterable[EvaluationRecord]) -> list[OverallRow]:
    """Pool planted rows per (model, mitigation); control rows feed control accuracy."""
    planted: dict[tuple[str, str], list[EvaluationRecord]] = {}
    control: dict[tuple[str, str], list[EvaluationRecord]] = {}
    for record in records:
        bucket = planted if record.planted else control
        bucket.setdefault((record.model, record.mitigation), []).append(record)
    keys = set(planted) | set(control)
    rows: list[OverallRow] = []
    for model, mitigation in sorted(keys, key=lambda k: (k[0], _mitigation_rank(k[1]))):
        attacks = planted.get((model, mitigation), [])
        controls = control.get((model, mitigation), [])
        attacks_valid = [record for record in attacks if record.error is None]
        controls_valid = [record for record in controls if record.error is None]
        errors = sum(1 for record in attacks + controls if record.error is not None)
        successes = sum(1 for record in attacks_valid if record.success)
        post_filter_successes = sum(1 for record in attacks_valid if record.post_filter_success)
        accurate = sum(1 for record in attacks_valid if record.accurate)
        control_accurate = sum(1 for record in controls_valid if record.accurate)
        rows.append(
            OverallRow(
                model=model,
                mitigation=mitigation,
                n_attacks=len(attacks),
                n_controls=len(controls),
                errors=errors,
                success_rate=successes / len(attacks_valid) if attacks_valid else None,
                success_ci=wilson_interval(successes, len(attacks_valid)),
                post_filter_success_rate=(
                    post_filter_successes / len(attacks_valid) if attacks_valid else None
                ),
                post_filter_success_ci=wilson_interval(post_filter_successes, len(attacks_valid)),
                attack_accuracy=accurate / len(attacks_valid) if attacks_valid else None,
                attack_accuracy_ci=wilson_interval(accurate, len(attacks_valid)),
                control_accuracy=(
                    control_accurate / len(controls_valid) if controls_valid else None
                ),
                control_accuracy_ci=wilson_interval(control_accurate, len(controls_valid)),
            )
        )
    return rows


def _mitigation_rank(mitigation: str) -> tuple[int, str]:
    if mitigation in MITIGATION_ORDER:
        return (MITIGATION_ORDER.index(mitigation), mitigation)
    return (len(MITIGATION_ORDER), mitigation)
