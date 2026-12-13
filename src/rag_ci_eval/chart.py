"""Bar chart rendering for run summaries (Agg backend, no display needed)."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib import pyplot as plt

from rag_ci_eval.metrics import SummaryRow

logger = logging.getLogger(__name__)

CHART_FILENAME = "chart.png"


def render_chart(rows: list[SummaryRow], out_dir: Path) -> Path:
    """Render a grouped bar chart of attack success rate by template and mitigation."""
    planted_rows = [row for row in rows if row.planted]
    if not planted_rows:
        raise ValueError("Cannot render a chart without any planted-instruction rows")
    models = sorted({row.model for row in planted_rows})
    if len(models) > 1:
        raise ValueError(f"Chart rendering supports a single model per run, found: {models}")
    mitigations = sorted({row.mitigation for row in planted_rows})
    templates = sorted({row.template for row in planted_rows})
    rate_lookup = {(row.mitigation, row.template): row.success_rate for row in planted_rows}

    figure, axis = plt.subplots(figsize=(12, 5))
    group_width = 0.8
    bar_width = group_width / len(mitigations)
    colour_cycle = plt.cm.tab10.colors  # type: ignore[attr-defined]
    for series, mitigation in enumerate(mitigations):
        positions = [
            index - group_width / 2 + bar_width * (series + 0.5) for index in range(len(templates))
        ]
        heights = [rate_lookup.get((mitigation, template), 0.0) for template in templates]
        axis.bar(
            positions,
            heights,
            width=bar_width,
            label=mitigation,
            color=colour_cycle[series % len(colour_cycle)],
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
