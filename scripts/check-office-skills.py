#!/usr/bin/env python3
"""Exercise the three Office skills in disposable files. See agent/workflows/office.md."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET

SCRIPTS = Path(__file__).resolve().parent
SKILLS = SCRIPTS.parent / "agent/skills"


def run(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *args], check=True)


class OfficePreviews(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="Office Prüfung ")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def preview(self, file, *options):
        from PIL import Image
        output = file.with_name(file.name + ".preview")
        before = file.read_bytes()
        run(SCRIPTS / "office-preview.py", file, output, "--images", *options)
        self.assertEqual(file.read_bytes(), before)
        self.assertEqual((output / (file.stem + ".pdf")).read_bytes()[:5], b"%PDF-")
        self.assertEqual(len(list(output.glob("*.png"))), 1)
        with Image.open(output / "page-0001.png") as image:
            self.assertTrue(any(low != high for low, high in image.convert("RGB").getextrema()))
        return output

    def test_document(self):
        from docx import Document
        file = self.directory / "Training am Freitag.docx"
        doc = Document()
        doc.add_heading("Trainingsplan", level=1)
        doc.add_paragraph("Halle 2")
        doc.save(file)
        self.preview(file)

    def test_slide(self):
        from pptx import Presentation
        file = self.directory / "Zeitplan.pptx"
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[0])
        slide.shapes.title.text = "Zwei Gruppen"
        deck.save(file)
        self.preview(file)

    def test_workbook(self):
        from openpyxl import Workbook, load_workbook
        book = Workbook()
        book.active.append(["People", "Fee", "Total"])
        book.active.append([24, 8, "=A2*B2"])
        for people in (24, 28):
            file = self.directory / f"Gebühren {people}.xlsx"
            book.active["A2"] = people
            book.save(file)
            output = self.preview(file, "--recalculate")
            result = output / "recalculated" / file.name
            run(SKILLS / "xlsx/scripts/check-recalculation.py", file, result)
            self.assertEqual(load_workbook(result, data_only=True).active["C2"].value, people * 8)

    def test_stale_cache(self):
        from openpyxl import Workbook, load_workbook
        import pypdfium2 as pdfium
        book = Workbook()
        book.active.append([10, 12.5, "=A1*B1"])
        source = self.directory / "fees.xlsx"
        stale = self.directory / "stale.xlsx"
        book.save(source)
        with ZipFile(source) as src, ZipFile(stale, "w") as out:
            for name in src.namelist():
                data = src.read(name)
                if name == "xl/worksheets/sheet1.xml":
                    sheet = ET.fromstring(data)
                    sheet.find(".//{*}c[@r='C1']/{*}v").text = "555"
                    data = ET.tostring(sheet)
                out.writestr(name, data)
        self.assertEqual(load_workbook(stale, data_only=True).active["C1"].value, 555)
        output = self.preview(stale, "--recalculate")
        result = load_workbook(output / "recalculated" / stale.name, data_only=True)
        self.assertEqual(result.active["C1"].value, 125)
        with pdfium.PdfDocument(output / "stale.pdf") as pdf:
            text = pdf[0].get_textpage().get_text_bounded()
            self.assertIn("125", text)
            self.assertNotIn("555", text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true", help="also check LibreOffice previews and recalculation")
    args = parser.parse_args()
    for name in ("docx", "xlsx", "pptx"):
        subprocess.run([sys.executable, "-B", "-m", "unittest", "discover",
                        "-s", str(SKILLS / name / "tests"), "-v"], check=True)
    if args.render:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
