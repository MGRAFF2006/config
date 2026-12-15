# Shared report kit

Use this for inline visuals and requested HTML documents. The files in
`../assets/report-kit/` are the canonical design source. Keep their typography,
spacing, surfaces, and color roles consistent. Choose the content and layout
according to the reader's question; a plan need not have metrics or charts.

## Build an artifact

For an inline visual copy a single component from the examples. For a full
document copy the closest body template. Edit the task-local copy and run
the builder from the installed skill.

```bash
python3 /path/to/html/scripts/build_report.py \
  --body /path/to/task/report.body.html \
  --title "Concrete report title" \
  --output /path/to/task/report.html
```

The actual skill path may be `~/Documents/config/agent/skills/html` or a linked
installation. Resolve it from the loaded skill; do not assume the current
working directory is the kit. Python's standard library is sufficient.

The body is a **trusted authored HTML fragment**, without `html`, `head`, or
`body` wrappers. Escape content taken from logs or other untrusted sources;
the builder is a bundler, not an HTML sanitizer or a complete network-resource
validator. It embeds local `img src` files relative to the body, rejects
`srcset` and external script/frame/stylesheet elements, and requires SVG image
and media resource attributes to use data URIs or local fragments. Custom CSS
(including `url()` and `@import`) and JavaScript are not inspected for network
access: keep them inline and self-contained, and check offline behavior.
The default refuses to overwrite an existing output; use `--force` to rebuild it.

The default `--mode standalone` gives a requested document a full black
page with document margins. Deliver one browser link by default.

Use `--mode inline` for a single visual. Its own black canvas keeps the
same text, surface and series colors in light and dark chat. T3 supplies
the transparent outer gutter. Use `html_preview` to check layout and
`html_render` to embed it. Keep the explanation in chat. No server is needed.

Generated outputs are self-contained snapshots. Changing one leaves the
canonical assets untouched.

## Add an approved visualization

