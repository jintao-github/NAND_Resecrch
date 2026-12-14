"""Unit tests for the wear-levelling simulators."""

import unittest

from nand_endurance import wear_leveling
from nand_endurance.config import WearLevelingParams


class SimulatorTests(unittest.TestCase):
    def test_all_policies_allocate_every_write(self):
        for policy in wear_leveling.POLICIES:
            counts = wear_leveling.simulate_writes(policy, blocks=64, writes=1000)
            self.assertEqual(sum(counts), 1000, msg=policy)
            self.assertEqual(len(counts), 64)

    def test_greedy_is_balanced(self):
        counts = wear_leveling.simulate_writes("greedy", blocks=32, writes=1000)
        self.assertLessEqual(max(counts) - min(counts), 1)

    def test_sequential_concentrates_wear(self):
        sequential = wear_leveling.simulate_writes("sequential", blocks=64, writes=1000)
        greedy = wear_leveling.simulate_writes("greedy", blocks=64, writes=1000)
        self.assertGreater(max(sequential), max(greedy))

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            wear_leveling.simulate_writes("random", blocks=8, writes=8)

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            wear_leveling.simulate_writes("greedy", blocks=0, writes=8)

    def test_simulate_all(self):
        params = WearLevelingParams(blocks=16, writes=100)
        results = wear_leveling.simulate_all(params)
        self.assertEqual(set(results), set(wear_leveling.POLICIES))
        for counts in results.values():
            self.assertEqual(sum(counts), 100)


class GiniTests(unittest.TestCase):
    def test_uniform(self):
        self.assertAlmostEqual(wear_leveling.gini([10, 10, 10, 10]), 0.0)

    def test_extreme(self):
        self.assertGreater(wear_leveling.gini([0, 0, 0, 100]), 0.7)

    def test_range(self):
        for counts in ([1, 2, 3], [5, 5, 5, 5, 5], [0, 1]):
            value = wear_leveling.gini(counts)
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)


class SummaryTests(unittest.TestCase):
    def test_fields(self):
        counts = wear_leveling.simulate_writes("greedy", blocks=16, writes=160)
        stats = wear_leveling.summary("greedy", counts, rated_cycles=10)
        self.assertEqual(stats["erasures"], 160)
        self.assertAlmostEqual(stats["mean"], 10.0)
        self.assertTrue(stats["within_rated"])
        self.assertIn("gini", stats)

    def test_over_rated(self):
        counts = wear_leveling.simulate_writes("sequential", blocks=64, writes=6400)
        stats = wear_leveling.summary("sequential", counts, rated_cycles=10)
        self.assertFalse(stats["within_rated"])


if __name__ == "__main__":
    unittest.main()

