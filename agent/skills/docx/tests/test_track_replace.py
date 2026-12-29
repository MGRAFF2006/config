import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "track-replace.py"


class TrackReplaceTest(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.source = Path(work.name) / "source.docx"
        self.output = self.source.with_name("review.docx")
        self.doc = Document()
        title = self.doc.add_heading("Launch date", level=1)
        self.doc.add_comment(title.runs, "Still tentative", author="Editor")
        self.body = self.doc.add_paragraph()

    def replace(self, output=None, number=2):
        self.doc.save(self.source)
        original = self.source.read_bytes()
        result = subprocess.run(
            [sys.executable, SCRIPT, self.source, output or self.output, "--paragraph", str(number),
             "--old", "July", "--new", "August", "--author", "Reviewer"],
            capture_output=True, text=True,
        )
        self.assertEqual(self.source.read_bytes(), original)
        return result

    def test_review_both_readings_and_preserve_package(self):
        self.body.add_run("Due in July now.").bold = True
        result = self.replace()
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.source) as before, ZipFile(self.output) as after:
            self.assertEqual(before.namelist(), after.namelist())
            for name in before.namelist():
                if name != "word/document.xml":
                    self.assertEqual(before.read(name), after.read(name), name)

        reviewed = Document(self.output)
        self.assertEqual(len(reviewed.comments), 1)
        paragraph = reviewed.paragraphs[1]._p
        accepted = paragraph.xpath("./w:r/w:t/text() | ./w:ins/w:r/w:t/text()")
        rejected = paragraph.xpath("./w:r/w:t/text() | ./w:del/w:r/w:delText/text()")
        self.assertEqual("".join(accepted), "Due in August now.")
        self.assertEqual("".join(rejected), "Due in July now.")
        self.assertEqual(paragraph.xpath("./*/@w:author"), ["Reviewer", "Reviewer"])
        self.assertEqual(len(set(paragraph.xpath("./*/@w:id"))), 2)
        self.assertEqual(len(paragraph.xpath(".//w:rPr/w:b")), 4)

    def test_split_word_with_consistent_formatting(self):
        for part in ("Due in J", "ul", "y now."):
            self.body.add_run(part).bold = True
        self.body.add_run(" Later").italic = True
        result = self.replace()
        self.assertEqual(result.returncode, 0, result.stderr)
        paragraph = Document(self.output).paragraphs[1]._p
        self.assertEqual(paragraph.xpath("./w:del/w:r/w:delText/text()"), ["July"])
        self.assertEqual(paragraph.xpath("./w:ins/w:r/w:t/text()"), ["August"])
        self.assertEqual(paragraph.xpath("./w:r/w:t/text()"), ["Due in ", " now.", " Later"])
        self.assertEqual(len(paragraph.xpath(".//w:rPr/w:b")), 4)
        self.assertEqual(len(paragraph.xpath("./w:r[last()]/w:rPr/w:i")), 1)

    def test_ambiguous_and_split_text(self):
        self.body.add_run("Ju")
        self.body.add_run("ly").italic = True
        result = self.replace()
        self.assertIn("crosses run boundaries", result.stderr)
        self.assertFalse(self.output.exists())
        self.body.add_run(" or July")
        result = self.replace()
        self.assertIn("exactly one", result.stderr)
        self.assertFalse(self.output.exists())

    def test_keep_existing_revisions_and_refuse_nested_edits(self):
        self.body.add_run("July")
        self.doc.add_paragraph("July")
        first = self.replace()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.doc = Document(self.output)
        self.output.unlink()
        self.assertIn("revisions", self.replace().stderr)
        self.assertFalse(self.output.exists())

        second = self.replace(number=3)
        self.assertEqual(second.returncode, 0, second.stderr)
        reviewed = Document(self.output)
        previous = reviewed.paragraphs[1]._p
        self.assertEqual(previous.xml, self.doc.paragraphs[1]._p.xml)
        ids = reviewed._element.xpath("//w:ins/@w:id | //w:del/@w:id")
        self.assertEqual(len(set(ids)), 4)

    def test_existing_paths_are_untouched(self):
        self.body.add_run("July")
        self.output.write_bytes(b"existing")
        self.assertNotEqual(self.replace().returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"existing")
        self.assertNotEqual(self.replace(self.source).returncode, 0)


if __name__ == "__main__":
    unittest.main()
