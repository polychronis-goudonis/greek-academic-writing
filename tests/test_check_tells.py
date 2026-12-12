"""Tests for scripts/check_tells.py. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check_tells.py")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import check_tells as ct  # noqa: E402


def scan(name, *args):
    out = subprocess.run([sys.executable, SCRIPT, os.path.join(FIX, name), "--json", *args],
                         capture_output=True, text=True)
    return json.loads(out.stdout), out.returncode


class Baseline(unittest.TestCase):
    def test_baseline_loads_all_fields(self):
        self.assertIsNotNone(ct.ACAD)
        for f in ct.FIELDS:
            self.assertIn(f, ct.ACAD["max"])
            self.assertGreater(ct.ACAD["max"][f]["total"], ct.ACAD["p90"][f]["total"])

    def test_field_order_matches_measurements(self):
        # humanities theses use more of these patterns than engineering theses
        self.assertGreater(ct.ACAD["max"]["hum"]["total"], ct.ACAD["max"]["stem"]["total"])


class GreekScan(unittest.TestCase):
    def test_ai_sample_is_flagged(self):
        r, code = scan("el_ai.md", "--field", "stem")
        self.assertEqual(r["metrics"]["language"], "el")
        self.assertGreaterEqual(r["summary"]["high_flags"], 1)
        self.assertEqual(code, 2)
        msgs = " ".join(f["message"] for f in r["flags"])
        self.assertIn("all pattern families together", msgs)
        self.assertIn("Title Case", msgs)

    def test_plain_sample_is_clean(self):
        r, code = scan("el_plain.md", "--field", "stem")
        self.assertEqual(r["summary"]["high_flags"], 0)
        self.assertEqual(r["summary"]["all_matches"], 0)

    def test_every_field_runs(self):
        for f in ct.FIELDS:
            r, _ = scan("el_ai.md", "--field", f)
            self.assertEqual(r["metrics"]["field"], f)

    def test_news_genre_runs(self):
        r, _ = scan("el_ai.md", "--genre", "news")
        self.assertIsNone(r["metrics"]["field"])


class AiSamples(unittest.TestCase):
    def test_chat_layout_flagged_in_all_samples(self):
        import glob
        files = glob.glob(os.path.join(HERE, "ai_samples", "*", "*.md"))
        files = [f for f in files if not f.endswith("README.md")]
        self.assertEqual(len(files), 30)
        for f in files:
            out = subprocess.run([sys.executable, SCRIPT, f, "--json", "--field", os.path.basename(os.path.dirname(f))],
                                 capture_output=True, text=True)
            r = json.loads(out.stdout)
            self.assertTrue(any(x["message"].startswith("chat-style") for x in r["flags"]), f)


class Helpers(unittest.TestCase):
    def test_norm_strips_accents_and_final_sigma(self):
        self.assertEqual(ct.norm("Συνοψίζοντας"), "συνοψιζοντασ")

    def test_title_case_detection(self):
        self.assertTrue(ct.is_title_case("Βασική Αρχή Λειτουργίας", "el"))
        self.assertFalse(ct.is_title_case("Βασική αρχή λειτουργίας", "el"))


if __name__ == "__main__":
    unittest.main()
