"""Extract evidence by physical page, keeping OCR separate from embedded text."""

import argparse
from contextlib import ExitStack
import csv
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from pages import select_pages


def render(doc, index, filename, dpi):
    page = doc[index]
    try:
        width, height = page.get_size()
        width_px, height_px = width * dpi / 72, height * dpi / 72
        if width_px * height_px > 40_000_000 or max(width_px, height_px) > 32000:
            raise ValueError(f"Page {index + 1} is too large to render. Lower --dpi.")
        bitmap = page.render(scale=dpi / 72, draw_annots=True)
        try:
            bitmap.to_pil().save(filename)
        finally:
            bitmap.close()
    finally:
        page.close()


def recognize(image, languages):
    try:
        result = subprocess.run(
            ["tesseract", str(image), "stdout", "-l", languages],
            timeout=120, capture_output=True, encoding="utf-8",
        )
    except FileNotFoundError:
        raise ValueError("Install Tesseract and the requested language data for OCR.") from None
    # Tesseract may return success after silently dropping one of several languages.
    if result.returncode or "Failed loading language" in result.stderr:
        raise ValueError(f"OCR failed on {image.name}. {result.stderr.strip()[:400]}")
    return result.stdout.strip()


def extract(args, folder):
    reader = PdfReader(args.source)
    if reader.is_encrypted:
        raise ValueError("Supply an accessible, unencrypted copy.")
    count = len(reader.pages)
    numbers = list(dict.fromkeys(select_pages(args.pages, count)))
    labels = reader.page_labels
    records = []
    with ExitStack() as stack:
        if args.tables:
            import pdfplumber
            tables = stack.enter_context(pdfplumber.open(args.source, pages=numbers))
            table_pages = {page.page_number: page for page in tables.pages}
        renderer = None
        for number in numbers:
            prefix = f"page-{number:04d}"
            page = reader.pages[number - 1]
            record = {"page": number, "label": labels[number - 1]}
            text = (page.extract_text() or "").strip()
            if text:
                record["text"] = prefix + ".txt"
                (folder / record["text"]).write_text(text, encoding="utf-8")
            use_ocr = args.ocr == "all" or (args.ocr == "empty" and not text)
            if args.render or use_ocr:
                if renderer is None:
                    import pypdfium2 as pdfium
                    renderer = stack.enter_context(pdfium.PdfDocument(args.source))
                    renderer.init_forms()
                image = folder / (prefix + ".png")
                render(renderer, number - 1, image, args.dpi or (300 if use_ocr else 120))
                record["preview"] = image.name
                if use_ocr:
                    record["ocr_languages"] = args.lang
                    recognized = recognize(image, args.lang)
                    if recognized:
                        record["ocr"] = prefix + ".ocr.txt"
                        (folder / record["ocr"]).write_text(recognized, encoding="utf-8")
                    else:
                        record["ocr_empty"] = True
            if args.tables:
                record["tables"] = []
                for i, rows in enumerate(table_pages[number].extract_tables(), 1):
                    name = f"{prefix}-table-{i}.csv"
                    with (folder / name).open("w", newline="", encoding="utf-8") as file:
                        csv.writer(file).writerows(rows)
                    record["tables"].append(name)
            if args.images:
                record["images"] = []
                for i, image in enumerate(page.images, 1):
                    name = f"{prefix}-image-{i}{Path(image.name).suffix}"
                    (folder / name).write_bytes(image.data)
                    record["images"].append(name)
            records.append(record)
    manifest = {"page_count": count, "pages": records}
    (folder / "index.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    return len(numbers), count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="new directory for extracted files")
    parser.add_argument("--pages", default="all", help="physical pages, e.g. 1,3-5")
    parser.add_argument("--render", action="store_true", help="save a PNG of each selected page")
    parser.add_argument("--dpi", type=int, help="default 120, or 300 for OCR")
    parser.add_argument("--ocr", choices=("off", "empty", "all"), default="off")
    parser.add_argument("--lang", default="deu+eng", help="Tesseract language codes")
    parser.add_argument("--images", action="store_true", help="extract embedded raster images")
    parser.add_argument("--tables", action="store_true", help="export detected grid tables as CSV")
    args = parser.parse_args()
    if args.dpi is not None and not 36 <= args.dpi <= 600:
        parser.error("--dpi must be between 36 and 600")
    if args.output.exists() or args.output.is_symlink():
        parser.error("Choose a new output directory.")
    try:
        with TemporaryDirectory(dir=args.output.parent) as tmp:
            folder = Path(tmp) / "evidence"
            folder.mkdir(mode=0o700)
            selected, count = extract(args, folder)
            folder.rename(args.output)
    except (OSError, ImportError, ValueError, PyPdfError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
    print(f"Read {selected} of {count} pages. See {args.output / 'index.json'}")


if __name__ == "__main__":
    main()
