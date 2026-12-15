import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from openpyxl import Workbook

CHECK = Path(__file__).resolve().parents[1] / "scripts" / "check-recalculation.py"


class RecalculationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "prepared.xlsx"
        self.result = Path(directory.name) / "result.xlsx"
        self.book = Workbook()
        self.sheet = self.book.create_sheet("Totals")
        self.sheet.append(["=3-3", "=1=0"])
        self.book.save(self.source)

    def check(self):
        return subprocess.run(
            [sys.executable, CHECK, self.source, self.result],
            capture_output=True, text=True,
        )

    def save_with_caches(self, caches):
        # openpyxl writes no calculated values. Supply the two OOXML caches.
        with ZipFile(self.source) as source, ZipFile(self.result, "w") as result:
            for name in source.namelist():
                data = source.read(name)
                if name == "xl/worksheets/sheet2.xml":
                    sheet = ET.fromstring(data)
                    for cell in sheet.iterfind(".//{*}c"):
                        kind, value = caches[cell.get("r")]
                        cell.set("t", kind)
                        cell.find("{*}v").text = value
                    data = ET.tostring(sheet)
                result.writestr(name, data)

    def test_cached_error_on_retained_formula(self):
        self.sheet["A1"] = "=3/0"
        self.book.save(self.source)
        self.save_with_caches({"A1": ("e", "#DIV/0!"), "B1": ("b", "0")})
        run = self.check()
        self.assertEqual(run.returncode, 1)
        self.assertIn("'Totals'!A1: spreadsheet error #DIV/0!", run.stdout)

    def test_zero_and_false_are_valid_cached_results(self):
        self.save_with_caches({"A1": ("n", "0"), "B1": ("b", "0")})
        before = self.source.read_bytes(), self.result.read_bytes()
        run = self.check()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(before, (self.source.read_bytes(), self.result.read_bytes()))

    def test_saved_copy_with_no_caches(self):
        self.book.save(self.result)
        run = self.check()
        self.assertEqual(run.returncode, 1)
        self.assertIn("'Totals'!A1: missing or blank cached result", run.stdout)

    def test_same_formula_count_can_hide_a_lost_formula(self):
        self.sheet["A1"] = 0
        self.sheet["B1"] = "=1=1"
        self.sheet["C1"] = "=1+2"
        self.book.active["A1"] = "#REF!"
        self.book.save(self.result)
        run = self.check()
        self.assertEqual(run.returncode, 1)
        self.assertIn("'Totals'!A1: formula lost", run.stdout)
        self.assertIn("'Totals'!B1: formula text changed", run.stdout)
        self.assertIn("'Totals'!C1: unexpected formula", run.stdout)
        self.assertIn("'Sheet'!A1: spreadsheet error #REF!", run.stdout)


if __name__ == "__main__":
    unittest.main()
