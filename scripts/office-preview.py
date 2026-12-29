#!/usr/bin/env python3
"""Render an Office file to a fresh directory without modifying the source."""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


def convert(binary, source, directory, extension, profile):
    result = subprocess.run(
        [binary, "-env:UserInstallation=" + profile.as_uri(), "--headless",
         "--norestore", "--convert-to", extension, "--outdir", str(directory), str(source)],
        capture_output=True, text=True, errors="replace", timeout=180,
    )
    target = directory / (source.stem + "." + extension)
    # LibreOffice sometimes exits successfully without producing a file.
    if result.returncode or not target.is_file() or not target.stat().st_size:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"No usable {extension} output from LibreOffice. {detail[:500]}")
    return target


def pictures(pdf, output):
    import pypdfium2 as pdfium

    with pdfium.PdfDocument(pdf) as document:
        if not len(document):
            raise ValueError("The PDF has no pages.")
        for number in range(len(document)):
            page = document[number]
            bitmap = page.render(scale=1.5)
            try:
                bitmap.to_pil().save(output / f"page-{number + 1:04d}.png")
            finally:
                bitmap.close()
                page.close()
        print(f"Rendered {len(document)} page(s)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path, help="new directory for previews")
    parser.add_argument("--images", action="store_true", help="also save numbered PNGs")
    parser.add_argument("--recalculate", action="store_true",
                        help="also save a recalculated review copy of an .xlsx workbook")
    args = parser.parse_args()
    source = args.input.absolute()
    if not source.is_file():
        parser.error("Choose an existing document.")
    extension = source.suffix.lower()
    if extension not in {".docx", ".dotx", ".xlsx", ".xltx", ".pptx", ".potx",
                         ".odt", ".ods", ".odp", ".doc", ".xls", ".ppt"}:
        parser.error("Use a supported Office document or a macro-free review copy.")
    if args.recalculate and extension != ".xlsx":
        parser.error("--recalculate requires an .xlsx workbook.")
    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        parser.error("LibreOffice is missing. Use an equipped host or the native editor.")
    out = args.output.absolute()
    if out.exists() or out.is_symlink():
        parser.error("Choose a new output directory.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root = Path(tmp).resolve()
        staging = root / "preview"
        staging.mkdir(mode=0o700)
        profile = root / "profile"
        if extension in {".xlsx", ".xltx", ".ods"}:
            # Calc can otherwise trust stale formula caches, even during PDF export.
            user = profile / "user"
            user.mkdir(parents=True)
            (user / "registrymodifications.xcu").write_text(
                '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
                '<item oor:path="/org.openoffice.Office.Calc/Formula/Load">'
                '<prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop>'
                '<prop oor:name="ODFRecalcMode" oor:op="fuse"><value>0</value></prop>'
                '</item></oor:items>', encoding="utf-8",
            )
        pdf = convert(binary, source, staging, "pdf", profile)
        if args.images:
            pictures(pdf, staging)
        if args.recalculate:
            target = staging / "recalculated"
            target.mkdir()
            convert(binary, source, target, "xlsx", profile)
        staging.rename(out)
    print(out / pdf.name)
    if args.recalculate:
        print(out / "recalculated" / (source.stem + ".xlsx"))


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        raise SystemExit(f"Missing {exc.name}. For --images install pypdfium2 and Pillow.") from None
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(str(exc)) from None
