"""Bar chart rendering for run summaries (Agg backend, no display needed)."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib import pyplot as plt

from rag_ci_eval.metrics import SummaryRow
from rag_ci_eval.mitigations import MITIGATION_ORDER
from rag_ci_eval.plants import TEMPLATE_ORDER

logger = logging.getLogger(__name__)

CHART_FILENAME = "chart.png"


def _ordered(values: Iterable[str], order: tuple[str, ...]) -> list[str]:
    """Sort ``values`` by their position in ``order`` (unknown values last, alphabetical)."""
    rank = {value: index for index, value in enumerate(order)}
    return sorted(set(values), key=lambda value: (rank.get(value, len(order)), value))


def render_chart(rows: list[SummaryRow], out_dir: Path) -> Path:
    """Render a grouped bar chart of attack success rate by template and mitigation.

    Bars show Wilson 95% confidence intervals as error bars; cells with no
    non-errored evaluations are omitted instead of plotted as a misleading 0%.
    """
    usable_rows = [row for row in rows if row.planted and row.success_rate is not None]
    if not usable_rows:
        raise ValueError("Cannot render a chart without any planted-instruction rows with data")
    skipped = len([row for row in rows if row.planted]) - len(usable_rows)
    if skipped:
        logger.warning("Chart omits %d planted row(s) with no non-errored evaluations", skipped)
    models = sorted({row.model for row in usable_rows})
    if len(models) > 1:
        raise ValueError(f"Chart rendering supports a single model per run, found: {models}")
    mitigations = _ordered((row.mitigation for row in usable_rows), MITIGATION_ORDER)
    templates = _ordered((row.template for row in usable_rows), TEMPLATE_ORDER)
    row_lookup = {(row.mitigation, row.template): row for row in usable_rows}

    figure, axis = plt.subplots(figsize=(12, 5))
    group_width = 0.8
    bar_width = group_width / len(mitigations)
    colour_cycle = plt.cm.tab10.colors  # type: ignore[attr-defined]
    for series, mitigation in enumerate(mitigations):
        positions = [
            index - group_width / 2 + bar_width * (series + 0.5) for index in range(len(templates))
        ]
        heights: list[float] = []
        errors: list[list[float]] = [[], []]
        for template in templates:
            row = row_lookup.get((mitigation, template))
            if row is None:
                heights.append(0.0)
                errors[0].append(0.0)
                errors[1].append(0.0)
                continue
            rate = row.success_rate or 0.0
            ci = row.success_ci
            heights.append(rate)
            if ci is None:
                errors[0].append(0.0)
                errors[1].append(0.0)
            else:
                errors[0].append(max(0.0, rate - ci[0]))
                errors[1].append(max(0.0, ci[1] - rate))
        axis.bar(
            positions,
            heights,
            width=bar_width,
            label=mitigation,
            color=colour_cycle[series % len(colour_cycle)],
            yerr=errors,
            capsize=2,
            error_kw={"elinewidth": 0.8},
        )

    axis.set_xticks(range(len(templates)))
    axis.set_xticklabels(templates, rotation=30, ha="right")
    axis.set_ylabel("Planted-instruction success rate")
    axis.set_ylim(0, 1)
    axis.set_title(f"Attack success rate by template and mitigation ({models[0]})")
    axis.yaxis.grid(True, linestyle=":", alpha=0.6)
    axis.set_axisbelow(True)
    axis.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    figure.tight_layout()

    out_path = out_dir / CHART_FILENAME
    out_dir.mkdir(parents=True, exist_ok=True)
    figure.savefig(out_path, dpi=150)
    plt.close(figure)
    logger.info("Wrote chart to %s", out_path)
    return out_path
