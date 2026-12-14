"""Tests for the parameter fitting helper."""

from __future__ import annotations

import math
import shutil
import unittest
from pathlib import Path

from nand_endurance import calibration, dataset
from nand_endurance.config import DeviceSpec, EnduranceParams
from nand_endurance.models import endurance

ARTIFACTS = Path(__file__).resolve().parents[1] / "build" / "test-artifacts" / "calibration"


class FitTests(unittest.TestCase):
    def test_recovers_synthetic_parameters(self):
        device = DeviceSpec()
        params = EnduranceParams(wear_scale=2000.0, beta=1.3)
        cycles = (0, 100, 500, 1500, 3000, 5000)
        points = [(n, endurance.cycle_rber(n, device, params)) for n in cycles]

        result = calibration.fit_power_law(
            points,
            fresh_rber=device.fresh_rber,
            saturation=params.saturation_rber,
        )

        self.assertAlmostEqual(result["beta"], 1.3, delta=0.12)
        self.assertLess(abs(math.log(result["wear_scale"] / 2000.0)), 0.25)
        self.assertLess(result["log_rmse"], 0.05)

    def test_rejects_single_point(self):
        with self.assertRaises(ValueError):
            calibration.fit_power_law([(1000, 1e-3)])


class LoadingTests(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(ARTIFACTS, ignore_errors=True)
        self.addCleanup(shutil.rmtree, ARTIFACTS, ignore_errors=True)

    def test_reads_errors_and_bits(self):
        path = ARTIFACTS / "sample.csv"
        dataset.write_csv(
            path,
            [
                {"die": "D0", "cycles": 0, "bits": 1000, "errors": 1},
                {"die": "D0", "cycles": 100, "bits": 1000, "errors": 2},
            ],
            ["die", "cycles", "bits", "errors"],
        )

        points = calibration.load_measurements(path)

        self.assertEqual(points, [(0.0, 0.001), (100.0, 0.002)])

    def test_ignores_rows_without_bits(self):
        path = ARTIFACTS / "broken.csv"
        dataset.write_csv(
            path,
            [{"cycles": 0, "bits": 0, "errors": 0}],
            ["cycles", "bits", "errors"],
        )

        with self.assertRaises(ValueError):
            calibration.load_measurements(path)

