---
name: xlsx
description: Use when reading, creating, editing, analysing or converting Excel workbooks and templates (.xlsx, .xlsm, .xltx, .xltm), OpenDocument spreadsheets (.ods) or delimited files (.csv, .tsv). Skip incidental tables in other deliverables and standalone formula advice.
---

# Spreadsheets

Follow the [Office workflow](../../workflows/office.md) for setup, preserving
the original, preview and delivery. Identify the source of each input, the unit
of each measure and which results should update when an input changes.

## Choose a format and inspect the file

- For ordinary Excel files use `openpyxl`. Inspect all relevant sheets, including
  hidden ones, tables, names, formulas, external links and charts. Load with
  `rich_text=True` to preserve mixed formatting inside cells. Trace totals
  back to their inputs before changing ranges. Inserting a row can leave formulas,
  validation, chart series and print areas pointing at the old cells.
- For macros, pivots, slicers, signatures or complex drawings, check what the
  editor preserves. Prefer the native app if a save drops features. For
  macro-enabled Excel files keep the extension and use `keep_vba=True` with
  openpyxl. This preserves VBA parts without testing the macros. Preserve
  template status for a template. Set `book.template = False` when creating a
  workbook from one.
- Use Calc for ODS. Keep CSV/TSV flat. Read and write with Python's `csv`
  module, `newline=""`, and the source encoding, delimiter and quoting rules.
  Check headers, field counts, row counts, leading zeros and local date and
  decimal conventions. Keep untrusted text literal when importing into Excel.

## Build and edit

Match existing styles. Distinguish inputs from formulas, keep identifiers as
text and store dates, amounts and percentages as typed values with number
formats. Use formulas for dependent results. In openpyxl write English function
names and comma separators. Anchor fixed inputs with absolute references.

Run this example in a fresh directory with openpyxl installed.

```python
from openpyxl import Workbook, load_workbook

book = Workbook()
sheet = book.active
sheet.title = "Fees"
sheet.append(["Members", "Fee (EUR)", "Total (EUR)"])
sheet.append([8, 12.50, "=A2*B2"])
for column in "ABC":
    sheet.column_dimensions[column].width = 16
for cell in ("B2", "C2"):
    sheet[cell].number_format = "#,##0.00"
book.save("fees.xlsx")

book = load_workbook("fees.xlsx", rich_text=True)
sheet = book["Fees"]
print(book.sheetnames, sheet["C2"].value)
sheet["A2"] = 10
book.save("edited.xlsx")
```

## Verify formulas and saved results

Openpyxl does not calculate formulas. A save can clear cached results.
Recalculate the edited file with a compatible engine after the last edit.
For a simple XLSX, use the shared LibreOffice preview and compare its output
with the file immediately before recalculation.

```sh
config="$HOME/Documents/config"
"$py" "$config/scripts/office-preview.py" edited.xlsx preview --recalculate
"$py" "$config/agent/skills/xlsx/scripts/check-recalculation.py" edited.xlsx preview/recalculated/edited.xlsx
```

The read-only checker exits nonzero for lost, added or changed formulas,
blank or missing caches, spreadsheet errors and formulas needing manual
inspection. Review legitimate empty strings, array formulas and engine
rewrites individually. A present cache can be stale. Independently check key
results in the actual deliverable. Use `data_only=True` only for reading.

```python
from openpyxl import load_workbook

result = load_workbook("preview/recalculated/edited.xlsx", data_only=True)
assert result["Fees"]["C2"].value == 125
```

Change an input on a disposable copy and recalculate again. Here, 12 members
should give EUR 150. Confirm the original formulas remain editable and the
chosen output retained other workbook features. For printed sheets inspect
page breaks, repeated headers, totals, column widths and readable scaling.
