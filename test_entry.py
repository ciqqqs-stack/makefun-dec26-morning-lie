import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import main

HERE = Path(__file__).resolve().parent


class TestEntry(unittest.TestCase):
    def test_line_limits(self):
        self.assertTrue(1 <= len(main.LINE) <= 240)
        self.assertNotIn("\n", main.LINE)
        self.assertEqual(main.LINE.strip(), main.LINE)
        # One sentence only — no second sentence.
        self.assertEqual(main.LINE.count("."), 1)
        self.assertTrue(main.LINE.endswith("."))

    def test_line_is_exactly_205_chars_and_valid(self):
        self.assertEqual(len(main.LINE), 205)
        self.assertEqual(main.validate(), [])
        self.assertEqual(main.validate(main.LINE), [])

    def test_validate_reports_specific_errors(self):
        cases = [
            ("", "must not be empty"),
            ("x" * 240 + ".", "over the 240 limit"),
            ("One.\nTwo.", "must not contain a newline"),
            (" One sentence.", "leading or trailing whitespace"),
            ("One  sentence.", "double spaces"),
            ("One\tsentence.", "control characters"),
            ("No full stop", "exactly one full stop, found 0"),
            ("One. Two.", "exactly one full stop, found 2"),
            ("Really? Yes.", "one sentence; found '?'"),
            ("Wow! Yes.", "one sentence; found '!'"),
            ("Ends wrong,", "must end with a full stop"),
        ]
        for line, fragment in cases:
            with self.subTest(line=line):
                errors = main.validate(line)
                self.assertTrue(
                    any(fragment in e for e in errors),
                    f"{fragment!r} not in {errors!r}")
        self.assertEqual(
            main.validate(None), ["line must be a string, got NoneType"])

    def test_output_path_resolution(self):
        self.assertEqual(
            main.output_path("/tmp/somewhere"),
            Path("/tmp/somewhere/entry.txt"))
        with mock.patch.dict(os.environ, {"MAKEFUN_OUTPUT_DIR": "/tmp/env"}):
            self.assertEqual(main.output_path(), Path("/tmp/env/entry.txt"))
        # Empty env var must not silently mean the current directory.
        with mock.patch.dict(os.environ, {"MAKEFUN_OUTPUT_DIR": ""}):
            self.assertEqual(main.output_path(), Path("/output/entry.txt"))
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(main.output_path(), Path("/output/entry.txt"))

    def test_write_entry_exact_bytes_and_nested_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            nested = Path(tmp) / "a" / "b"
            destination = main.write_entry(output_dir=nested)
            self.assertEqual(destination, nested / "entry.txt")
            self.assertEqual(
                destination.read_bytes(),
                (main.LINE + "\n").encode("utf-8"))
            # Rewriting is idempotent: identical bytes, no appending.
            main.write_entry(output_dir=nested)
            self.assertEqual(
                destination.read_bytes(),
                (main.LINE + "\n").encode("utf-8"))

    def test_write_entry_rejects_invalid_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "exactly one full stop"):
                main.write_entry("One. Two.", output_dir=tmp)
            self.assertFalse((Path(tmp) / "entry.txt").exists())

    def test_writes_entry_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "MAKEFUN_OUTPUT_DIR": tmp}
            result = subprocess.run(
                [sys.executable, "-P", "-s", "main.py"],
                cwd=HERE, env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertIn("(205 characters)", result.stdout)
            self.assertEqual(
                (Path(tmp) / "entry.txt").read_bytes(),
                (main.LINE + "\n").encode("utf-8"))
            text = (Path(tmp) / "entry.txt").read_text(encoding="utf-8")
            lines = text.splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(lines[0], main.LINE)
            self.assertTrue(1 <= len(lines[0]) <= 240)


if __name__ == "__main__":
    unittest.main()
