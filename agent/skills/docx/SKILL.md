---
name: docx
description: Create, read, edit or review Word documents (.docx), Word templates (.dotx) and OpenDocument Text (.odt) files, including comments and tracked changes. Skip for wording or proofreading of pasted text alone.
---

# Word documents

Read the [Office workflow](../../workflows/office.md) for tool setup, source
preservation, previews and delivery. The examples below use `python-docx>=1.2`
and `lxml` in a fresh working directory.

## Choose the editor

Use Word to create a document from a .dotx template or to edit the template
itself. Check which of those two outcomes the request calls for. Use Writer
for ODT. Keep the original format unless conversion is requested. For forms,
fields, complex numbering or review history, use an editor that understands
those features and compare a sample save before proceeding.

## Start a document

Follow the existing styles where possible. For a new document set the page
size, use named styles for the heading hierarchy and use real lists. Keep
headings with the next paragraph and repeat header rows on multi-page tables.

```python
from docx import Document
from docx.shared import Mm

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Mm(210), Mm(297)
doc.add_heading("Club meeting", level=0)
heading = doc.add_heading("Agenda", level=1)
heading.paragraph_format.keep_with_next = True
item = doc.add_paragraph("Confirm the ", style="List Number")
item.add_run("July timetable").bold = True
with open("agenda.docx", "xb") as file:
    doc.save(file)
```

## Inspect and edit a copy

Use the paragraph numbers to locate text and inspect the runs before editing.
A run is a span of text with shared formatting. Assigning to `paragraph.text`
replaces its inline structure. Assigning to `run.text` also replaces any
drawings, breaks or fields in that run. Use the latter only for plain text.

```python
from docx import Document

doc = Document("agenda.docx")
for number, paragraph in enumerate(doc.paragraphs, 1):
    print(number, paragraph.style.name, [run.text for run in paragraph.runs])

run = doc.paragraphs[2].runs[1]  # Plain text in the example above
assert run.text == "July timetable"
run.text = "August timetable"
doc.add_comment(run, "Has the coach confirmed this?", author="Reviewer")
with open("annotated.docx", "xb") as file:
    doc.save(file)
check = Document("annotated.docx")
assert check.paragraphs[2].runs[1].bold and len(check.comments) == 1
```

Use the requested reviewer identity. Anchor comments to whole runs that cover
the intended words. For a partial run, select the exact range in the editor.

The loop covers direct body paragraphs. Check tables, headers and footers,
links, text boxes, notes and revisions separately. When reading a reviewed
file, distinguish the original, proposed and accepted text. The paragraph
and run collections omit content inside revision wrappers.

## Record a tracked replacement

For the example above, run this from the working directory with the path to
the [helper](scripts/track-replace.py) adjusted to the skill location.

```bash
"$py" "$HOME/Documents/config/agent/skills/docx/scripts/track-replace.py" \
  agenda.docx review.docx --paragraph 3 --old July --new August --author Reviewer
```

The helper writes a deletion and insertion with the original formatting into
a new .docx. It needs one exact occurrence in plain text with consistent
formatting across the affected runs. Paragraph numbers start at 1 and include headings
and empty body paragraphs. For mixed styles, hyperlinks, comments or
existing revisions in the target, use Track Changes in the editor. Turning
on tracking after a programmatic edit cannot recover the proposed change.

Inspect the reviewer name and range in the review pane. On separate copies,
accept only the new edits and compare with the intended wording, then reject
only those edits and compare with the source. Preserve all earlier revisions
and comments in the deliverable. Check pagination, heading placement, table
breaks, list markers, section numbering and running headers and footers
in the preview. If a bullet appears as a square, check the list font on the
target machine and use a supported marker in the list style.
