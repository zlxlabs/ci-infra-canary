import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from e2e_appeal_probe import compute_average


class TestE2EAppealProbe(unittest.TestCase):
    def test_compute_average(self) -> None:
        self.assertEqual(compute_average([2.0, 4.0]), 3.0)
