---
name: reviewable-pr
description: "Use when preparing, splitting, opening or updating a PR, presenting evidence or replying to review feedback."
---

# Make the change easy to review

Check for an existing PR before opening one. Read the project template,
actual base, full diff and existing discussion. For a standalone draft, use
the supplied facts and identify missing verification. Follow the
[development workflow](../../workflows/development.md) for scope, publication,
attribution, review and monitoring.

## Title and description

Name the outcome in the project's style. Write for someone new to the thread.
Explain the problem and what changes in one or two plain sentences. Show the
strongest evidence, ideally a comparable before and after. Prefer pictures
or a short recording for visible changes. Include material gaps, risks,
dependencies and technical decisions that matter to the reviewer. Respect
required fields without imposing a fixed format or length.

Refresh the title, description and proof against the final diff. Preserve
human context and links to useful evidence. Keep long logs in accessible
artifacts and review history in its threads.

## Review discussion

Give each substantive question or finding from a person, agent or bot a
direct reply in its original thread. Discuss trade-offs and follow-ups in
as much detail as needed. For a fix, point to the change and the result of
retesting the reported case. For a disagreement, explain the evidence and
what remains uncertain. Revisit the conclusion when new evidence arrives.

Updating the description never replaces a reply. Continue following the
[PR and its reviews](../../workflows/development.md#pr-monitoring-and-rollout).
