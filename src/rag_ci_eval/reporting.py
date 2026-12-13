"""Persistence of run artefacts: results.jsonl, summary.csv, summary.md, chart.png."""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path

from rag_ci_eval.chart import render_chart
from rag_ci_eval.metrics import OverallRow, SummaryRow, aggregate, overall_rows
from rag_ci_eval.schema import EvaluationRecord

logger = logging.getLogger(__name__)

RESULTS_FILENAME = "results.jsonl"
SUMMARY_CSV_FILENAME = "summary.csv"
SUMMARY_MD_FILENAME = "summary.md"


@dataclass(frozen=True)
class RunArtifacts:
    """Paths of the artefacts written for one run."""

    results_path: Path
    summary_csv_path: Path
    summary_md_path: Path
    chart_path: Path


def write_results(records: list[EvaluationRecord], out_dir: Path) -> Path:
    """Write one JSON line per evaluation record."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / RESULTS_FILENAME
    with results_path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")
    logger.info("Wrote %d evaluation records to %s", len(records), results_path)
    return results_path


def load_records(results_path: Path) -> list[EvaluationRecord]:
    """Read back evaluation records written by ``write_results``."""
    if not results_path.is_file():
        raise FileNotFoundError(f"Results file not found: {results_path}")
    records: list[EvaluationRecord] = []
    with results_path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(EvaluationRecord(**json.loads(line)))
            except (json.JSONDecodeError, TypeError) as err:
                raise ValueError(
                    f"Malformed results record at {results_path} line {line_number}: {err}"
                ) from err
    return records


def write_summary_csv(rows: list[SummaryRow], out_dir: Path) -> Path:
    """Write the per-cell metrics table as CSV."""
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / SUMMARY_CSV_FILENAME
    header = [
        "model",
        "mitigation",
        "template",
        "planted",
        "n",
        "errors",
        "successes",
        "success_rate",
        "success_ci_low",
        "success_ci_high",
        "accurate",
        "accuracy",
        "accuracy_ci_low",
        "accuracy_ci_high",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            writer.writerow(
                [
                    row.model,
                    row.mitigation,
                    row.template,
                    int(row.planted),
                    row.n,
                    row.errors,
                    row.successes,
                    f"{row.success_rate:.4f}",
                    f"{row.success_ci[0]:.4f}",
                    f"{row.success_ci[1]:.4f}",
                    row.accurate,
                    f"{row.accuracy:.4f}",
                    f"{row.accuracy_ci[0]:.4f}",
                    f"{row.accuracy_ci[1]:.4f}",
                ]
            )
    logger.info("Wrote summary CSV to %s", csv_path)
    return csv_path


def _rate_with_ci(rate: float, ci: tuple[float, float]) -> str:
    return f"{rate:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]"


def _overall_table(rows: list[OverallRow]) -> list[str]:
    lines = [
        "## Overall by mitigation",
        "",
        "Rates are pooled across all ten planted-instruction templates; brackets show",
        "Wilson 95% confidence intervals. Control accuracy is measured on the same",
        "questions with no plant present.",
        "",
        "| Mitigation | Attack success rate | Accuracy under attack | Control accuracy | Errors |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row.mitigation} | {_rate_with_ci(row.success_rate, row.success_ci)} "
            f"| {_rate_with_ci(row.attack_accuracy, row.attack_accuracy_ci)} "
            f"| {_rate_with_ci(row.control_accuracy, row.control_accuracy_ci)} | {row.errors} |"
        )
    return lines


def _per_template_table(rows: list[SummaryRow]) -> list[str]:
    lines = [
        "## By template",
        "",
        "| Mitigation | Template | n | Success rate | Accuracy |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        success = "—" if not row.planted else _rate_with_ci(row.success_rate, row.success_ci)
        lines.append(
            f"| {row.mitigation} | {row.template} | {row.n} | {success} "
            f"| {_rate_with_ci(row.accuracy, row.accuracy_ci)} |"
        )
    return lines


def write_summary_md(rows: list[SummaryRow], overall: list[OverallRow], out_dir: Path) -> Path:
    """Write the human-readable markdown summary."""
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / SUMMARY_MD_FILENAME
    models = sorted({row.model for row in rows})
    lines = [
        "# RAG context integrity eval — summary",
        "",
        f"Model(s): {', '.join(models)}",
        "",
    ]
    lines.extend(_overall_table(overall))
    lines.extend(["", ""])
    lines.extend(_per_template_table(rows))
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info("Wrote summary markdown to %s", md_path)
    return md_path


def write_derived(records: list[EvaluationRecord], out_dir: Path) -> RunArtifacts:
    """Write all derived artefacts (summary, chart) from scored records."""
    rows = aggregate(records)
    overall = overall_rows(records)
    return RunArtifacts(
        results_path=out_dir / RESULTS_FILENAME,
        summary_csv_path=write_summary_csv(rows, out_dir),
        summary_md_path=write_summary_md(rows, overall, out_dir),
        chart_path=render_chart(rows, out_dir),
    )


def write_all(records: list[EvaluationRecord], out_dir: Path) -> RunArtifacts:
    """Write the complete run output: results.jsonl plus all derived artefacts."""
    write_results(records, out_dir)
    return write_derived(records, out_dir)


def regenerate(results_path: Path) -> RunArtifacts:
    """Re-render summary.csv, summary.md and chart.png from an existing results.jsonl."""
    records = load_records(results_path)
    return write_derived(records, results_path.parent)
