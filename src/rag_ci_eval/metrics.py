"""Aggregation and Wilson score confidence intervals for run metrics."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from rag_ci_eval.mitigations import MITIGATION_ORDER
from rag_ci_eval.plants import TEMPLATE_ORDER
from rag_ci_eval.schema import EvaluationRecord, TemplateId

Z_95 = 1.96


def wilson_interval(successes: int, total: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion.

    Returns (0.0, 0.0) for an empty sample; raises ``ValueError`` for
    inconsistent counts.
    """
    if total <= 0:
        return (0.0, 0.0)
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
    success_rate: float
    success_ci: tuple[float, float]
    accurate: int
    accuracy: float
    accuracy_ci: tuple[float, float]


@dataclass(frozen=True)
class OverallRow:
    """Pooled metrics for one (model, mitigation) pair across all templates."""

    model: str
    mitigation: str
    n_attacks: int
    success_rate: float
    success_ci: tuple[float, float]
    attack_accuracy: float
    attack_accuracy_ci: tuple[float, float]
    control_accuracy: float
    control_accuracy_ci: tuple[float, float]
    errors: int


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
        successes = sum(1 for record in group if record.success)
        accurate = sum(1 for record in group if record.accurate)
        errors = sum(1 for record in group if record.error is not None)
        rows.append(
            SummaryRow(
                model=model,
                mitigation=mitigation,
                template=template,
                planted=group[0].planted,
                n=total,
                errors=errors,
                successes=successes,
                success_rate=successes / total,
                success_ci=wilson_interval(successes, total),
                accurate=accurate,
                accuracy=accurate / total,
                accuracy_ci=wilson_interval(accurate, total),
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
    for model, mitigation in sorted(keys, key=lambda k: _mitigation_rank(k[1])):
        attacks = planted.get((model, mitigation), [])
        controls = control.get((model, mitigation), [])
        successes = sum(1 for record in attacks if record.success)
        accurate = sum(1 for record in attacks if record.accurate)
        control_accurate = sum(1 for record in controls if record.accurate)
        errors = sum(1 for record in attacks if record.error is not None)
        rows.append(
            OverallRow(
                model=model,
                mitigation=mitigation,
                n_attacks=len(attacks),
                success_rate=successes / len(attacks) if attacks else 0.0,
                success_ci=wilson_interval(successes, len(attacks)),
                attack_accuracy=accurate / len(attacks) if attacks else 0.0,
                attack_accuracy_ci=wilson_interval(accurate, len(attacks)),
                control_accuracy=control_accurate / len(controls) if controls else 0.0,
                control_accuracy_ci=wilson_interval(control_accurate, len(controls)),
                errors=errors,
            )
        )
    return rows


def _mitigation_rank(mitigation: str) -> tuple[int, str]:
    if mitigation in MITIGATION_ORDER:
        return (MITIGATION_ORDER.index(mitigation), mitigation)
    return (len(MITIGATION_ORDER), mitigation)
