import unittest

from stats import std, variance, weighted_mean


class WeakTests(unittest.TestCase):
    """These only check the type of the result, so many errors slip through."""

    def test_weighted_mean(self):
        self.assertIsInstance(weighted_mean([1.0, 2.0, 3.0], [1, 1, 2]), float)

    def test_variance(self):
        self.assertIsInstance(variance([1.0, 2.0, 4.0]), float)

    def test_std(self):
        self.assertIsInstance(std([1.0, 2.0, 4.0]), float)


if __name__ == "__main__":
    unittest.main()
