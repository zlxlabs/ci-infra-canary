import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from e2e_appeal_probe import run_user_label_echo


class TestE2EAppealProbe(unittest.TestCase):
    def test_run_user_label_echo(self) -> None:
        self.assertEqual(run_user_label_echo("hello"), "hello")
