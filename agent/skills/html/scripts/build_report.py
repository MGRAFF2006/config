#!/usr/bin/env python3
"""Bundle an authored HTML fragment with the canonical report theme and font."""

import argparse
import base64
from html import escape
from html.parser import HTMLParser
import mimetypes
from pathlib import Path
import re


KIT = Path(__file__).resolve().parents[1] / "assets/report-kit"


class Fragment(HTMLParser):
    def __init__(self, source: Path):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in {"html", "head", "body", "base"}:
            raise ValueError(f"Expected a body fragment, found <{tag}>.")
        values = dict(attrs)
        if tag in {"script", "iframe", "link"} and (values.get("src") or values.get("href")):
            raise ValueError("External scripts, frames, and stylesheets are not part of an offline report.")
        if tag in {"img", "source"} and "srcset" in values:
            raise ValueError("Use one embedded image rather than srcset.")
        resource_attributes = {
            "image": ("href", "xlink:href"), "use": ("href", "xlink:href"),
            "video": ("src", "poster"), "audio": ("src",), "source": ("src",),
            "track": ("src",), "object": ("data",), "embed": ("src",),
        }
        for attribute in resource_attributes.get(tag, ()):
            value = values.get(attribute)
            if value and not value.startswith(("data:", "#")):
                raise ValueError(f"Embed <{tag}> {attribute} as a data URI or local fragment.")
        raw = self.get_starttag_text()
        if tag == "img" and values.get("src"):
            src = values["src"]
            if not src.startswith("data:"):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", src) or src.startswith("//"):
                    raise ValueError("Download remote images first; reports embed local image files.")
                path = (self.source.parent / src).resolve()
                mime = mimetypes.guess_type(path.name)[0]
                if mime not in {"image/png", "image/jpeg", "image/webp", "image/gif", "image/svg+xml"}:
                    raise ValueError(f"Unsupported image type: {src}")
                data = base64.b64encode(path.read_bytes()).decode("ascii")
                embedded = f"data:{mime};base64,{data}"
                image_attrs = [(name, embedded if name == "src" else value) for name, value in attrs]
                raw = "<img" + "".join(
                    f' {name}="{escape(value, quote=True)}"' if value is not None else f" {name}"
                    for name, value in image_attrs
                ) + ">"
        self.parts.append(raw)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        raise ValueError("Pass an HTML body fragment without a doctype.")


def build(body: Path, title: str, mode: str = "standalone") -> str:
    parser = Fragment(body)
    parser.feed(body.read_text(encoding="utf-8"))
    parser.close()
    font = base64.b64encode((KIT / "InterVariable.woff2").read_bytes()).decode("ascii")
    license_text = (KIT / "Inter-LICENSE.txt").read_text(encoding="utf-8")
    css = (KIT / "report.css").read_text(encoding="utf-8")
    js = (KIT / "report.js").read_text(encoding="utf-8")
    content = "".join(parser.parts)
    if mode == "inline":
        content = f'<div class="rk-visual">{content}</div>'
    return (
        f'<!doctype html>\n<html lang="en" data-rk-mode="{mode}">\n<head>\n'
        '<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n<style>\n/* {license_text.replace('*/', '* /')} */\n"
        '@font-face{font-family:"Report Inter";font-style:normal;font-weight:100 900;'
        f'src:url(data:font/woff2;base64,{font}) format("woff2");font-display:block;}}\n'
        f'{css}\n</style>\n</head>\n<body>\n<main class="rk">\n'
        + content
        + f"\n</main>\n<script>\n{js}\n</script>\n</body>\n</html>\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", type=Path, required=True, help="Trusted authored HTML fragment; local image paths resolve beside it")
    parser.add_argument("--title", required=True, help="Browser-tab title; the body supplies its own visible heading")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", choices=("standalone", "inline"), default="standalone", help="Black standalone document or a black visual on a transparent inline page")
    parser.add_argument("--force", action="store_true", help="Replace an existing output file")
    args = parser.parse_args()
    if args.body.resolve() == args.output.resolve():
        parser.error("The output must differ from the source fragment.")
    try:
        result = build(args.body, args.title, args.mode)
        with args.output.open("w" if args.force else "x", encoding="utf-8") as output:
            output.write(result)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Report build failed: {error}\n")
    print(args.output.resolve())


if __name__ == "__main__":
    main()
