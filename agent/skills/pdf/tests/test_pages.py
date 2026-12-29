"""Run with python -B tests/test_pages.py."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject
from reportlab.pdfgen.canvas import Canvas

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pages.py"


def document(path, labels):
    canvas = Canvas(str(path))
    for label in labels:
        canvas.drawString(40, 100, label)
        canvas.showPage()
    canvas.save()


def labels(path):
    with PdfReader(path) as reader:
        return [page.extract_text().strip() for page in reader.pages]


class PageCommands(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source.pdf"
        document(self.source, "ABC")

    def cli(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPT, *args], cwd=self.root,
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stderr

    def test_select_reorder_repeat_and_merge(self):
        document(self.root / "other.pdf", "DE")
        self.cli("assemble", "out.pdf", "--from", self.source, "3-1,2",
                 "--from", "other.pdf", "all")
        self.assertEqual(labels(self.root / "out.pdf"), list("CBABDE"))

    def test_split_in_selection_order(self):
        self.cli("split", self.source, "out", "--pages", "3,1")
        files = sorted((self.root / "out").iterdir())
        self.assertEqual([p.name for p in files], ["page-0001.pdf", "page-0002.pdf"])
        self.assertEqual([labels(path) for path in files], [["C"], ["A"]])
        self.cli("split", self.source, "out", expected=2)

    def test_rotate_only_selected_pages_once(self):
        original = self.source.read_bytes()
        self.cli("rotate", self.source, "out.pdf", "90", "--pages", "1-2,2")
        with PdfReader(self.root / "out.pdf") as result:
            self.assertEqual([p.rotation for p in result.pages], [90, 90, 0])
        self.assertEqual(self.source.read_bytes(), original)

    def test_reject_bad_selections_and_existing_output(self):
        for spec in ("0", "1-4", "1,,2"):
            with self.subTest(spec=spec):
                self.cli("split", self.source, "out", "--pages", spec, expected=2)
                self.assertFalse((self.root / "out").exists())
        original = self.source.read_bytes()
        self.cli("assemble", self.source, "--from", self.source, "1", expected=2)
        self.assertEqual(self.source.read_bytes(), original)

    def test_reject_forms_and_signature_permissions_before_writing(self):
        for marker in ("/AcroForm", "/Perms"):
            with self.subTest(marker=marker):
                writer = PdfWriter(clone_from=self.source)
                writer.root_object[NameObject(marker)] = DictionaryObject()
                writer.write(self.root / "special.pdf")
                error = self.cli("assemble", "out.pdf", "--from", self.source, "1",
                                 "--from", "special.pdf", "all", expected=2)
                self.assertIn("forms or signatures", error)
                self.assertFalse((self.root / "out.pdf").exists())


if __name__ == "__main__":
    unittest.main()
