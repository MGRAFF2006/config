import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from pypdf.constants import PageLabelStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader


READ = Path(__file__).resolve().parents[1] / "scripts/read.py"


class ReadTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "Übung.pdf"
        self.output = self.root / "analysis"
        raw = self.root / "input.pdf"
        pdf = Canvas(str(raw), pagesize=(400, 300))
        pdf.drawString(40, 260, "Messung")
        for x in (40, 140, 240):
            pdf.line(x, 100, x, 180)
        for y in (100, 140, 180):
            pdf.line(40, y, 240, y)
        for x, y, value in [(46, 155, "Ort"), (145, 155, "Wert"),
                            (46, 115, "Köln"), (145, 115, "12,5")]:
            pdf.drawString(x, y, value)
        pdf.showPage()
        image = Image.new("RGB", (1100, 360), "white")
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=66)
        draw.text((40, 50), "Training am Freitag", fill="black", font=font)
        draw.text((40, 165), "Gruppe 42", fill="black", font=font)
        for footer in (False, True):
            pdf.drawImage(ImageReader(image), 30, 120, width=330, height=108)
            if footer:
                pdf.drawString(180, 20, "Seite 3")
            pdf.showPage()
        pdf.save()
        writer = PdfWriter(clone_from=PdfReader(raw))
        writer.set_page_label(0, 2, PageLabelStyle.DECIMAL, prefix="A-")
        writer.write(self.source)

    def read(self, *args):
        return subprocess.run([sys.executable, "-B", READ, self.source, self.output, *args],
                              capture_output=True, text=True)

    def test_selected_pages_and_files(self):
        before = self.source.read_bytes()
        run = self.read("--pages", "3,1", "--tables", "--images", "--render")
        self.assertEqual(run.returncode, 0, run.stderr)
        index = json.loads((self.output / "index.json").read_text())
        self.assertEqual(index["page_count"], 3)
        third, first = index["pages"]
        self.assertEqual((third["page"], third["label"]), (3, "A-3"))
        self.assertEqual((self.output / third["text"]).read_text(), "Seite 3")
        with Image.open(self.output / third["images"][0]) as extracted:
            self.assertEqual(extracted.size, (1100, 360))
        with Image.open(self.output / first["preview"]) as preview:
            self.assertGreater(preview.width, 400)
        with (self.output / first["tables"][0]).open(newline="", encoding="utf-8") as file:
            self.assertEqual(list(csv.reader(file)), [["Ort", "Wert"], ["Köln", "12,5"]])
        self.assertFalse(any(self.output.glob("page-0002*")))
        self.assertEqual(self.source.read_bytes(), before)

    def test_bad_page_or_existing_folder(self):
        self.assertNotEqual(self.read("--pages", "4").returncode, 0)
        self.assertFalse(self.output.exists())
        self.output.mkdir()
        self.assertNotEqual(self.read().returncode, 0)
        self.assertEqual(list(self.output.iterdir()), [])

    @unittest.skipUnless(shutil.which("tesseract"), "install Tesseract for OCR tests")
    def test_partial_language_fallback(self):
        run = self.read("--pages", "2", "--ocr", "all", "--lang", "nonexistent+eng")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("nonexistent", run.stderr)
        self.assertFalse(self.output.exists())

    @unittest.skipUnless(shutil.which("tesseract"), "install Tesseract and English for OCR test")
    def test_mixed_scan_and_footer(self):
        for mode, folder in (("empty", "automatic"), ("all", "forced")):
            self.output = self.root / folder
            run = self.read("--pages", "2-3", "--ocr", mode, "--lang", "eng")
            self.assertEqual(run.returncode, 0, run.stderr)
            scan, footer = json.loads((self.output / "index.json").read_text())["pages"]
            self.assertNotIn("text", scan)
            self.assertIn("Freitag", (self.output / scan["ocr"]).read_text())
            self.assertEqual((self.output / footer["text"]).read_text(), "Seite 3")
            if mode == "empty":
                self.assertNotIn("ocr", footer)
            else:
                self.assertIn("Freitag", (self.output / footer["ocr"]).read_text())


if __name__ == "__main__":
    unittest.main()
