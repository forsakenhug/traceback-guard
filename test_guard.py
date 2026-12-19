from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("guard.py")


class TracebackGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)

    def crash(self, code):
        run = subprocess.run([sys.executable, "-c", code], cwd=self.path, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        return run.stderr.decode("utf-8")

    def check(self, raw, filtered):
        self.path.joinpath("raw.log").write_bytes(raw.encode())
        self.path.joinpath("filtered.log").write_bytes(filtered.encode())
        return subprocess.run([sys.executable, str(CLI), "raw.log", "filtered.log"],
                              cwd=self.path, capture_output=True, text=True)

    def test_reported_filter_loses_distinct_key_errors(self):
        for field in ("warning_flag", "warning_level"):
            with self.subTest(field=field):
                raw = self.crash(f"raise KeyError({field!r})")
                self.assertIn(f"KeyError: '{field}'", raw)
                filtered = "\n".join(line for line in raw.splitlines() if "warning" not in line.lower())
                self.assertEqual(self.check(raw, filtered).returncode, 1)

    def test_ordinary_warning_can_be_removed(self):
        raw = self.crash("import warnings; warnings.warn('ordinary', RuntimeWarning); raise ValueError('invalid warning category')")
        self.assertIn("RuntimeWarning: ordinary", raw)
        kept = raw[raw.index("Traceback (most recent call last):"):]
        self.assertEqual(self.check(raw, kept).returncode, 0)

    def test_promoted_warning_is_a_terminal_exception(self):
        raw = self.crash("import warnings; warnings.simplefilter('error'); warnings.warn('fatal fixture', RuntimeWarning)")
        self.assertIn("RuntimeWarning: fatal fixture", raw)
        self.assertEqual(self.check(raw, raw).returncode, 0)
        self.assertEqual(self.check(raw, raw.replace("RuntimeWarning: fatal fixture", "")).returncode, 1)

    def test_chained_records_keep_order(self):
        raw = self.crash("try:\n raise KeyError('original')\nexcept KeyError as e:\n raise ValueError('wrapper') from e")
        result = self.check(raw, raw)
        self.assertEqual(result.returncode, 0)
        self.assertIn("2 traceback", result.stdout)

    def test_inconclusive_is_not_a_pass(self):
        self.assertEqual(self.check("plain message\n", "").returncode, 2)
        self.assertEqual(self.check("  + Exception Group Traceback (most recent call last):\n", "").returncode, 2)


if __name__ == "__main__":
    unittest.main()
