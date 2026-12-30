# Agent report kit

Mathis requested reusable building blocks based on Theo's own clear, black,
purposefully colored reports. This kit keeps one visual language across plans,
results, comparisons, and explanations. Its implementation is local; it does
not reproduce a private Theo stylesheet or claim to use his original HTML.

Agents enter through the existing [HTML skill](../../agent/skills/html/SKILL.md).
The [component guide](../../agent/skills/html/references/report-kit.md) documents
the templates, classes, chart contracts, and build command. Canonical assets
live in [the report-kit directory](../../agent/skills/html/assets/report-kit/).

## Use it

1. Copy a component for inline use or a full template for a requested document.
2. Replace its content and select the needed components.
3. Bundle it into one offline file:

```bash
python3 agent/skills/html/scripts/build_report.py \
  --body /path/to/task/report.body.html \
  --title "Concrete report title" \
  --output /path/to/task/report.html
```

Use `--mode inline` for a black visual with transparent outer spacing in T3.
Show new visualizations in context and wait for Mathis to approve reuse
before [adding to the kit](../../agent/skills/html/references/report-kit.md#add-an-approved-visualization).
Use `--force` only when
intentionally replacing an existing output. The font, CSS, JavaScript, and
local images are embedded. No package install, network, or server is required
to open the output.

## Inspect examples

```bash
python3 docs/agent-report-kit/build_examples.py
```

Open `generated/blocks.html` for the interactive component specimen. The
`plan`, `report`, `explainer`, and `comparison` files show different document
structures using the same theme. Each also has an `.inline.html` variant.
`generated/references.html` lists the references with links to their sources.

These are complete examples with attributed reference data or content about
this kit. They are not measurements of Mathis's projects. Generated files are
ignored; their sources and build command are versioned.

## Evidence and verification

The [research inventory](references/README.md) and [manifest](references/manifest.json)
cover 18 images across six videos and two posts. The images are Theo's; they are
linked, not stored here. Public mirror stills
have weaker provenance than primary post images, and positions follow the
mirror. The manifest preserves those differences and the SHA256 hashes of the inspected
copies. The earlier
Thariq gallery was the wrong target and is excluded from this kit.

Run the focused checks from the config root:

```bash
python3 scripts/check-html-report-kit.py
python3 scripts/check-agent-kit.py
node --check agent/skills/html/assets/report-kit/report.js
```

The focused checks exercise bundling, offline resource handling, source/output
preservation, and actual controls and chart boundaries in an isolated Chromium
profile. They do not prove every future report's content or visual quality.

Shared Inter typography is embedded for stable output across hosts; its
upstream revision and retained license are documented in the component guide.
