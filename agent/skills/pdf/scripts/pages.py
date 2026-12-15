#!/usr/bin/env python3
"""Assemble, split or rotate pages of plain PDFs without overwriting files."""

import argparse
import re
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.errors import PyPdfError


def select_pages(spec: str, count: int) -> list[int]:
    """Expand a selection in order, preserving duplicates and 1-based numbering."""
    if count < 1:
        raise ValueError("PDF has no pages")
    if spec == "all":
        return list(range(1, count + 1))

    pages = []
    for part in spec.split(","):
        match = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", part.strip())
        if not match:
            raise ValueError(f"invalid selection {spec!r}, expected all or e.g. 3,1-2")
        start = int(match[1])
        end = int(match[2] or match[1])
        if not (1 <= start <= count and 1 <= end <= count):
            raise ValueError(f"selection {part!r} outside pages 1-{count}")
        step = 1 if start <= end else -1
        pages.extend(range(start, end + step, step))
    return pages


def check_input(reader, path):
    if reader.is_encrypted:
        raise ValueError(f"{path} is encrypted")
    if "/AcroForm" in reader.root_object or "/Perms" in reader.root_object:
        raise ValueError(f"{path} may contain forms or signatures")
    for page in reader.pages:
        for annotation in page.annotations or []:
            if annotation.get_object().get("/Subtype") == "/Widget":
                raise ValueError(f"{path} contains a form widget")


def save(writer, output):
    stream = output.open("xb")
    try:
        with stream:
            writer.write(stream)
    except BaseException:
        output.unlink()
        raise


def assemble(args):
    writer = PdfWriter()
    for path, spec in args.sources:
        with PdfReader(path) as reader:
            check_input(reader, path)
            pages = select_pages(spec, len(reader.pages))
            writer.append(reader, pages=[p - 1 for p in pages])
    save(writer, args.output)


def split(args):
    with PdfReader(args.input) as reader:
        check_input(reader, args.input)
        pages = select_pages(args.pages, len(reader.pages))
        args.output.mkdir()
        written = []
        try:
            for index, page in enumerate(pages, 1):
                writer = PdfWriter()
                writer.append(reader, pages=[page - 1])
                path = args.output / f"page-{index:04d}.pdf"
                save(writer, path)
                written.append(path)
        except BaseException:
            for path in written:
                path.unlink()
            args.output.rmdir()
            raise


def rotate(args):
    with PdfReader(args.input) as reader:
        check_input(reader, args.input)
        pages = select_pages(args.pages, len(reader.pages))
        writer = PdfWriter(clone_from=reader)
        for page in set(pages):
            writer.pages[page - 1].rotate(args.degrees)
        save(writer, args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    selection = "1-based pages, e.g. all, 3,1-2 or 5-2"
    merge = commands.add_parser("assemble", help="combine selections in order")
    merge.add_argument("output", type=Path)
    merge.add_argument("--from", dest="sources", action="append", required=True,
                       nargs=2, metavar=("PDF", "PAGES"), help=selection)
    merge.set_defaults(run=assemble)

    separate = commands.add_parser("split", help="one file per page in a new directory")
    separate.set_defaults(run=split)
    turn = commands.add_parser("rotate", help="turn selected pages clockwise once")
    turn.set_defaults(run=rotate)
    for command in (separate, turn):
        command.add_argument("input", type=Path)
        command.add_argument("output", type=Path)
        command.add_argument("--pages", default="all", help=selection)
    turn.add_argument("degrees", type=int, choices=(90, 180, 270))

    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, PyPdfError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
