"""Unit tests for the endurance, retention and disturb models."""

import unittest

from nand_endurance.config import DeviceSpec, DisturbParams, EnduranceParams, RetentionParams
from nand_endurance.models import disturb, endurance, retention


class EnduranceModelTests(unittest.TestCase):
    def setUp(self):
        self.device = DeviceSpec()
        self.params = EnduranceParams()

    def test_monotonic_growth(self):
        values = [endurance.cycle_rber(c, self.device, self.params) for c in (0, 100, 1000, 5000)]
        self.assertEqual(values, sorted(values))

    def test_saturates(self):
        saturated = endurance.cycle_rber(10 ** 9, self.device, self.params)
        self.assertAlmostEqual(saturated, self.params.saturation_rber)

    def test_fresh_state(self):
        self.assertEqual(
            endurance.cycle_rber(0, self.device, self.params), self.device.fresh_rber
        )

    def test_cycle_points_shape(self):
        points = endurance.cycle_points(self.params)
        self.assertEqual(points[0], 0)
        self.assertEqual(points[-1], self.params.max_cycles)
        self.assertEqual(points, sorted(set(points)))
        self.assertEqual(len(points), self.params.cycle_points + 1)

    def test_bad_block_growth(self):
        early = endurance.bad_block_fraction(10, self.device, self.params)
        late = endurance.bad_block_fraction(5000, self.device, self.params)
        self.assertLess(early, late)
        self.assertLessEqual(late, 0.05)

    def test_simulation_rows(self):
        rows = endurance.simulate(self.device, self.params)
        self.assertEqual(len(rows), self.params.cycle_points + 1)
        self.assertIn("codeword_failure_probability", rows[0])
        for row in rows:
            self.assertGreaterEqual(row["rber"], 0.0)
            self.assertLessEqual(row["codeword_failure_probability"], 1.0)


class RetentionModelTests(unittest.TestCase):
    def setUp(self):
        self.params = RetentionParams()

    def test_arrhenius_acceleration(self):
        same = retention.acceleration(25.0, 25.0, 1.1)
        hot = retention.acceleration(85.0, 25.0, 1.1)
        self.assertAlmostEqual(same, 1.0)
        self.assertGreater(hot, 100.0)

    def test_monotonic_in_time_and_temperature(self):
        cold = RetentionParams(temperature_c=25.0)
        hot = RetentionParams(temperature_c=85.0)
        short = retention.retention_rber(2e-4, 24.0, hot)
        long = retention.retention_rber(2e-4, 720.0, hot)
        self.assertGreater(long, short)
        self.assertGreater(
            retention.retention_rber(2e-4, 168.0, hot),
            retention.retention_rber(2e-4, 168.0, cold),
        )

    def test_zero_time(self):
        self.assertEqual(retention.retention_rber(2e-4, 0.0, self.params), 0.0)

    def test_sweep_shape(self):
        rows = retention.sweep(2e-4, self.params)
        self.assertEqual(len(rows), 6)
        self.assertEqual({row["temperature_c"] for row in rows}, {25.0, 85.0})


class DisturbModelTests(unittest.TestCase):
    def setUp(self):
        self.params = DisturbParams()

    def test_linear_in_reads(self):
        one = disturb.disturb_rber(2e-4, 1e6, self.params)
        two = disturb.disturb_rber(2e-4, 2e6, self.params)
        self.assertAlmostEqual(two, one * 2)

    def test_zero_reads(self):
        self.assertEqual(disturb.disturb_rber(2e-4, 0, self.params), 0.0)

    def test_sweep_monotonic(self):
        rows = disturb.sweep(2e-4, self.params, DeviceSpec())
        values = [row["rber"] for row in rows]
        self.assertEqual(values, sorted(values))


if __name__ == "__main__":
    unittest.main()

