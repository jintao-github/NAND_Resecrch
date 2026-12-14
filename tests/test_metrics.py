"""Unit tests for error-rate metrics."""

import math
import unittest

from nand_endurance import metrics


class RberTests(unittest.TestCase):
    def test_ratio(self):
        self.assertAlmostEqual(metrics.rber(5, 1000), 0.005)
        self.assertEqual(metrics.rber(0, 8192), 0.0)

    def test_rejects_invalid_input(self):
        with self.assertRaises(ValueError):
            metrics.rber(1, 0)
        with self.assertRaises(ValueError):
            metrics.rber(-1, 10)


class CodewordFailureTests(unittest.TestCase):
    def test_matches_exact_binomial_tail(self):
        n, t, p = 64, 4, 0.05
        expected = sum(
            math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(t + 1, n + 1)
        )
        actual = metrics.codeword_failure_probability(p, n, t)
        self.assertAlmostEqual(actual, expected, places=12)

    def test_limits(self):
        self.assertEqual(metrics.codeword_failure_probability(0.0, 512, 8), 0.0)
        self.assertEqual(metrics.codeword_failure_probability(1.0, 512, 8), 1.0)
        self.assertGreater(metrics.codeword_failure_probability(0.05, 512, 8), 0.9)

    def test_monotonic_in_rber(self):
        values = [
            metrics.codeword_failure_probability(p, 1024, 16)
            for p in (1e-4, 5e-4, 1e-3, 5e-3, 1e-2)
        ]
        self.assertEqual(values, sorted(values))

    def test_rejects_bad_parameters(self):
        with self.assertRaises(ValueError):
            metrics.codeword_failure_probability(0.01, 0, 4)
        with self.assertRaises(ValueError):
            metrics.codeword_failure_probability(0.01, 512, -1)


class MaxSupportedRberTests(unittest.TestCase):
    def test_hits_target(self):
        target = 1e-3
        limit = metrics.max_supported_rber(1024, 16, target_failure=target)
        self.assertLessEqual(metrics.codeword_failure_probability(limit, 1024, 16), target * 1.01)
        self.assertGreater(metrics.codeword_failure_probability(limit * 1.1, 1024, 16), target)

    def test_more_ecc_capacity_raises_limit(self):
        weak = metrics.max_supported_rber(1024, 8)
        strong = metrics.max_supported_rber(1024, 32)
        self.assertGreater(strong, weak)


if __name__ == "__main__":
    unittest.main()

