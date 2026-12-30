#!/usr/bin/env python3
"""Build the component specimen, templates, and list of linked references."""

from html import escape
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "agent/skills/html"
spec = importlib.util.spec_from_file_location("report_builder", SKILL / "scripts/build_report.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def main():
    output = HERE / "generated"
    output.mkdir(exist_ok=True)
    sources = list((SKILL / "assets/report-kit").glob("*.body.html"))
    manifest = json.loads((HERE / "references/manifest.json").read_text())
    items = []
    for asset in manifest["assets"]:
        source = asset.get("timestamped_video_url", asset["source_page"])
        label = asset["description"]
        note = "Original post" if asset["kind"] == "primary_post_image" else f'Video, {escape(asset["mirror_reported_timestamp"])}'
        items.append(
            f'<li><a href="{escape(source, quote=True)}">{escape(label)}</a>. {note}. '
            f'<a href="{escape(asset["source_url"], quote=True)}">Image</a></li>'
        )
    gallery = output / "references.body.html"
    gallery.write_text(
        '<header class="rk-header"><h1>Theo’s own report examples</h1>'
        '<p>18 inspected images from six videos and two original posts, linked at their sources. '
        'The light engineering plan informs structure; it does not change the black theme.</p></header>'
        '<section class="rk-section"><ul>' + "\n".join(items) + '</ul></section>'
        '<dl class="rk-evidence"><dt>Limits</dt><dd>Representative research, not an exhaustive video audit. '
        'No original report HTML was obtained. Mirrored video positions were not checked against playable YouTube video.</dd></dl>',
        encoding="utf-8",
    )
    sources.append(gallery)
    for source in sources:
        name = source.name.removesuffix(".body.html")
        for mode in ("standalone", "inline"):
            target = output / f'{name}{".inline" if mode == "inline" else ""}.html'
            target.write_text(builder.build(source, f"Agent report kit — {name}", mode), encoding="utf-8")
            print(target)


if __name__ == "__main__":
    main()
