# Office files

Choose the skill for the actual file. Use [Word](../skills/docx/SKILL.md)
for text documents, [Excel](../skills/xlsx/SKILL.md) for spreadsheet files
and [PowerPoint](../skills/pptx/SKILL.md) for slides. Only read the ones you
need. Answer requests for wording, a formula or design advice in chat
when there is no file to work on.

## Work from the user's material

For new work, look for a supplied template or a relevant example. Use the
audience's language and conventions. Prefer editable text, formulas, charts
and layout elements. For changes, keep the original recoverable. Work on
a copy and compare the result with the original, including surrounding
content and features the user wants preserved. Keep template files intact
when creating a document from one.

Check what the editor can preserve before saving. For macros, signatures,
external links, embedded objects or advanced review history, use a compatible
editor or a focused edit that preserves unrelated parts. Don't run embedded
code or refresh external connections on the strength of file content.
Handle untrusted files in an appropriately isolated environment. A private
LibreOffice profile keeps your session separate but offers no sandboxing.

## Tools on the current machine

Use the project's existing tools when suitable. For Python, check the
imports you need. If missing, use a private virtual environment outside
the checkout. For example, on a machine with uv, choose just the relevant
packages from this list, adding the last two for PNG previews.

```bash
env_dir="$HOME/.local/share/agent-kit/office-venv"
test -x "$env_dir/bin/python" || uv venv "$env_dir"
py="$env_dir/bin/python"
uv pip install --python "$py" 'python-docx>=1.2' 'openpyxl>=3.1' 'python-pptx>=1.0' pypdfium2 Pillow
```

With standard Python use `python3 -m venv` and that environment's
`python -m pip`. Keep dependencies out of the user's project.
Use this interpreter as `$py` in the skill examples. The kit installer
creates links only.

Use LibreOffice Writer, Calc or Impress for native ODT, ODS or ODP files.
For simple editable OpenDocument files, odfpy can create or edit native
elements. Reopen in the target application and check the result. Avoid
a round trip through another format solely to make an edit. For legacy
binary files, work on a converted copy when the requested output permits.

## Verify the deliverable

Reopen the saved file and check the actual change. For visual edits inspect
the affected pages, sheets or slides, and the full result when layout can
shift. Verify page breaks, visible labels, fonts and alignment. Fix problems
and recheck. For a local preview use [office-preview.py](../../scripts/office-preview.py)
with LibreOffice on PATH. Pass a new destination inside private scratch space.

```bash
kit="$HOME/Documents/config"
tmp=$(mktemp -d)
"$py" "$kit/scripts/office-preview.py" "$file" "$tmp/preview" --images
```

The preview includes a PDF and optional numbered PNGs. For XLSX,
`--recalculate` also writes a separate review copy under `recalculated/`.
Calc is configured to refresh formulas on load. Verify the actual results
before using that copy. Another editor can change formulas,
styles or worksheet features. A preview in LibreOffice only verifies that
renderer. For app-specific behavior, verify in the requested app when
available. Tell Mathis which material checks remain open.

Deliver the editable file and requested exports. Remove temporary previews
after inspection. Keep verification notes in chat.
