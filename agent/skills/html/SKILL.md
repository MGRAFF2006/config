---
name: html
description: "Use for individual inline charts, diagrams and interactive examples, or for explicitly requested standalone HTML plans, reports, explainers, presentations, mockups and tools. Keep ordinary application work in the project UI."
---

# HTML

## Choose the delivery

Keep plans, results and explanations in chat by default. Use HTML when it
makes a point easier to understand. Use the [report kit](references/report-kit.md)
for consistent visuals. Its black canvas, Inter typography, spacing and color
roles stay the same across chat themes and standalone reports.

- **Inline visual.** Embed only the chart, diagram or interaction, with
  essential labels, units and context. Keep the surrounding text in chat.
  Build with `--mode inline`. In T3 use `html_preview` before `html_render`.
  Leave the page and outer spacing transparent. The builder gives the
  visual its own black background.
- **Requested HTML document.** Use `--mode standalone` for the full file.
  By default give Mathis one link to open in a browser. Embed the full
  document only if requested. Keep the same link when updating a living
  document where possible. A browser link does not authorize public hosting.

## Reuse and extend the kit

Look through the [component guide](references/report-kit.md) and
[examples](assets/report-kit/blocks.body.html) first. Use an existing component
or combine a few when they fit. Changing the data, labels or arrangement of
existing components needs no template review.

If a new visualization would help, build a working example in the task and
present it with the result. Identify the new component and ask Mathis once
whether to add it to the shared kit for reuse. Keep the original task moving.
If Mathis asks for changes, show the revised example and let him review
that version for reuse. Do not repeat the question for an unchanged example.

Only after Mathis has seen and approved that visual for reuse, follow the
[template procedure](references/report-kit.md#add-an-approved-visualization)
without another permission prompt. Silence or approval of the underlying
result alone leaves it local to the task. This exception covers the approved
visual and its supporting assets, documentation and tests. Other kit changes
still need an explicit request.

## Assemble the output

For inline use, copy just the useful component markup into a task-local
body fragment. For full documents start from the closest plan, result,
explainer or comparison [template](assets/report-kit/). Use
[the builder](scripts/build_report.py) with `--body`, `--title`, `--mode`
and `--output`. It embeds the CSS, JavaScript, font and local images.

## Read the room before designing

Inspect the user's request and any material they supplied. When working in a repository, look for its design language in `AGENTS.md`, `CLAUDE.md`, design-system documentation, tokens, existing components, and nearby artifacts.

Respect project requirements. Follow explicit visual preferences, then
established conventions. Use the audience and purpose to guide open choices.

For a bespoke artifact, consider the following before building it.

- **Audience and job:** who will use this, and what should they understand or do?
- **Form:** document, presentation, interface, diagram, or data visualization.
- **Register:** quiet and workmanlike, polished and editorial, or intentionally expressive.
- **Fidelity:** whether to preserve the user's structure and wording or synthesize more freely.
- **Interaction:** what benefits from exploration, sequencing, filtering, or motion, if anything.

The report kit already answers the visual questions for routine documents.
Read [`references/creative-direction.md`](references/creative-direction.md)
when a request calls for a distinct visual direction, presentation, or interface.
That reference does not require redesigning the report kit for each subject.

## Load only the guidance the artifact needs

- For reports, briefs, plans, explainers, and decks, read [`references/documents-and-presentations.md`](references/documents-and-presentations.md).
- For interfaces, mockups, calculators, and other tools, read [`references/interfaces.md`](references/interfaces.md).
- For architecture, process, sequence, state, hierarchy, or concept diagrams, read [`references/diagrams.md`](references/diagrams.md).
- For quantitative charts, tables, metrics, or data stories, read [`references/charts-and-data.md`](references/charts-and-data.md).

Requests can span forms. Read every reference that materially applies, then give the artifact one coherent direction.

## Build contract

- Produce one `.html` file with its essential CSS and JavaScript inline. It should work when opened directly, without a build step. Do not require a network connection unless the user permits external dependencies.
- Use real content. Do not fill prominent space with placeholder copy, decorative statistics, or controls that do nothing.
- Let content determine structure. A sequence should read in order; a comparison should make differences easy to scan; an interface should expose state and actions; a diagram should make relationships legible.
- Use semantic HTML, responsive layout, accessible contrast, visible keyboard focus, and reduced-motion handling. Make interactive elements work with a keyboard.
- Keep the page body free of accidental horizontal overflow. Put intentionally broad content in a contained scrolling or pannable region.
- Use the kit's shared tokens and components for routine documents. Preserve color meaning across coordinated views; status colors and category colors have separate roles.
- Treat motion as explanation or feedback. If removing an animation loses no meaning or useful feedback, remove it.
- Follow the user's or project's theme policy. When none exists, give durable utility artifacts considered light and dark themes if that improves their use. A deliberate single-theme concept is valid.

## Finish the work

Keep inline build fragments out of the user's project unless they are a
requested deliverable. Save requested documents to the chosen destination.
Check layout at wide and narrow widths, exercise controls, check for console
errors and verify the visual communicates the intended result. Follow the
available runtime's preview rules. Report material gaps in verification.

Adapted from [plannotator/effective-html](https://github.com/plannotator/effective-html/tree/2ac1dfecb0f2474e75260cb6d3c9b9d6d9b5062e/skills); MIT license included.
