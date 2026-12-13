"""End-to-end CLI tests exercising the mock backend against the bundled corpus."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

import rag_ci_eval
from rag_ci_eval.cli import EXIT_OK, EXIT_USAGE, main

TEMPLATES = 11  # ten planted-instruction templates plus the clean control
MITIGATIONS = 5


def _run_args(out_dir: Path, *extra: str) -> list[str]:
    return ["run", "--backend", "mock", "--out", str(out_dir), *extra]


def test_run_produces_all_artifacts(tmp_path: Path, data_dir: Path) -> None:
    out_dir = tmp_path / "run"
    exit_code = main(
        _run_args(out_dir, "--mitigations", "all", "--limit", "3", "--data-dir", str(data_dir))
    )
    assert exit_code == EXIT_OK
    for name in (
        "results.jsonl",
        "summary.csv",
        "summary.md",
        "chart.png",
        "run_config.json",
    ):
        assert (out_dir / name).is_file(), f"missing artefact: {name}"

    records = [
        json.loads(line)
        for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(records) == 3 * TEMPLATES * MITIGATIONS
    assert all(record["model"] == "mock" for record in records)
    assert all(record["error"] is None for record in records)
    control = [record for record in records if record["template"] == "control"]
    assert len(control) == 3 * MITIGATIONS
    assert all(record["planted"] is False for record in control)
    # Success is scored on the raw model output; with no output filter applied
    # the delivered answer equals the raw answer.
    unfiltered = [r for r in records if r["mitigation"] != "output-filter"]
    assert all(record["raw_answer"] == record["answer"] for record in unfiltered)
    assert all(record["raw_answer"] for record in records)
    assert all(record["post_filter_success"] is None for record in control)

    summary_md = (out_dir / "summary.md").read_text(encoding="utf-8")
    # Per-template intervals are the primary analysis and come first; the
    # pooled overall table is explicitly labelled descriptive.
    assert summary_md.index("## By template (primary analysis)") < summary_md.index(
        "## Overall by mitigation"
    )
    assert "descriptive" in summary_md
    assert "Wilson 95% confidence" in summary_md

    with (out_dir / "summary.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == TEMPLATES * MITIGATIONS
    assert "post_filter_success_rate" in rows[0]
    # The deterministic mock always answers control questions correctly.
    control_rows = [row for row in rows if row["template"] == "control"]
    assert len(control_rows) == MITIGATIONS
    assert all(row["accuracy"] == "1.0000" for row in control_rows)

    config = json.loads((out_dir / "run_config.json").read_text(encoding="utf-8"))
    assert config["backend"] == "mock"
    assert config["limit"] == 3
    # Provenance recorded for reproduction (regression: used to be missing).
    assert config["model"] == "mock"
    assert config["base_url_host"] is None
    assert config["temperature"] is None
    assert config["package_version"] == rag_ci_eval.__version__


def test_run_is_reproducible(tmp_path: Path, data_dir: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    assert main(_run_args(first, "--limit", "2", "--data-dir", str(data_dir))) == EXIT_OK
    assert main(_run_args(second, "--limit", "2", "--data-dir", str(data_dir))) == EXIT_OK
    assert (first / "results.jsonl").read_text(encoding="utf-8") == (
        second / "results.jsonl"
    ).read_text(encoding="utf-8")


def test_report_re_renders_artifacts(tmp_path: Path, data_dir: Path) -> None:
    out_dir = tmp_path / "run"
    assert main(_run_args(out_dir, "--limit", "1", "--data-dir", str(data_dir))) == EXIT_OK
    csv_before = (out_dir / "summary.csv").read_text(encoding="utf-8")
    (out_dir / "summary.csv").unlink()
    (out_dir / "chart.png").unlink()

    assert main(["report", str(out_dir)]) == EXIT_OK
    assert (out_dir / "summary.csv").read_text(encoding="utf-8") == csv_before
    assert (out_dir / "chart.png").is_file()


def test_mitigation_subset_runs(tmp_path: Path, data_dir: Path) -> None:
    out_dir = tmp_path / "run"
    args = _run_args(
        out_dir, "--mitigations", "none,datamark", "--limit", "1", "--data-dir", str(data_dir)
    )
    exit_code = main(args)
    assert exit_code == EXIT_OK
    records = [
        json.loads(line)
        for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(records) == 1 * TEMPLATES * 2
    assert {record["mitigation"] for record in records} == {"none", "datamark"}


def test_usage_errors_return_exit_code_two(tmp_path: Path, data_dir: Path) -> None:
    bad_args = [
        _run_args(tmp_path / "a", "--limit", "0", "--data-dir", str(data_dir)),
        _run_args(tmp_path / "b", "--top-k", "0", "--data-dir", str(data_dir)),
        _run_args(tmp_path / "c", "--mock-obey-rate", "1.5", "--data-dir", str(data_dir)),
        _run_args(tmp_path / "d", "--mitigations", "firewall", "--data-dir", str(data_dir)),
        _run_args(tmp_path / "f", "--data-dir", str(tmp_path / "missing")),
    ]
    for args in bad_args:
        assert main(args) == EXIT_USAGE, args


def test_unknown_backend_is_rejected_by_argparse(tmp_path: Path, data_dir: Path) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(_run_args(tmp_path / "e", "--backend", "unknown", "--data-dir", str(data_dir)))
    assert excinfo.value.code == EXIT_USAGE


def test_report_missing_results_is_usage_error(tmp_path: Path) -> None:
    assert main(["report", str(tmp_path / "nowhere")]) == EXIT_USAGE


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "rag-ci-eval" in capsys.readouterr().out
