"""Experiment orchestration: run the models and persist the datasets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from . import dataset, wear_leveling
from .config import ExperimentConfig
from .metrics import codeword_failure_probability, max_supported_rber, round_sig
from .models import disturb, endurance, retention

__all__ = ["run_simulation", "run_wear_leveling", "rber_at_cycles"]


def rber_at_cycles(rows: List[Dict[str, Any]], cycles: int) -> float | None:
    """Linearly interpolate the simulated RBER at an arbitrary cycle count."""
    if not rows:
        return None
    points = sorted((int(row["cycles"]), float(row["rber"])) for row in rows)
    if cycles <= points[0][0]:
        return points[0][1]
    if cycles >= points[-1][0]:
        return points[-1][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= cycles <= x1:
            span = x1 - x0
            if span == 0:
                return y0
            ratio = (cycles - x0) / span
            return y0 + (y1 - y0) * ratio
    return points[-1][1]


def run_simulation(cfg: ExperimentConfig, out_dir: str | Path | None = None) -> Dict[str, Any]:
    """Run the endurance / retention / disturb sweeps and write their CSVs."""
    out = dataset.ensure_dir(out_dir or cfg.output_dir)
    device = cfg.device

    rows = endurance.simulate(device, cfg.endurance)
    for row in rows:
        base = float(row["rber"])
        row["retention_rber"] = round_sig(
            retention.retention_rber(base, cfg.retention.hours, cfg.retention)
        )
        row["disturb_rber"] = round_sig(
            disturb.disturb_rber(base, cfg.disturb.reads, cfg.disturb)
        )
    dataset.write_csv(
        out / "endurance_sweep.csv",
        rows,
        ["cycles", "rber", "codeword_failure_probability", "bad_blocks", "retention_rber", "disturb_rber"],
    )

    retention_rows = retention.sweep(device.fresh_rber, cfg.retention)
    dataset.write_csv(
        out / "retention_sweep.csv",
        retention_rows,
        ["hours", "temperature_c", "acceleration", "rber"],
    )

    disturb_rows = disturb.sweep(device.fresh_rber, cfg.disturb, device)
    dataset.write_csv(out / "disturb_sweep.csv", disturb_rows, ["reads", "rber", "increment"])

    limit_rber = max_supported_rber(device.codeword_bits, device.ecc_correctable_bits)
    limit_cycles = None
    for row in rows:
        if float(row["codeword_failure_probability"]) > 1e-3:
            limit_cycles = int(row["cycles"])
            break

    rated_rber = rber_at_cycles(rows, device.rated_pe_cycles) or device.fresh_rber
    retention_extra = retention.retention_rber(rated_rber, cfg.retention.hours, cfg.retention)
    disturb_extra = disturb.disturb_rber(rated_rber, cfg.disturb.reads, cfg.disturb)

    summary: Dict[str, Any] = {
        "device": {
            "name": device.name,
            "page_size_bytes": device.page_size_bytes,
            "pages_per_block": device.pages_per_block,
            "blocks": device.total_blocks,
            "raw_capacity_gib": round(device.raw_capacity_gib, 3),
            "codeword_bits": device.codeword_bits,
            "ecc_correctable_bits": device.ecc_correctable_bits,
            "rated_pe_cycles": device.rated_pe_cycles,
            "fresh_rber": device.fresh_rber,
        },
        "limits": {
            "ecc_limit_rber": limit_rber,
            "failure_target": 1e-3,
            "cycles_to_limit": limit_cycles,
        },
        "points": {
            "rber_at_rated_cycles": rated_rber,
            "rber_at_max_cycles": rber_at_cycles(rows, cfg.endurance.max_cycles),
            "retention_rber": round_sig(retention_extra),
            "disturb_rber": round_sig(disturb_extra),
            "bad_blocks_at_rated": int(
                round(
                    endurance.bad_block_fraction(device.rated_pe_cycles, device, cfg.endurance)
                    * device.total_blocks
                )
            ),
        },
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def run_wear_leveling(cfg: ExperimentConfig, out_dir: str | Path | None = None) -> Dict[str, Any]:
    """Run every wear-levelling policy and write the per-block CSV plus stats."""
    out = dataset.ensure_dir(out_dir or cfg.output_dir)
    params = cfg.wear_leveling
    results = wear_leveling.simulate_all(params)

    rows: List[Dict[str, Any]] = []
    stats = {}
    for policy, counts in results.items():
        for block, count in enumerate(counts):
            rows.append({"policy": policy, "block": block, "erase_count": count})
        stats[policy] = wear_leveling.summary(policy, counts, cfg.device.rated_pe_cycles)

    dataset.write_csv(out / "wear_level.csv", rows, ["policy", "block", "erase_count"])
    (out / "wear_summary.json").write_text(
        json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return stats
