"""Command line interface for the endurance experiments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from . import calibration, dataset, experiment, report
from .config import ExperimentConfig

__all__ = ["build_parser", "main"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nand-endurance",
        description="NAND flash endurance / retention / read-disturb analysis",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        default="configs/experiment.json",
        help="path to the experiment config JSON",
    )
    common.add_argument("--out", default=None, help="output directory override")

    sub.add_parser("simulate", parents=[common], help="run endurance/retention/disturb sweeps")
    sub.add_parser("wear-level", parents=[common], help="run wear-levelling policies")

    report_cmd = sub.add_parser("report", help="render the Markdown report")
    report_cmd.add_argument("--processed", default="data/processed")
    report_cmd.add_argument("--out", default="results", dest="report_out")

    sub.add_parser("all", parents=[common], help="simulate + wear-level + report")

    fit_cmd = sub.add_parser("fit", parents=[common], help="fit endurance parameters to measurements")
    fit_cmd.add_argument(
        "--measurements",
        default="data/raw/pe_cycle_sample.csv",
        help="CSV with cycles and either rber or errors/bits columns",
    )

    return parser


def _load(path: str) -> ExperimentConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise SystemExit(f"config not found: {config_path}")
    return ExperimentConfig.load(config_path)


def _print_simulation(summary: dict) -> None:
    limits = summary["limits"]
    points = summary["points"]
    print(f"device            : {summary['device']['name']}")
    print(f"rated P/E         : {summary['device']['rated_pe_cycles']}")
    print(f"ECC limit RBER    : {limits['ecc_limit_rber']:.3e} (P_fail <= {limits['failure_target']})")
    print(f"cycles to limit   : {limits['cycles_to_limit']}")
    print(f"RBER @ rated      : {points['rber_at_rated_cycles']:.3e}")
    print(f"bad blocks @rated : {points['bad_blocks_at_rated']}")


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command in ("simulate", "all"):
            cfg = _load(args.config)
            summary = experiment.run_simulation(cfg, args.out)
            print("[simulate] datasets written to", args.out or cfg.output_dir)
            _print_simulation(summary)

        if args.command in ("wear-level", "all"):
            cfg = _load(args.config)
            stats = experiment.run_wear_leveling(cfg, args.out)
            print("[wear-level] per-policy summary")
            for name in sorted(stats):
                item = stats[name]
                print(
                    f"  {name:<12} max={item['max']:<6} mean={item['mean']:<8} "
                    f"gini={item['gini']:.3f} within_rated={item['within_rated']}"
                )

        if args.command in ("report", "all"):
            if args.command == "all":
                processed = args.out or _load(args.config).output_dir
                path = report.build(processed_dir=processed, out_dir="results")
            else:
                path = report.build(processed_dir=args.processed, out_dir=args.report_out)
            print("[report] written to", path)

        if args.command == "fit":
            cfg = _load(args.config)
            points = calibration.load_measurements(args.measurements)
            result = calibration.fit_power_law(
                points,
                fresh_rber=cfg.device.fresh_rber,
                saturation=cfg.endurance.saturation_rber,
            )
            out_dir = dataset.ensure_dir(args.out or cfg.output_dir)
            (out_dir / "fit.json").write_text(
                json.dumps({"measurements": args.measurements, **result}, indent=2, ensure_ascii=False)
                + "\n",
                encoding="utf-8",
            )
            print("[fit] measurements:", args.measurements)
            print(f"  wear_scale = {result['wear_scale']}")
            print(f"  beta       = {result['beta']}")
            print(f"  log_rmse   = {result['log_rmse']} over {result['points']} points")
            print("[fit] written to", out_dir / "fit.json")
    except (FileNotFoundError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
