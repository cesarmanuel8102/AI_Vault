"""CLI entry point for the Day1 screener trial package."""
from __future__ import annotations

import sys

from ibkr_paper_30d.screener_trial.runner import main

if __name__ == "__main__":
    sys.exit(main())
