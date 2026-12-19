import unittest

from stats import std, variance, weighted_mean


class StrongTests(unittest.TestCase):
    """Known values, so a changed operator or constant shows up."""

    def test_weighted_mean(self):
        self.assertAlmostEqual(weighted_mean([1.0, 2.0, 3.0], [1, 1, 2]), 2.25)
        self.assertAlmostEqual(weighted_mean([4.0, 8.0], [3, 1]), 5.0)

    def test_variance_default_is_sample(self):
        self.assertAlmostEqual(variance([1.0, 2.0, 4.0]), 7 / 3)

    def test_variance_ddof(self):
        self.assertAlmostEqual(variance([1.0, 2.0, 4.0], ddof=0), 14 / 9)
        self.assertAlmostEqual(variance([1.0, 2.0, 4.0], ddof=2), 14 / 3)

    def test_variance_too_few_values(self):
        with self.assertRaises(ValueError):
            variance([5.0])
        with self.assertRaises(ValueError):
            variance([5.0, 6.0], ddof=2)
        self.assertAlmostEqual(variance([5.0], ddof=0), 0.0)

    def test_std_uses_sample_variance(self):
        self.assertAlmostEqual(std([1.0, 2.0, 4.0]), (7 / 3) ** 0.5)


if __name__ == "__main__":
    unittest.main()
