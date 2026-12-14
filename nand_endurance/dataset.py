"""CSV helpers shared by the CLI, the report builder and the tests."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence

__all__ = ["column", "ensure_dir", "read_csv", "write_csv"]


def ensure_dir(path: str | Path) -> Path:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def write_csv(
    path: str | Path,
    rows: Sequence[Dict[str, Any]],
    fieldnames: Optional[Sequence[str]] = None,
) -> Path:
    """Write dictionaries to CSV, creating parent directories as needed."""
    target = Path(path)
    ensure_dir(target.parent)
    rows = list(rows)
    if not rows:
        target.write_text("", encoding="utf-8")
        return target

    fields = list(fieldnames) if fieldnames else list(rows[0].keys())
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return target


def read_csv(path: str | Path) -> List[Dict[str, str]]:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"dataset not found: {target}")
    with target.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def column(rows: Iterable[Dict[str, str]], key: str) -> List[float]:
    """Extract a numeric column from CSV rows."""
    return [float(row[key]) for row in rows]

