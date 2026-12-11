import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from e2e_appeal_probe import save_json_config


class TestE2EAppealProbe(unittest.TestCase):
    def test_save_json_config(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "cfg.json"
            save_json_config(target, {"ok": True})
            self.assertEqual(target.read_text(encoding="utf-8"), '{"ok": true}')