First build and show a task-local example. Follow [Mathis's review
rule](../SKILL.md#reuse-and-extend-the-kit) before changing any shared files.
Once approved for reuse, complete these steps without a second approval.

1. Recheck the latest shared components to avoid duplicating another agent's
   work. Generalize the approved design with the shared tokens. Remove private
   data and task-specific content. Use a small, clearly labeled example.
2. Add the reusable markup to `blocks.body.html` and document inputs,
   labels and accessible fallback here. Use the canonical CSS and JavaScript
   only where needed. Keep the example easy for the next agent to copy.
3. Exercise the visual in inline and standalone builds at narrow and wide
   widths. Check values, keyboard behavior where applicable and readability
   without scripting. Extend the focused checks for new behavior.
4. Save the verified change through the usual kit workflow. Keep the approval
   scoped to this visualization. No unrelated skill edits or extra publication.

## Start from a complete example

| Body template | Use | Content to replace |
| --- | --- | --- |
| `plan.body.html` | Outcome, steps, dependencies, acceptance | Work, boundaries, dependencies, checks |
| `report.body.html` | Results with before/after evidence | Every metric, explanation, condition, source |
| `explainer.body.html` | Sequence, concepts, optional detail | Concepts, relationships, code, sources |
| `comparison.body.html` | Alternatives and selection | Options, common criteria, recommendation |

The report example explicitly attributes its measurements to Theo's published
mobile report. Its values are reference data, not a benchmark of your project.
The other examples describe this kit and Mathis's request. Replace content as
a coherent whole rather than keeping convenient numbers or caveats.

## Components

All component classes start with `rk-`, inside the builder's `.rk` main element.

| Component | Markup | Job |
| --- | --- | --- |
| Heading and introduction | `header.rk-header` with `h1` and `p` | Orient without a giant hero |
| Content section | `section.rk-section` | Group one idea |
| Related panels | `.rk-grid` containing `.rk-panel` | Align comparable or coordinated material |
| Metrics | `dl.rk-metrics`, `div.rk-metric`, `dt`, `dd` | Show real measurements with context |
| Callout | `.rk-callout` with `data-tone` | Outcome, warning, or recommendation |
| Status | `span.rk-status` with `data-tone` | Explicit text plus semantic color |
| Table | `.rk-scroll > table.rk-table` | Compare exact values; contain overflow |
| Chart | Table with `data-rk-chart` | Enhance the same data rather than duplicate it |
| Steps | `ol.rk-steps` | Work sequence with acceptance or dependencies |
| Flow | `ol.rk-flow` with `h3` and `p` in each `li` | A short causal sequence; stacks on phones |
| Timeline | `ol.rk-timeline`, `time`, content in each `li` | Events with actual dates or times |
| Tabs | `[data-rk-tabs]` with `[data-rk-panel="Label"]` children | Alternate related views; keyboard arrows/Home/End |
| Search | Labeled `input[type=search][data-rk-filter="table-id"]` | Filter rows; live count and empty state |
| Evidence footer | `dl.rk-evidence` | Source, revision, conditions, uncertainty |
| Details | Native `details` and `summary` | Secondary assumptions, traces, methodology |
| Code | `pre > code` | Readable, locally scrollable source |
| Image evidence | `figure > img`, `figcaption` | Original screenshot with provenance |

Keep essential conclusions and caveats visible. Details and tabs organize
secondary material; they do not justify hiding a necessary limitation.

## Charts use semantic tables

Charts are progressive enhancements of the source table. No chart library or
network access is required. Keep every numeric cell's visible text consistent
with its raw `data-value`. Add a caption with units, scope, and measurement source.

```html
<div class="rk-scroll">
  <table class="rk-table" data-rk-chart="bars" data-unit="ms">
    <caption>Cold reopen in ms; values from the cited measurement.</caption>
    <thead><tr><th>Case</th><th data-series="neutral">Before</th><th data-series="2">After</th></tr></thead>
    <tbody><tr><th scope="row">Named case</th><td data-value="758">758 ms</td><td data-value="218">218 ms</td></tr></tbody>
  </table>
</div>
```

- **`bars`**: all numeric columns share one zero-based scale. Assign series on
  column headers. A supplied `data-scale-max` must be positive and cover the data.
- **`composition`**: one numeric column; assign series to row headings. Optional
  `data-total` defines the denominator. Any remainder is explicitly named
  “Unallocated”; a total below the sum produces an explanatory error.
- **`line`**: the first column holds ordered, equally spaced category labels;
  subsequent columns hold named series. The zero-based scale covers all series.
  Omit `data-value` for a missing observation; paths break across the gap.
  Irregular time intervals, signed values, logarithmic scales, and statistical
  uncertainty require a custom chart with an honest scale and accessible table.

All generated graphics retain the source table. Invalid data keeps the table
and shows a visible reason the chart was not drawn. Do not remove that warning
to make the report look complete. Values must be finite and non-negative.

Use series `1`–`6` consistently across coordinated views: blue, teal, amber,
purple, rose, cyan. `neutral` marks a baseline. Line series also use distinct
dash patterns. Add textual labels; color alone is insufficient. Status tones
are `info`, `success`, `warning`, and `danger`; an improvement depends on the
meaning of the metric, not on whether a number rose or fell.

## Check the result

Inspect desktop and phone widths, the meaningful interactive states, exact
values, and zero/empty/error cases relevant to the document. Check accidental
page overflow, font loading, readable axes, keyboard focus, and source links.
Without JavaScript the report should still explain the result through ordinary
HTML and tables. A passing build is not visual verification.

The focused kit check is `python3 scripts/check-html-report-kit.py` from the
config checkout. It exercises bundling and interactive behavior in an isolated
headless Chromium profile when Chromium is installed.

## Provenance

The visual references are Theo's own reports, not the Thariq gallery discussed
in one of his videos. They inform this locally authored kit; no private Theo
stylesheet or original report HTML was obtained.

- [Original mobile result report](https://x.com/theo/status/2128344768203927826).
- [Original cache report](https://x.com/theo/status/2111370893561909423).
- [Timing audit and context breakdown](https://www.youtube.com/watch?v=m-B3jIMMmUE).
- [Model usage and network reduction](https://www.youtube.com/watch?v=fpjDwg-1ATA).
- [Investigation audit and event strips](https://www.youtube.com/watch?v=5BrgFY5jIn4).
- [Cost audit and context comparison](https://www.youtube.com/watch?v=xq0eB8vxeqk).
- [Compiler goals and an engineering plan](https://www.youtube.com/watch?v=HQlk9RGx2dk).
- [Later compiler results and mobile benchmarks](https://www.youtube.com/watch?v=DkNUoPbqdQ4).

The plan reference is light themed; reuse its information structure, not its
palette. Public video stills were inspected via Homus; their timestamps are
mirror-reported. The session's full evidence manifest lives with its review
artifacts, rather than being loaded into every skill invocation.

Inter is bundled unchanged from `rsms/inter`, revision
`353b61b9f4430d5f420d56605a6e7993e0941470`, file
`docs/font-files/InterVariable.woff2`. Its SIL Open Font License is retained in
`../assets/report-kit/Inter-LICENSE.txt` and embedded in each output.
