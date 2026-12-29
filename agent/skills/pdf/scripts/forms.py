"""Inspect AcroForms, fill simple fields or add text to a non-interactive PDF."""

import argparse
import json
import math
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.constants import FieldDictionaryAttributes
from pypdf.errors import PyPdfError
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

Flags = FieldDictionaryAttributes.FfBits


def kind(field):
    flags = field.get("/Ff", 0)
    if field.get("/FT") == "/Btn":
        if flags & Flags.Pushbutton:
            return "button"
        return "radio" if flags & Flags.Radio else "checkbox"
    return {"/Tx": "text", "/Ch": "choice", "/Sig": "signature"}.get(field.get("/FT"), "unknown")


def describe(reader, fields):
    for name, field in fields.items():
        pages = reader.get_pages_showing_field(field)
        yield {
            "name": name,
            "type": kind(field),
            "pages": sorted({page.page_number + 1 for page in pages}),
            "options": field.get("/Opt", field.get("/_States_", [])),
            "read_only": bool(field.get("/Ff", 0) & Flags.ReadOnly),
        }


def single_line(value):
    if not isinstance(value, str) or not value.isprintable():
        raise ValueError("expected single-line printable text")
    value.encode("cp1252")
    return value


def check_widgets(reader, fields):
    # get_fields() can collapse unrelated widgets with duplicate names.
    known = {field.indirect_reference for field in fields.values()}
    for page in reader.pages:
        for ref in page.get("/Annots", []):
            widget = ref.get_object()
            if widget.get("/Subtype") != "/Widget":
                continue
            if ref not in known and widget.get("/Parent") not in known:
                raise ValueError("unmapped widget or duplicate field name")


def fill(reader, writer, fields, data):
    if not isinstance(data, dict) or not data:
        raise ValueError("supply a nonempty JSON object of field names and values")

    updates = {}
    for name, value in data.items():
        if name not in fields:
            raise ValueError(f"unknown field {name!r}")
        field = fields[name]
        flags = field.get("/Ff", 0)
        if flags & Flags.ReadOnly or not reader.get_pages_showing_field(field):
            raise ValueError(f"read-only or missing widget for {name!r}")
        if kind(field) == "text":
            if flags & (Flags.Multiline | Flags.Password | Flags.FileSelect | Flags.RichText | Flags.Comb):
                raise ValueError(f"unsupported text field {name!r}")
            updates[name] = single_line(value)
            limit = field.indirect_reference.get_object().get("/MaxLen")
            if limit is not None and len(value) > limit:
                raise ValueError(f"{name!r} exceeds its {limit} character limit")
        elif kind(field) == "checkbox":
            options = set(field.get("/_States_", [])) - {"/Off"}
            if not isinstance(value, bool) or len(options) != 1:
                raise ValueError(f"{name!r} needs a boolean and one unambiguous on-state")
            updates[name] = options.pop() if value else "/Off"
        else:
            raise ValueError(f"unsupported field {name!r} ({kind(field)})")

    writer.update_page_form_field_values(None, updates, auto_regenerate=False)
    return updates


def overlay(writer, data):
    if not isinstance(data, list) or not data:
        raise ValueError("supply a nonempty JSON array of placements")
    grouped = defaultdict(list)
    for item in data:
        required = {"page", "x", "y", "text"}
        if not isinstance(item, dict) or not required <= item.keys() <= required | {"size"}:
            raise ValueError("each placement needs page, x, y, text and optional size")
        number = item["page"]
        if type(number) is not int or not 1 <= number <= len(writer.pages):
            raise ValueError("page must be a valid one-based page number")
        grouped[number].append(item)

    for number, items in grouped.items():
        page = writer.pages[number - 1]
        if page.rotation or page.user_unit != 1:
            raise ValueError(f"page {number} is rotated or uses nonstandard units")
        box = page.cropbox
        width, height = float(box.width), float(box.height)
        stream = BytesIO()
        layer = Canvas(stream, pagesize=(width, height))
        for item in items:
            text = single_line(item["text"])
            x, y, size = item["x"], item["y"], item.get("size", 11)
            if not text.strip() or not all(type(v) in (int, float) and math.isfinite(v) for v in (x, y, size)):
                raise ValueError("supply visible text and finite numeric coordinates and size")
            if (size <= 0 or x < 0 or x + stringWidth(text, "Helvetica", size) > width
                    or y < 0.25 * size or y + size > height):
                raise ValueError(f"invalid size or text outside page {number}")
            layer.setFont("Helvetica", size)
            layer.drawString(x, y, text)
        layer.save()
        layer_page = PdfReader(stream).pages[0]
        page.merge_translated_page(layer_page, float(box.left), float(box.bottom))
    return grouped


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def run(args):
    reader = PdfReader(args.input)
    if reader.is_encrypted:
        raise ValueError("encrypted PDFs are unsupported")
    fields = reader.get_fields() or {}
    check_widgets(reader, fields)
    if args.command == "list":
        print(json.dumps(list(describe(reader, fields)), ensure_ascii=False, indent=2))
        return

    form = reader.root_object.get("/AcroForm", {})
    if "/XFA" in form or "/Perms" in reader.root_object or any(kind(f) == "signature" for f in fields.values()):
        raise ValueError("cannot edit XFA, certified or signature forms")
    data = json.loads(args.data.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    writer = PdfWriter(clone_from=reader)
    if args.command == "fill":
        updates = fill(reader, writer, fields, data)
    else:
        if fields or form.get("/Fields"):
            raise ValueError("use overlay only on non-interactive PDFs")
        placements = overlay(writer, data)

    result = BytesIO()
    writer.write(result)
    check = PdfReader(result, strict=True)
    if len(check.pages) != len(reader.pages):
        raise ValueError("page count changed")
    if args.command == "fill":
        saved = check.get_fields() or {}
        if list(describe(check, saved)) != list(describe(reader, fields)):
            raise ValueError("form structure changed")
        for name, field in fields.items():
            if saved[name].get("/V") != updates.get(name, field.get("/V")):
                raise ValueError(f"unexpected value after saving {name!r}")
            if name in updates and kind(field) == "checkbox":
                obj = saved[name].indirect_reference.get_object()
                for ref in obj.get("/Kids", [obj]):
                    if ref.get_object().get("/AS") != updates[name]:
                        raise ValueError(f"checkbox appearance mismatch for {name!r}")
    else:
        for number, items in placements.items():
            extracted = check.pages[number - 1].extract_text()
            if any(item["text"] not in extracted for item in items):
                raise ValueError(f"could not verify overlay on page {number}")

    with args.output.open("xb") as target:
        target.write(result.getbuffer())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (
        ("list", "print names, types, one-based pages and options as JSON"),
        ("fill", "map text fields to strings and checkboxes to booleans"),
        ("overlay", "place text at x, y baseline points from the crop box's bottom left"),
    ):
        sub = commands.add_parser(command, help=help_text, description=help_text)
        sub.add_argument("input", type=Path)
        if command != "list":
            sub.add_argument("data", type=Path, help="UTF-8 JSON")
            sub.add_argument("output", type=Path, help="new PDF path")
    try:
        run(parser.parse_args())
    except (OSError, ValueError, PyPdfError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
