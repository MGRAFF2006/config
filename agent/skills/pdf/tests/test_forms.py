"""Disposable end-to-end fixtures for scripts/forms.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "forms.py"


class FormTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "form.pdf"
        self.data = self.source.with_suffix(".json")
        self.output = self.source.with_name("filled.pdf")

    def invoke(self, command, data=None, success=True):
        args = [sys.executable, "-B", str(SCRIPT), command, str(self.source)]
        if data is not None:
            self.data.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            args.extend([str(self.data), str(self.output)])
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return result.stdout

    def make_form(self):
        canvas = Canvas(str(self.source), pagesize=(300, 200))
        form = canvas.acroForm
        form.textfield(name="Name", x=10, y=80, maxlen=15)
        form.choice(name="Ort", x=10, y=20, options=["Berlin", "Bonn"], value="Bonn")
        canvas.showPage()
        form.checkbox(name="Consent", x=20, y=50)
        canvas.showPage()
        canvas.save()

    def test_interactive_round_trip(self):
        self.make_form()
        original = self.source.read_bytes()
        fields = {field["name"]: field for field in json.loads(self.invoke("list"))}
        self.assertEqual(fields["Name"]["type"], "text")
        self.assertEqual(fields["Ort"]["options"], ["Berlin", "Bonn"])
        self.assertEqual(fields["Consent"]["pages"], [2])
        self.assertCountEqual(fields["Consent"]["options"], ["/Yes", "/Off"])
        self.invoke("fill", {"Name": "Jörg Weiß", "Consent": True})
        self.assertEqual(self.source.read_bytes(), original)
        result = PdfReader(self.output)
        self.assertEqual(result.get_fields()["Name"]["/V"], "Jörg Weiß")
        self.assertEqual(result.get_fields()["Ort"]["/V"], "Bonn")
        self.assertEqual(result.pages[1]["/Annots"][0].get_object()["/AS"], "/Yes")
        # Check for visible ink inside each widget, excluding its border.
        with pdfium.PdfDocument(self.output) as doc:
            doc.init_forms()
            for number, area in [(0, (16, 90, 120, 115)), (1, (22, 133, 38, 148))]:
                page = doc[number]
                pixels = page.render().to_pil().convert("L").crop(area)
                self.assertLess(pixels.getextrema()[0], 100)
        self.source = self.output
        self.output = self.source.with_name("unchecked.pdf")
        self.invoke("fill", {"Consent": False})
        self.assertEqual(PdfReader(self.output).get_fields()["Consent"]["/V"], "/Off")

    def test_reject_invalid_updates_and_overwrites(self):
        self.make_form()
        for data in ({"Missing": "x"}, {"Consent": "yes"}, {"Ort": "Berlin"}, {"Name": "a" * 16}):
            with self.subTest(data=data):
                self.invoke("fill", data, success=False)
                self.assertFalse(self.output.exists())
        original = self.source.read_bytes()
        self.output = self.source
        self.invoke("fill", {"Name": "X"}, success=False)
        self.assertEqual(self.source.read_bytes(), original)

    def test_unsupported_multiline(self):
        canvas = Canvas(str(self.source))
        canvas.acroForm.textfield(name="Notes", fieldFlags="multiline")
        canvas.showPage()
        canvas.save()
        self.invoke("fill", {"Notes": "Text"}, success=False)
        self.assertFalse(self.output.exists())

    def test_duplicate_field_names(self):
        canvas = Canvas(str(self.source))
        for _ in range(2):
            canvas.acroForm.textfield(name="Name")
            canvas.showPage()
        canvas.save()
        self.invoke("list", success=False)
        self.invoke("fill", {"Name": "X"}, success=False)
        self.assertFalse(self.output.exists())

    def test_cropped_scan_render(self):
        canvas = Canvas(str(self.source), pagesize=(300, 200))
        canvas.showPage()
        canvas.drawInlineImage(Image.new("RGB", (30, 20), "white"), 0, 0, 300, 200)
        canvas.save()
        writer = PdfWriter(clone_from=self.source)
        writer.pages[1].cropbox.lower_left = (60, 30)
        writer.write(self.source)
        entry = {"page": 2, "text": "Jörg Weiß", "x": 40, "y": 50}
        self.invoke("overlay", [dict(entry, x=230)], success=False)
        self.assertFalse(self.output.exists())
        self.invoke("overlay", [entry])
        with pdfium.PdfDocument(self.output) as doc:
            self.assertEqual(doc[0].get_textpage().get_text_bounded(), "")
            page = doc[1]
            self.assertEqual(page.get_textpage().get_text_bounded(), entry["text"])
            ink = ImageOps.invert(page.render().to_pil().convert("L")).getbbox()
            # At 72 dpi the baseline is 170 - 50 = 120 pixels from the top.
            self.assertAlmostEqual(ink[0], 40, delta=2)
            self.assertLess(ink[1], 120)
            self.assertGreater(ink[3], 120)


if __name__ == "__main__":
    unittest.main()
