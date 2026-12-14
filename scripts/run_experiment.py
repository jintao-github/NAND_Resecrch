"""Convenience wrapper: run the full pipeline on a config file.

Usage::

    python scripts/run_experiment.py --config configs/experiment.json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nand_endurance.cli import main  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/experiment.json")
    return parser.parse_args()


if __name__ == "__main__":
    raise SystemExit(main(["all", "--config", parse_args().config]))

