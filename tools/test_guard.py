"""Tests of tools/guard.py, run in a throwaway repository so that nothing here is staged.

    python tools/test_guard.py

Each test builds a small repository holding a copy of the guard and its two lists,
stages a file and runs `guard.py --staged`, which is what the pre-commit hook does.
Standard library only, and Python 3.8 or later, like the guard itself.
"""
import bz2
import gzip
import io
import lzma
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import guard  # noqa: E402

# A synthetic header in the shape of the data controller's export, with one made-up row.
SESSION = b"user_id,read_language,story_id,time_spent_reading\r\n1,en-us,7,95\r\n"
OTHER = b"story_id,pages,words\n7,12,640\n"


def xlsx(cells):
    """A minimal workbook whose shared strings are `cells`."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/sharedStrings.xml", "<sst>" + "".join(
            "<si><t>%s</t></si>" % c for c in cells) + "</sst>")
    return buf.getvalue()


class HeaderRules(unittest.TestCase):
    def test_table_format(self):
        self.assertEqual(guard.table_format("a/b.CSV")[0], ".csv")
        self.assertEqual(guard.table_format("a/b.tsv.gz")[0], ".tsv")
        self.assertIsNotNone(guard.table_format("x.csv.xz")[1])
        self.assertIsNone(guard.table_format("notes.md"))
        self.assertIsNone(guard.table_format("book.xlsx.gz"))

    def check(self, path, raw):
        return guard.session_table(path, lambda n: raw if n is None else raw[:n])

    def test_session_header_is_caught_under_any_name_and_compression(self):
        self.assertTrue(self.check("sample.csv", SESSION))
        self.assertTrue(self.check("renamed/notes.txt", SESSION.replace(b",", b"\t")))
        self.assertTrue(self.check("a.csv.gz", gzip.compress(SESSION)))
        self.assertTrue(self.check("a.csv.xz", lzma.compress(SESSION)))
        self.assertTrue(self.check("a.csv.bz2", bz2.compress(SESSION)))
        self.assertTrue(self.check("a.csv", b'"user_id";"time_spent_reading"\n'))
        self.assertTrue(self.check("a.txt", b"\xff\xfe" + "user_id\ttime_spent_reading\n"
                                   .encode("utf-16-le")))
        self.assertTrue(self.check("book.xlsx", xlsx(["user_id", "time_spent_reading"])))

    def test_other_tables_pass(self):
        self.assertFalse(self.check("a.csv", OTHER))
        self.assertFalse(self.check("a.csv", b"user_id,story_id\n"))
        # Both names must be whole column names, and both must be in the first line.
        self.assertFalse(self.check("a.csv", b"user_ids,time_spent_reading_band\n"))
        self.assertFalse(self.check("a.csv", b"story_id\nuser_id,time_spent_reading\n"))
        self.assertFalse(self.check("a.md", SESSION))
        self.assertFalse(self.check("book.xlsx", xlsx(["user_id", "story_id"])))
        self.assertFalse(self.check("broken.csv.xz", b"not xz at all"))


class Staged(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, "tools"))
        for name in ("guard.py", "frozen.txt", "confidential.txt"):
            shutil.copy(os.path.join(HERE, name), os.path.join(self.dir, "tools", name))
        self.git("init", "-q")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        self.git("add", "tools")
        self.git("commit", "-q", "-m", "guard")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.dir, check=True, capture_output=True)

    def stage(self, path, data):
        full = os.path.join(self.dir, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as fh:
            fh.write(data)
        self.git("add", "-f", path)

    def guard(self):
        p = subprocess.run([sys.executable, "tools/guard.py", "--staged"], cwd=self.dir,
                           capture_output=True, text=True)
        return p.returncode, p.stdout

    def test_renamed_session_table_is_refused(self):
        self.stage("results/table_7.csv", SESSION)
        code, out = self.guard()
        self.assertEqual(code, 1, out)
        self.assertIn("SESSION DATA", out)

    def test_named_sample_is_refused_by_its_pattern(self):
        self.stage("tests/v2_sample_v1/ls_oxford_data_table_sample-Jul24.csv", OTHER)
        code, out = self.guard()
        self.assertEqual(code, 1, out)
        self.assertIn("CONFIDENTIAL", out)

    def test_ordinary_table_passes(self):
        self.stage("results/table_7.csv", OTHER)
        code, out = self.guard()
        self.assertEqual(code, 0, out)

    def test_frozen_prior_rules_cannot_change(self):
        self.stage("preregistration/priors/prior_derivation.md", b"rules\n")
        self.git("commit", "-q", "-m", "rules")
        self.stage("preregistration/priors/prior_derivation.md", b"edited rules\n")
        code, out = self.guard()
        self.assertEqual(code, 1, out)
        self.assertIn("FROZEN", out)


if __name__ == "__main__":
    unittest.main()
