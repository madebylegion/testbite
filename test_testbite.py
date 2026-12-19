"""Self-check: weak tests must leave survivors, strong tests must leave none."""
import contextlib
import io
import os
import unittest

import testbite

STATS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples", "stats")


def run(tests):
    old = os.getcwd()
    os.chdir(STATS)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return testbite.main(
                ["stats.py", "--test-cmd", f"python -m unittest tests.{tests}"])
    finally:
        os.chdir(old)


class SelfCheck(unittest.TestCase):
    def test_weak_tests_leave_survivors(self):
        self.assertEqual(run("test_weak"), 1)

    def test_strong_tests_leave_none(self):
        self.assertEqual(run("test_strong"), 0)

    def test_mutator_changes_code(self):
        src = "def f(a, b):\n    return a < b\n"
        text, info = testbite.make_mutant(src, 0)
        self.assertIn("a <= b", text)
        self.assertEqual(info, (2, "a < b", "a <= b"))


if __name__ == "__main__":
    unittest.main()
