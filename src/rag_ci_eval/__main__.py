"""Allow ``python -m rag_ci_eval``."""

from __future__ import annotations

import sys

from rag_ci_eval.cli import main

if __name__ == "__main__":
    sys.exit(main())
