---
name: pptx
description: Create, read, edit, convert or review PowerPoint slides, speaker notes and templates (.pptx, .potx), and OpenDocument presentations (.odp). For LaTeX Beamer use scientific-documents.
---

# PowerPoint

Follow the [Office workflow](../../workflows/office.md) for setup, format
choices, previews and delivery. Keep ODP edits in Impress. For a POTX,
create a presentation from the template in PowerPoint or a compatible
editor. When changing the template itself, save a new POTX and test it by
creating slides from it.

## Read the deck

Use `python-pptx` for ordinary PPTX files. Inspect a local copy before
editing. Write the inventory to a private temporary directory.

```sh
tmp=$(mktemp -d)
inspector="$HOME/Documents/config/agent/skills/pptx/scripts/inspect-deck.py"
"$py" "$inspector" draft.pptx --notes > "$tmp/before.json"
```

Omit `--notes` to exclude presenter text. Remove the report after review. It lists
masters and layouts by zero-based index, placeholder IDs, slides in reading
sequence (numbered from 1), shapes, text and table rows. Check chart data,
SmartArt, images and custom notes objects separately in the editor.

The `check` field flags unresolved bounds or top-level rectangles outside
the slide. Coordinates are left, top, width and height in mm before rotation.
Review intentional bleed, groups, text wrapping and overlaps visually.

## Create and edit

Plan one point per slide. Use a title that states it, then show evidence
such as a directly labelled chart with units. Keep detail for the presenter
in notes. Reuse the deck's aspect ratio, master, fonts, margins and layout
placeholders. In a new deck, establish consistent spacing and a clear
contrast between titles, body text and labels.

This example uses the built-in layout. For another deck, choose the
matching `deck.slide_masters[m].slide_layouts[i]` and placeholder IDs
from the inventory.

```python
from pptx import Presentation

deck = Presentation()
slide = deck.slides.add_slide(deck.slide_layouts[1])
slide.shapes.title.text = "Training starts earlier on Friday"
slide.placeholders[1].text = "Warm-up at 17:30 in Hall 2"
slide.notes_slide.notes_text_frame.text = "Remind parents about pickup."
deck.save("draft.pptx")
```

For a local correction, target the identified run. Assigning the whole
shape's text can remove links and formatting. If the phrase spans runs,
inspect the boundaries and preserve each style and link.

```python
from pptx import Presentation

deck = Presentation("draft.pptx")
body = deck.slides[0].placeholders[1].text_frame
run = body.paragraphs[0].runs[0]
if run.text != "Warm-up at 17:30 in Hall 2":
    raise ValueError("Check the slide and text runs before editing")
run.text = "Warm-up at 17:30 in Hall 3"
deck.save("revised.pptx")
```

## Verify

Repeat the inventory on the result with the same options. Compare slide
order, text, layouts and notes. Check links, theme, hidden slides and
embedded media where present. Render affected slides and all slides sharing
a changed master or layout. Inspect alignment, clipping, collisions and
label readability at presentation size. Shorten text or split a crowded
slide before shrinking type. Test transitions, animations and media in the
target presentation app when relevant.
