import unittest
from scripts.e2e_appeal_probe import parse_timeout_seconds


class TestE2EAppealProbe(unittest.TestCase):
    def test_valid_timeout(self) -> None:
        self.assertEqual(parse_timeout_seconds("30"), 30)

    def test_invalid_timeout_returns_zero(self) -> None:
        self.assertEqual(parse_timeout_seconds("bad"), 0)
