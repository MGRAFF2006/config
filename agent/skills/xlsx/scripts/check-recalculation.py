#!/usr/bin/env python3
"""Compare a prepared workbook with its recalculated copy, without saving either."""

import argparse
from contextlib import closing
from pathlib import Path

from openpyxl import load_workbook


def cells(book):
    for sheet in book.worksheets:
        # Some writers understate the used range in the worksheet header.
        sheet.reset_dimensions()
        for row in sheet:
            for cell in row:
                if cell.value is not None:
                    yield (sheet.title, cell.coordinate), cell


def formulas(path):
    with closing(load_workbook(path, read_only=True)) as book:
        return {key: cell.value for key, cell in cells(book) if cell.data_type == "f"}


def check(source, result):
    expected = formulas(source)
    actual = formulas(result)
    issues = 0

    def report(key, message):
        nonlocal issues
        issues += 1
        sheet, address = key
        print(f"{sheet!r}!{address}: {message}")

    for key, formula in expected.items():
        if key not in actual:
            report(key, "formula lost")
        elif not isinstance(formula, str):
            report(key, "review array or data table formula manually")
        elif actual[key] != formula:
            report(key, "formula text changed")

    for key in sorted(actual.keys() - expected.keys()):
        report(key, "unexpected formula")

    missing = set(actual)
    with closing(load_workbook(result, read_only=True, data_only=True)) as book:
        for key, cell in cells(book):
            missing.discard(key)
            if cell.data_type == "e":
                report(key, f"spreadsheet error {cell.value}")

    for key in sorted(missing):
        report(key, "missing or blank cached result")

    print(f"{len(expected)} source formulas, {len(actual)} result formulas, {issues} issues")
    return int(issues > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="edited .xlsx before recalculation")
    parser.add_argument("result", type=Path, help="recalculated .xlsx")
    args = parser.parse_args()
    raise SystemExit(check(args.source, args.result))
