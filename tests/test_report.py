"""End-to-end test: sweep -> datasets -> Markdown report."""

import json
import shutil
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from nand_endurance import experiment, report
from nand_endurance.config import (
    DeviceSpec,
    DisturbParams,
    EnduranceParams,
    ExperimentConfig,
    RetentionParams,
    WearLevelingParams,
)


def small_config() -> ExperimentConfig:
    return ExperimentConfig(
        device=DeviceSpec(codeword_bits=1024, ecc_correctable_bits=16, total_blocks=256),
        endurance=EnduranceParams(cycle_points=5, max_cycles=2000),
        retention=RetentionParams(),
        disturb=DisturbParams(),
        wear_leveling=WearLevelingParams(blocks=32, writes=800),
    )


class EndToEndTests(unittest.TestCase):
    def test_pipeline(self):
        # Keep artefacts inside the repo: the system temp dir is not writable
        # in every sandbox, and ``build/`` is already ignored by git.
        base = Path(__file__).resolve().parents[1] / "build" / "test-artifacts"
        shutil.rmtree(base, ignore_errors=True)
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        processed = base / "processed"
        results = base / "results"
        cfg = small_config()

        summary = experiment.run_simulation(cfg, processed)
        stats = experiment.run_wear_leveling(cfg, processed)
        self.assertIn("limits", summary)
        self.assertEqual(set(stats), {"sequential", "round_robin", "hot_cold", "greedy"})

        for name in (
            "endurance_sweep.csv",
            "retention_sweep.csv",
            "disturb_sweep.csv",
            "wear_level.csv",
            "summary.json",
            "wear_summary.json",
        ):
            self.assertTrue((processed / name).exists(), msg=name)

        payload = json.loads((processed / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["device"]["codeword_bits"], 1024)

        report_path = report.build(processed, results)
        text = report_path.read_text(encoding="utf-8")
        self.assertIn("关键结论", text)
        self.assertIn("磨损均衡", text)

        charts = sorted((results / "charts").glob("*.svg"))
        self.assertGreaterEqual(len(charts), 4)
        for chart in charts:
            root = ET.parse(chart).getroot()
            self.assertTrue(root.tag.endswith("svg"))

        for link in ("charts/rber_vs_cycles.svg", "charts/wear_max_erase.svg"):
            self.assertIn(link, text)
            self.assertTrue((results / link).exists())


if __name__ == "__main__":
    unittest.main()
