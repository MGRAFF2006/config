import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pptx import Presentation
from pptx.util import Mm


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inspect-deck.py"


class TestInventory(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "Übung 1.pptx"
        self.deck = Presentation()

    def inspect(self, *args):
        return json.loads(subprocess.check_output([sys.executable, SCRIPT, self.path, *args]))

    def test_find_template_placeholders_and_review_notes_on_request(self):
        slide = self.deck.slides.add_slide(self.deck.slide_layouts[1])
        slide.shapes.title.text = "Größe"
        slide.notes_slide.notes_text_frame.text = "Ask for an estimate."
        self.deck.slides.add_slide(self.deck.slide_layouts[6])
        self.deck.save(self.path)
        before = self.path.read_bytes()

        report = self.inspect()
        first, second = report["slides"]
        layout = report["layouts"][1]
        self.assertEqual(layout["name"], first["layout_name"])
        self.assertEqual((first["master"], first["layout"]), (0, 1))
        title = first["shapes"][0]
        self.assertEqual(title["text"], "Größe")
        self.assertIn({"idx": title["placeholder"], "type": "TITLE"}, layout["placeholders"])
        self.assertNotIn("Ask for an estimate.", json.dumps(report))
        self.assertFalse(second["has_notes_slide"])
        self.assertEqual(self.inspect("--notes")["slides"][0]["notes"], "Ask for an estimate.")
        self.assertEqual(self.path.read_bytes(), before)

    def test_exact_edge_group_and_overhanging_table(self):
        slide = self.deck.slides.add_slide(self.deck.slide_layouts[6])
        edge = self.deck.slide_width - Mm(20)
        group = slide.shapes.add_group_shape()
        group.shapes.add_textbox(edge, 0, Mm(20), Mm(10)).text = "Label"
        table = slide.shapes.add_table(1, 1, edge, Mm(15), Mm(21), Mm(10)).table
        table.cell(0, 0).text = "42 kg"
        self.deck.save(self.path)

        group, table = self.inspect()["slides"][0]["shapes"]
        self.assertNotIn("check", group)
        self.assertEqual(group["children"][0]["text"], "Label")
        self.assertEqual(table["check"], "extends beyond slide")
        self.assertEqual(table["rows"], [["42 kg"]])
