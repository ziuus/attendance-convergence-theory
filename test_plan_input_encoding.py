"""Actual local-file CLI import regression with fictional records only."""
import codecs
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parent / "event_plan.py"
FIXTURE = {
    "target_percent": "75.5",
    "courses": [{
        "name": "Fictional — മലയാളം",
        "attended": 30,
        "held": 40,
        "events": ["cancelled", "pending_leave", "attended"],
        "remaining_after_events": 5,
    }],
}


class PlanInputEncodingTest(unittest.TestCase):
    def invoke(self, contents):
        with tempfile.TemporaryDirectory(prefix="attendance-plan-") as directory:
            source = Path(directory) / "plan.json"
            source.write_bytes(contents)
            result = subprocess.run(
                [sys.executable, str(CLI), str(source), "--json"],
                cwd=directory, capture_output=True, encoding="utf-8",
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                timeout=10, check=False,
            )
            self.assertEqual(source.read_bytes(), contents)
        return result

    def test_utf8_bom_matches_unmarked_utf8(self):
        plain = json.dumps(FIXTURE, ensure_ascii=False).encode("utf-8")
        unmarked = self.invoke(plain)
        marked = self.invoke(codecs.BOM_UTF8 + plain)
        self.assertEqual(unmarked.returncode, 0, unmarked.stderr)
        self.assertEqual(marked.returncode, 0, marked.stderr)
        self.assertEqual(marked.stdout, unmarked.stdout)
        receipt = json.loads(marked.stdout)
        self.assertEqual(receipt["target_fraction"], "151/200")
        self.assertEqual(receipt["courses"][0]["name"], FIXTURE["courses"][0]["name"])
        self.assertEqual(receipt["courses"][0]["pending_leave_periods_assumed_missed"], 1)

    def test_bom_does_not_bypass_duplicate_or_nonfinite_rejection(self):
        duplicate = b'{"target_percent":"75","target_percent":"80","courses":[]}'
        nonfinite = b'{"target_percent":NaN,"courses":[]}'
        for raw, expected in (
            (duplicate, "duplicate JSON key: target_percent"),
            (nonfinite, "invalid JSON number: NaN"),
        ):
            for prefix in (b"", codecs.BOM_UTF8):
                with self.subTest(expected=expected, marked=bool(prefix)):
                    result = self.invoke(prefix + raw)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(expected, result.stderr)
                    self.assertEqual(result.stdout, "")

    def test_utf16_and_invalid_utf8_still_rejected(self):
        plain = json.dumps(FIXTURE, ensure_ascii=False)
        for raw in (plain.encode("utf-16"), b"\xff" + plain.encode("utf-8")):
            with self.subTest(prefix=raw[:2]):
                result = self.invoke(raw)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
