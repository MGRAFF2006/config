#!/usr/bin/env python3
"""Read a PPTX into JSON for content review and before/after comparisons."""

import argparse
import json

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def describe_shape(shape, page):
    item = {
        "id": shape.shape_id,
        "name": shape.name,
        "type": getattr(shape.shape_type, "name", "UNKNOWN"),
    }
    if shape.is_placeholder:
        item["placeholder"] = shape.placeholder_format.idx
    if shape.has_text_frame:
        item["text"] = shape.text
    if shape.has_table:
        item["rows"] = [[cell.text for cell in row.cells] for row in shape.table.rows]
    if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
        # Child coordinates are local to the group, possibly scaled or rotated.
        item["children"] = [describe_shape(child, None) for child in shape.shapes]

    if page:
        box = shape.left, shape.top, shape.width, shape.height
        if None in box:
            item["check"] = "unknown bounds"
        else:
            item["xywh_mm"] = [round(x.mm, 2) for x in box]
            x, y, w, h = box
            if x < 0 or y < 0 or x + w > page[0] or y + h > page[1]:
                item["check"] = "extends beyond slide"
    return item


def inventory(deck, include_notes):
    page = deck.slide_width, deck.slide_height
    result = {"size_mm": [round(x.mm, 2) for x in page], "layouts": [], "slides": []}
    layout_indices = {}
    for m, master in enumerate(deck.slide_masters):
        for i, layout in enumerate(master.slide_layouts):
            layout_indices[layout.part.partname] = (m, i)
            result["layouts"].append({
                "master": m,
                "layout": i,
                "name": layout.name,
                "placeholders": [
                    {"idx": p.placeholder_format.idx, "type": p.placeholder_format.type.name}
                    for p in layout.placeholders
                ],
            })
    for number, slide in enumerate(deck.slides, 1):
        m, i = layout_indices[slide.slide_layout.part.partname]
        item = {
            "slide": number,
            "id": slide.slide_id,
            "master": m,
            "layout": i,
            "layout_name": slide.slide_layout.name,
            "shapes": [describe_shape(shape, page) for shape in slide.shapes],
            "has_notes_slide": slide.has_notes_slide,
        }
        if include_notes and slide.has_notes_slide:
            frame = slide.notes_slide.notes_text_frame
            item["notes"] = frame.text if frame else None
        result["slides"].append(item)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", help="path to a .pptx file")
    parser.add_argument("--notes", action="store_true", help="include speaker note text")
    args = parser.parse_args()
    print(json.dumps(inventory(Presentation(args.deck), args.notes), ensure_ascii=False, indent=2))
