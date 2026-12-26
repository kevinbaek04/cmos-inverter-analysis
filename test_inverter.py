"""Run with python -m unittest -v."""
import tempfile
import unittest
from pathlib import Path

from inverter import demo, read_pairs, switching_point, transfer_curve


class SwitchingTests(unittest.TestCase):
    def estimate(self, samples):
        return switching_point(transfer_curve(samples))

    def test_exact_sample(self):
        self.assertEqual(self.estimate([(0, 5), (2.5, 2.5), (5, 0)]), 2.5)

    def test_interpolation(self):
        self.assertAlmostEqual(self.estimate([(2, 3), (3, 0)]), 2.25)

    def test_repeated_levels_and_outlier(self):
        pairs = [(5, 0), (0, 5), (2, 2), (2, 4.9), (2, 1.9)]
        self.assertEqual(self.estimate(pairs), 2)

    def test_ambiguous(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            self.estimate([(0, 5), (1, 0), (2, 3), (4, 0)])

    def test_bad_sweeps(self):
        for pairs in ([], [(1, 1)], [(0, 5), (1, 4)], [(0, float("nan")), (5, 0)]):
            with self.subTest(pairs=pairs), self.assertRaises(ValueError):
                self.estimate(pairs)

    def test_csv_formats(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sweep.csv"
            for text in ("vin,vout\n0,5\n5,0\n",
                         "Scope\nTime,1 (VOLT),2 (VOLT),\n0,0,5,\n1,5,0,\n"):
                path.write_text(text, encoding="utf-8-sig")
                self.assertEqual(self.estimate(read_pairs(path)), 2.5)
            path.write_text("vin,vout\n1,?\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                list(read_pairs(path))

    def test_demo(self):
        self.assertAlmostEqual(self.estimate(demo()), 2.245, places=2)
