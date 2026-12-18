import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import database
from app.analyzer import analyze
from app.ocr_parser import extract_candidates

class OCRAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = patch.object(database, "DB_PATH", Path(self.temp.name) / "test.db")
        self.db.start()
        database.init_db()

    def tearDown(self):
        self.db.stop()
        self.temp.cleanup()

    def test_extract_and_analyze(self):
        values = extract_candidates(
            "WBC 7.2 10^3/µL 4 - 11\n"
            "Hemoglobin 10.1 g/dL 12 - 17.5\n"
            "PLT 460 10^3/uL 150-450\n"
            "F.B.S ۱۰۵ mg/dL ۷۰ - ۹۹\n"
            "HDL Cholesterol 45 mg/dL\n"
            "TSH 0.4 - 4.0\n"
        )
        self.assertEqual([x["value"] for x in values], [7.2, 10.1, 460, 105, 45])
        self.assertEqual([x["status"] for x in analyze(values)],
                         ["normal", "low", "high", "high", "normal"])

    def test_wrong_range_and_unit(self):
        with self.assertRaises(ValueError):
            analyze([{"code": "WBC", "value": 7.2, "low": 11, "high": 4}])
        with self.assertRaises(ValueError):
            analyze([{"code": "GLU", "value": 5, "unit": "mmol/L"}])

    def test_no_result_in_reference_only(self):
        self.assertEqual(extract_candidates("WBC 4 - 11\nHbA1c 5.5\nUnknown 3"), [])

if __name__ == "__main__":
    unittest.main()
