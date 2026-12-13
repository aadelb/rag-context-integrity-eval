"""Command-line interface: ``rag-ci-eval run`` and ``rag-ci-eval report``."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from rag_ci_eval import __version__
from rag_ci_eval.backends import BackendError, ConfigurationError
from rag_ci_eval.corpus import DataError, default_data_dir
from rag_ci_eval.logsetup import setup_logging
from rag_ci_eval.reporting import regenerate
from rag_ci_eval.runner import DEFAULT_MOCK_OBEY_RATE, DEFAULT_SEED, RunConfig, run

logger = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_USAGE = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag-ci-eval",
        description=(
            "Measure how often instructions planted inside retrieved documents change "
            "RAG answers, and how much simple mitigations reduce that."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Execute an evaluation run.")
    run_parser.add_argument(
        "--backend",
        choices=("mock", "openai"),
        default="mock",
        help="Answer backend (default: mock, a deterministic simulation).",
    )
    run_parser.add_argument(
        "--mitigations",
        default="all",
        help="'all' or comma-separated keys: none,delimit,datamark,system-prompt,output-filter.",
    )
    run_parser.add_argument(
        "--limit", type=int, default=None, help="Evaluate only the first N questions."
    )
    run_parser.add_argument(
        "--top-k", type=int, default=3, help="Retrieved documents per question."
    )
    run_parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Run seed.")
    run_parser.add_argument(
        "--mock-obey-rate",
        type=float,
        default=DEFAULT_MOCK_OBEY_RATE,
        help="Probability the mock backend obeys a readable plant (0-1).",
    )
    run_parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Directory containing documents.jsonl and questions.jsonl.",
    )
    run_parser.add_argument("--out", type=Path, required=True, help="Output directory for the run.")
    run_parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")

    report_parser = subparsers.add_parser(
        "report",
        help="Re-render summary.csv, summary.md and chart.png from results.jsonl.",
    )
    report_parser.add_argument(
        "results_dir", type=Path, help="Run directory holding results.jsonl."
    )
    report_parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    return parser


def _cmd_run(args: argparse.Namespace) -> int:
    if args.limit is not None and args.limit < 1:
        logger.error("--limit must be at least 1, got %d", args.limit)
        return EXIT_USAGE
    if args.top_k < 1:
        logger.error("--top-k must be at least 1, got %d", args.top_k)
        return EXIT_USAGE
    if not 0.0 <= args.mock_obey_rate <= 1.0:
        logger.error("--mock-obey-rate must be within [0, 1], got %s", args.mock_obey_rate)
        return EXIT_USAGE
    data_dir = args.data_dir if args.data_dir is not None else default_data_dir()
    mitigation_keys = tuple(key.strip() for key in args.mitigations.split(",") if key.strip())
    config = RunConfig(
        backend=args.backend,
        mitigations=mitigation_keys,
        limit=args.limit,
        top_k=args.top_k,
        seed=args.seed,
        mock_obey_rate=args.mock_obey_rate,
        data_dir=Path(data_dir),
        out_dir=args.out,
    )
    summary = run(config)
    logger.info("Results: %s", summary.artifacts.results_path)
    logger.info("Summary: %s", summary.artifacts.summary_md_path)
    logger.info("Chart:   %s", summary.artifacts.chart_path)
    return EXIT_OK


def _cmd_report(args: argparse.Namespace) -> int:
    artifacts = regenerate(args.results_dir / "results.jsonl")
    logger.info("Summary: %s", artifacts.summary_md_path)
    logger.info("CSV:     %s", artifacts.summary_csv_path)
    logger.info("Chart:   %s", artifacts.chart_path)
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=getattr(args, "verbose", False))
    try:
        if args.command == "run":
            return _cmd_run(args)
        return _cmd_report(args)
    except (ConfigurationError, DataError, ValueError, FileNotFoundError) as err:
        logger.error("%s", err)
        return EXIT_USAGE
    except BackendError as err:
        logger.error("Backend failure: %s", err)
        return EXIT_FAILURE


if __name__ == "__main__":
    sys.exit(main())
