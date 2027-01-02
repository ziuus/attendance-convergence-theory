"""Portable redirected receipts with fictional multilingual course names only."""
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
NAME = "Fictional — മലയാളം café 🧪"
FIXTURE = {"target_percent": "75.5", "courses": [{
    "name": NAME, "attended": 30, "held": 40,
    "events": ["cancelled", "pending_leave", "attended"],
    "remaining_after_events": 5,
}]}


class ReceiptOutputEncoding(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="attendance-stdout-fixture-")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.source = self.home / "plan.json"
        self.contents = json.dumps(FIXTURE, ensure_ascii=False).encode("utf-8")
        self.source.write_bytes(self.contents)

    def command(self, script, *args):
        # Optional installed console-script directory for genuine wheel replay.
        installed = os.environ.get("ATTENDANCE_TEST_BIN")
        if installed:
            executable = "attendance-event-plan" if script == "event_plan.py" else "attendance-planner"
            if os.name == "nt":
                executable += ".exe"
            return [str(Path(installed) / executable), *map(str, args)]
        return [sys.executable, "-B", str(ROOT / script), *map(str, args)]

    def environment(self, encoding):
        env = {key: value for key, value in os.environ.items()
               if key in ("PATH", "SYSTEMROOT", "WINDIR", "LC_ALL")}
        env.update(HOME=str(self.home), TEMP=str(self.home), TMPDIR=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                   PYTHONIOENCODING=encoding)
        return env

    def invoke(self, script, *args, encoding):
        result = subprocess.run(self.command(script, *args), cwd=self.home,
                                env=self.environment(encoding), capture_output=True, timeout=10)
        self.assertEqual(self.source.read_bytes(), self.contents)
        return result

    def test_multilingual_json_is_identical_utf8_under_legacy_redirected_encodings(self):
        canonical = self.invoke("event_plan.py", self.source, "--json", encoding="utf-8")
        self.assertEqual(canonical.returncode, 0, canonical.stderr)
        receipt = json.loads(canonical.stdout.decode("utf-8"))
        self.assertEqual(receipt["target_fraction"], "151/200")
        self.assertEqual(receipt["courses"][0]["name"], NAME)
        self.assertIn(NAME.encode("utf-8"), canonical.stdout)
        for encoding in ("cp1252", "ascii"):
            with self.subTest(encoding=encoding):
                result = self.invoke("event_plan.py", self.source, "--json", encoding=encoding)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, canonical.stdout)
                self.assertEqual(result.stderr, b"")

    def test_redirected_human_reports_from_both_entrypoints_are_utf8(self):
        for script, args, expected in [
            ("event_plan.py", [self.source], NAME),
            ("attendance.py", ["target", "--attended", "17", "--total", "20", "--percent", "85"],
             "Attendance: 17/20")
        ]:
            canonical = self.invoke(script, *args, encoding="utf-8")
            self.assertEqual(canonical.returncode, 0, canonical.stderr)
            self.assertIn(expected, canonical.stdout.decode("utf-8"))
            for encoding in ("cp1252", "ascii"):
                with self.subTest(script=script, encoding=encoding):
                    result = self.invoke(script, *args, encoding=encoding)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, canonical.stdout)
                    self.assertEqual(result.stderr, b"")

    def test_unpaired_surrogate_in_json_name_is_rejected_without_traceback(self):
        self.contents = json.dumps({**FIXTURE, "courses": [
            {**FIXTURE["courses"][0], "name": "Fictional \ud800"}
        ]}, ensure_ascii=True).encode("utf-8")
        self.source.write_bytes(self.contents)
        result = self.invoke("event_plan.py", self.source, "--json", encoding="ascii")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertIn(b"course name", result.stderr)

    @unittest.skipUnless(os.name == "posix", "requires a POSIX pseudoterminal")
    def test_interactive_legacy_text_escapes_unsupported_characters(self):
        import pty
        master, slave = pty.openpty()
        try:
            process = subprocess.Popen(self.command("event_plan.py", self.source),
                                       cwd=self.home, env=self.environment("ascii"),
                                       stdout=slave, stderr=subprocess.PIPE)
            os.close(slave)
            slave = None
            try:
                _, error = process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                self.fail("fictional CLI did not finish")
            output = bytearray()
            while True:
                try:
                    chunk = os.read(master, 4096)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not chunk:
                    break
                output.extend(chunk)
            self.assertEqual(process.returncode, 0, error)
            self.assertEqual(error, b"")
            text = bytes(output).decode("ascii")
            self.assertIn("Fictional", text)
            self.assertIn("\\u", text)
            self.assertIn("Confirmed: 30/40", text)
            self.assertEqual(self.source.read_bytes(), self.contents)
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)


if __name__ == "__main__":
    unittest.main()
