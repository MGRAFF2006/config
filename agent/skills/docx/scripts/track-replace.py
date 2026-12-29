"""Record one literal replacement in a plain Word body paragraph."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml import etree

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{" + NS["w"] + "}"
MAIN = "word/document.xml"


def locate(paragraph, old):
    # A field can begin in a different paragraph and own this text as its result.
    fields = paragraph.xpath("preceding::w:fldChar/@w:fldCharType", namespaces=NS)
    if fields.count("begin") != fields.count("end"):
        raise ValueError("paragraph is inside a field")
    if any(child.tag not in (W + "pPr", W + "r") for child in paragraph):
        raise ValueError("paragraph contains links, revisions or other markup")

    if paragraph.xpath(".//@w:id", namespaces=NS):
        raise ValueError("paragraph contains revision or range markers")

    runs = paragraph.findall(W + "r")
    parts = []
    for run in runs:
        tags = [child.tag for child in run]
        if tags not in ([W + "t"], [W + "rPr", W + "t"]):
            raise ValueError("expected plain text runs without formatting revisions")
        parts.append(run.findtext(W + "t"))

    text = "".join(parts)
    start = text.find(old)
    if start < 0 or text.find(old, start + 1) >= 0:
        raise ValueError("expected exactly one occurrence in the selected paragraph")
    # Word can split a single word into several adjacent, equally styled runs.
    end = start + len(old)
    selected = []
    offset = 0
    for run, part in zip(runs, parts):
        if offset < end and offset + len(part) > start:
            if not selected:
                first = offset
            selected.append(run)
            offset_of_end = offset + len(part)
        offset += len(part)
    styles = {etree.tostring(r.find(W + "rPr"), method="c14n")
              if r.find(W + "rPr") is not None else None for r in selected}
    if len(styles) > 1:
        raise ValueError("match crosses run boundaries with different formatting")
    return selected, text[first:start], text[end:offset_of_end]


def revise(xml, number, old, new, author):
    root = etree.fromstring(xml, etree.XMLParser(resolve_entities=False))
    if root.getroottree().docinfo.doctype:
        raise ValueError("unexpected document type declaration")
    paragraphs = root.xpath("w:body/w:p", namespaces=NS)
    if not 1 <= number <= len(paragraphs):
        raise ValueError("select an existing top-level body paragraph, starting at 1")
    paragraph = paragraphs[number - 1]
    selected, before, after = locate(paragraph, old)
    run = selected[0]
    used = root.xpath("//@w:id", namespaces=NS)
    revision_id = max((int(i) for i in used if i.isdecimal()), default=0) + 1
    date = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    for text, action in [(before, None), (old, "del"), (new, "ins"), (after, None)]:
        if not text:
            continue
        fragment = deepcopy(run)
        node = fragment.find(W + "t")
        node.text = text
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if action == "del":
            node.tag = W + "delText"
        if action:
            revision = etree.Element(W + action)
            revision.set(W + "id", str(revision_id))
            revision.set(W + "author", author)
            revision.set(W + "date", date)
            revision_id += 1
            revision.append(fragment)
            fragment = revision
        run.addprevious(fragment)
    for original in selected:
        paragraph.remove(original)
    return etree.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)


def save_copy(source, destination, xml):
    with destination.open("xb") as stream:
        try:
            with ZipFile(stream, "w") as output:
                for item in source.infolist():
                    data = xml if item.filename == MAIN else source.read(item)
                    output.writestr(item, data)
        except BaseException:
            destination.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--paragraph", required=True, type=int, help="1-based body paragraph")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--author", required=True)
    args = parser.parse_args()
    if any(path.suffix.lower() != ".docx" for path in (args.source, args.output)):
        parser.error("both paths must be .docx files")
    if not args.author.strip() or not args.old or not args.new or args.old == args.new:
        parser.error("provide an author and two different nonempty strings")
    if any(c in args.old + args.new for c in "\t\r\n"):
        parser.error("tabs and line breaks require separate Word elements")
    try:
        with ZipFile(args.source) as source:
            names = source.namelist()
            if MAIN not in names or any(name.startswith("_xmlsignatures/") for name in names):
                parser.error("expected an unsigned .docx with word/document.xml")
            if len(names) != len(set(names)):
                parser.error("duplicate ZIP entries")
            xml = revise(source.read(MAIN), args.paragraph, args.old, args.new, args.author)
            save_copy(source, args.output, xml)
    except (OSError, BadZipFile, ValueError, etree.XMLSyntaxError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
