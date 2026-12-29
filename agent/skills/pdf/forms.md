# Filling a PDF form

Use [forms.py](scripts/forms.py) with the interpreter and private temporary
directory from [setup](SKILL.md#local-setup). Work from a copy and fill only
known, requested values. Leave unresolved choices, attestations and signatures
to the appropriate person. Filling a form grants no permission to submit it.

```bash
"$py" "$tools/forms.py" list form.pdf
"$py" "$tools/read.py" form.pdf "$tmp/before" --render --dpi 144
```

Inspect the pages and compare the field names, types and positions with
the labels. An empty inventory alone does not establish that a form is flat.

## Interactive fields

For ordinary text and checkboxes, write a private UTF-8 JSON object keyed by
the exact field names, for example `{"Ort":"Köln","Kopie":true}`. Use JSON
booleans for checkboxes. Omit fields that should stay unchanged.

```bash
"$py" "$tools/forms.py" fill form.pdf "$tmp/values.json" filled.pdf
```

Check the values in a compatible viewer. For choice lists, radio buttons,
calculated fields or complex formatting use an editor that understands the
form. The helper is deliberately limited to simple single-line text and
checkboxes. It declines encrypted, signed and XFA edits.

## Scans and printed lines

On a plain unrotated page, use a text overlay. Measure from the bottom left
of the visible crop box to the left end of the text baseline. At 144 dpi,
divide pixel distances by two for points. If measuring from the top, subtract
the baseline's pixel position from the preview height first. Use a JSON array
of placements with one-based page numbers and point sizes.

```json
[{"page":1,"x":114,"y":590,"size":11,"text":"Köln"}]
```

```bash
"$py" "$tools/forms.py" overlay scan.pdf "$tmp/placements.json" filled.pdf
```

The overlay adds visible text. It creates no interactive fields. For rotated
pages, nonstandard units or characters outside Windows-1252, choose a
compatible editor or a suitable embedded font workflow.

## Check the result

```bash
"$py" "$tools/read.py" filled.pdf "$tmp/after" --render --dpi 144
```

Compare each changed page with its original. Verify the correct line and
checkbox, German characters, legibility, field length and untouched content.
An interactive value can be stored correctly and still be invisible in print.
Correct problems before delivery. Do not flatten a form unless requested.
