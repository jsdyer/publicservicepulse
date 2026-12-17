import copy
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh


def row(**changes):
    result = dict.fromkeys(refresh.HEADERS, "")
    result.update(LEVEL1ID="00", LEVEL2ID="0", LEVEL3ID="0", LEVEL4ID="0", LEVEL5ID="0",
                  SURVEYR="2024", QUESTION="Q01", TITLE_E="Question 1. Part one,\npart two",
                  DEPT_E="Public Service", POSITIVE="79", ANSCOUNT="186345")
    result.update(changes)
    return result


def stream(*rows):
    text = io.StringIO()
    out = csv.DictWriter(text, sorted(refresh.HEADERS, reverse=True))
    out.writeheader()
    out.writerows(rows)
    text.seek(0)
    return text


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((refresh.WEB / "survey-2024.json").read_text("utf-8"))

    def test_release_and_reference_rows(self):
        refresh.verify_bundle(refresh.WEB)
        self.assertEqual(self.data["series"]["00-0"]["Q01"][-1], [79, 186345])
        self.assertEqual(self.data["questions"]["Q58"]["measure"], ["No"])
        self.assertEqual(self.data["series"]["25-0"]["Q72"][-1], "X")

    def test_swapping_two_complete_rows_is_detected_even_with_unchanged_totals(self):
        data = copy.deepcopy(self.data)
        a, b = data["series"]["95-155"], data["series"]["95-156"]
        a["Q07"], b["Q07"] = b["Q07"], a["Q07"]
        with self.assertRaisesRegex(ValueError, "derived SHA"):
            refresh.validate(data)

    def test_fail_closed_on_source_drift_or_truncation(self):
        cases = [(io.StringIO("LEVEL1ID,POSITIVE\n01,99\n"), "schema"),
                 (stream(row(), row()), "Duplicate"),
                 (stream(row()), "67,910"),
                 (stream(row(DEMCODE="1")), "breakdown"),
                 (stream(row(SURVEYR="2021")), "department or year"),
                 (stream(row(POSITIVE="101")), "percentage"),
                 (stream(row(ANSCOUNT="")), "count"),
                 (stream(row(), row(SURVEYR="2022", DEPT_E="Changed")), "drift")]
        for source, error in cases:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                refresh.extract(source)

    def test_real_zero_and_each_omission_code(self):
        self.assertEqual(refresh.read_cell(row(POSITIVE="0")), [0, 186345])
        for source, label in (("X", "X"), ("9999", "unscored"), ("", "blank")):
            self.assertEqual(refresh.read_cell(row(POSITIVE=source)), label)

    def test_validate_presets_beyond_initial_topics(self):
        with tempfile.TemporaryDirectory() as d:
            web = Path(d)
            cfg = json.loads((refresh.WEB / "config.json").read_text())
            cfg["topics"]["Q93"] = "Phoenix"
            (web / cfg["snapshot"]).write_bytes(refresh.encode(self.data))
            (web / "config.json").write_bytes(refresh.encode(cfg))
            refresh.verify_bundle(web)
            cfg["topics"]["NO"] = "Nonexistent"
            (web / "config.json").write_bytes(refresh.encode(cfg))
            with self.assertRaisesRegex(ValueError, "preset"):
                refresh.verify_bundle(web)
