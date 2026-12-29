# Development and review

Follow the [root instructions](../AGENTS.md). Read this workflow when implementing, verifying, or reviewing changes.

## Code and proof

Keep the implementation small and the requested outcome whole. Follow the
real user action through every affected path and verify the result. Leave
out speculative features, placeholder code and unconnected scaffolding.

Use the [decision workflow](decisions.md) for unresolved alternatives and actions
that are difficult to reverse. Keep trials isolated and reviewable; a PR does
not make production side effects reversible. Keep evidence from consequential trials.
Share it only when appropriate for the destination and authorized audience.

Match the repo's stack, structure, types, formatter and focused checks. Prefer
existing utilities and the standard library; avoid dependencies and frameworks
introduced for speculative needs. For new TS apps prefer modern Vite tooling
unless project context says otherwise; use Bash/TypeScript for glue and Compose
for existing multi-service patterns. Bash scripts use `set -euo pipefail`.

Preserve type guarantees and surface errors. Avoid unrelated refactors.
Comment on intent when the code alone leaves it unclear.
New projects need a useful README and .gitignore; use relative/configured paths
in shared code.

Run the smallest meaningful verification; repo-required checks win. Do not run
whole-repo suites casually. For visible changes, exercise the changed flow in
the real app and show the outcome, including clipping/empty/error states when
relevant. Name the exact unverified target or missing capability.

Reuse the existing skill for a capability and project record for decisions.
Follow the publication rules below. Use existing project records for work,
review history and shipped progress. Shared skills live in
`agent/skills`; install links with
`scripts/install-agent-kit.sh`. Descriptions select workflows; load only what
the task needs. Change skills only on request or to add an HTML visual
Mathis has reviewed and approved for reuse under the root instructions.
Preserve personal adaptations when reviewing upstream updates.

## Tests with a purpose

For a stubborn bug, reproduce the failure where possible. Test competing
explanations, including whether several causes can produce the same
symptom. If fixes keep failing, revisit their shared assumption. Try to
break the fix with a different sequence of events before declaring success.

Give each test a clear scope: a required behavior, contract, invariant, or
concrete regression. Be able to explain the scenario, expected result, and real
failure it would catch. Derive expectations from the requirement, not by copying
the implementation's algorithm or conditions into the test.

Do not add tautological assertions, arbitrary constant checks, or tests whose
only purpose is confirming that an `if`, loop, language feature, or library works.
Test the application rule expressed by that code. Even a one-line permission
check can deserve meaningful coverage; syntax and line count do not determine
test value. Source-text assertions need a reason that the representation itself
is part of the contract.

Exercise the actual production behavior at the narrowest useful boundary: unit,
integration, or end-to-end, depending on the failure being caught. Mock external
boundaries when needed, but do not replace the behavior under test and then
assert the mock's predetermined answer. Include important error and boundary
cases within the test's stated scope, rather than generating speculative cases
or chasing test counts and coverage percentages.

Check that the assertion would detect a plausible break in the intended behavior.
For regression fixes, demonstrate failure before the fix and success afterward
when practical; the failure must be the relevant defect, not a broken fixture or
import. State when the earlier failure was not reproduced. Reuse or extend
existing tests when they already cover the concern. Do not add tests for
reversible, low-impact edits merely as ceremony; repository-required checks
still apply. Reviewers should assess what tests prove and miss, not just whether
they pass.

## GitHub work and review history

Git permissions and merge conditions live in the root. Research within an
implementation task can support its authorized changes.

Choose by the destination and Mathis's relationship to the project. A personal
fork doesn't make its upstream his. Check project rules on contributions,
assistance and disclosure before publishing.

- In Mathis's projects an implementation request covers pushes to the existing
  remote, PRs and related comments. Use GitHub for substantive history. Keep
  one concise independent review summary on the PR and link findings to fixes.
- In shared projects, follow the team's workflow and publishing permissions.
  Keep history tidy and avoid extra activity.
- For third-party contributions, publish only when Mathis requests submission.
  That includes scoped fixes and normal replies on the same PR. Keep internal
  reviews and evidence private. Never publish internal agent reviews upstream.

Give independent implementation work its own branch and worktree. A research
task or coordinator alone needs no PR. Keep changes reviewable and link
dependencies. Preserve important decisions in the appropriate project record.

## Roadmap

Use the project's GitHub records as the source of truth. In Mathis's own
projects the lead maintains the items for its work. Follow the team's
workflow and existing publication permissions elsewhere.

- At start or resume, find the relevant issue and PR, check their actual
  state and reuse them. A self-contained fix usually needs only a PR.
  Use an issue for work that needs coordination, spans PRs or sessions, or
  should survive the current PR. Capture impact, evidence and what done means.
- Update the existing item as soon as the plan, a blocker or the outcome
  materially changes. Edit the relevant text or status, preserving human
  contributions and priorities. Avoid routine progress comments. Link related
  PRs. Use an automatic closing reference only if merging completes the issue.
- At handoff or completion, verify the record matches the outcome. Keep partial
  work open, close completed issues after verification and report any failed
  update. Do not silently drop commitments or pick up unrelated work.
- Use project conventions first. On tracked issues without a status convention,
  a standalone line such as `Roadmap: Now`, `Roadmap: Next` or `Roadmap: Later`
  can express the agreed plan. Add `Roadmap: Blocked` while blocked and explain
  what would unblock it. Clear obsolete markers when the facts change. A
  stale flag is a prompt to check the facts, never proof that work is abandoned.

The [private roadmap](../../docs/agent-roadmap.md) derives status from GitHub
and flags inactivity. Refresh it on demand after meaningful changes on the
host running the timer. No separate task list or periodic GitHub commentary.

## Disk and worktree hygiene

Before disk-heavy operations check the actual filesystems for the checkout,
builds, caches and container data. Keep at least 10 GiB and 10% free on
shared hosts. If capacity is tight, reclaim your own unused resources or
move the work. Report unresolved capacity limits.

Save useful evidence and remove task-only resources immediately after their
last use, including failed experiments. Account for delegates' worktrees,
processes, containers, test data, prototypes and temporary deployments. Verify
cleanup. Protect other people's work, active sessions, deliverables, regression
tests and ongoing services. Stop only processes you own during cleanup.

Keep demos Mathis is trying available until reviewed or replaced. Arrange
automatic expiry for unattended demos seven days after handoff unless Mathis
specifies otherwise. Give the expiry in Berlin time. If cleanup is blocked,
report what remains and how to resolve it.

## PR names, descriptions, and evidence

Use [reviewable-pr](../skills/reviewable-pr/SKILL.md) when preparing or updating
PR titles, descriptions and evidence or responding to review feedback.
Follow project templates. Open PRs and issues with the impact and why in
one or two plain sentences. In replies, address the question directly and
give the reasoning and technical detail the discussion needs. Show
the best evidence available, such as a screenshot, short recording, focused
test, reproduction or relevant log excerpt. Link to existing proof where
possible. Tie verification to a revision and performance to actual measurements
and conditions. Ensure the audience has access and redact private material.

## Agent attribution

Preserve accurate authorship, required signatures, sign-offs and disclosures
everywhere. Leave Git configuration alone. In Mathis's projects keep agent
attribution compact. Use the actual role, stable identifier and known model
where useful, with an `Agent: <stable-agent-id>` commit trailer. Distinguish
reviewer and messenger and include the reviewed revision. Never guess metadata
or publish private context. A separate account alone cannot make review
independent.

Omit optional agent footers and trailers in shared projects unless team
practice calls for them. Omit them upstream unless required. Keep private
transcripts and internal review details out of public contributions.

## PR scope and dependencies

Give each PR one coherent, stated outcome and acceptance criteria. Keep its
scope reasonable for a reviewer to understand the change, dependencies, and
verification. Judge this by concerns and behavior, not an arbitrary line count.
Split work that needs separate reasoning, rollout, or acceptance into separate
PRs. Include the implementation, tests, and documentation needed for the stated
outcome; avoid unrelated cleanup and speculative features.

Keep that boundary stable through review rounds. Review feedback does not
authorize new features or a broader redesign. Fix defects in the scoped change;
put additional concerns in separate linked PRs within the authorized task, or
record them for a later decision when they exceed that authorization. Do not
treat every suggestion as a new acceptance requirement.

When another change is a prerequisite, make it a lower PR in the stack and base
the dependent PR on it. When follow-up work depends on the current change, stack
it above. State the relationship, base, and merge order in each PR. Independent
concerns need linked separate PRs without an invented dependency. Verify each
layer against its declared base and the combined affected flow. If the base
or HEAD changes, recheck affected behavior. Get final review on the actual
result once the changes settle.

Scope separation must not defer a correctness or safety requirement past the
merge that needs it. An introduced regression belongs to fixing the current
outcome; a prerequisite fix in another PR must land before its dependent change.
Optional improvements and unrelated existing bugs do not expand or block the
current PR unless they affect its correctness or safety.

## Branch maintenance

Commit coherent progress frequently, especially before risky steps, changes
of direction, pauses and handoffs. Stage only the task's work. Exclude secrets,
generated debris and disposable data. Before pushing, group changes into
reviewable commits. Keep tests with the fix, preserve authorship and fold
experiments into the relevant change. During review prefer a focused follow-up
commit to a cosmetic rewrite that would obscure review context.

Check ownership, dependencies, local edits and actual remote tips. A shared
account alone proves no ownership. Protect default, release, integration and
shared branches. Preserve history whenever outside work depends on a branch.
Use merges or a new branch if necessary. Only discard your own isolated
experiments or hard reset isolated work after checking all local changes and
commits and verifying that nothing valuable will be lost.

For an isolated branch or a complete stack controlled by this task, coordinate
with delegates and save each starting tip in a temporary Git ref. Protect
unique unpublished work separately. Internal stack dependencies are allowed.
Update from the base upwards. Verify the diff and relevant behavior, including
the combined result. Confirm identical final file trees for history-only edits.

Publish authorized rewrites of owned task branches individually with explicit targets and
`--force-with-lease=<ref>:<expected-oid>` against each inspected remote tip.
Never use plain force. If a tip changes, stop and reconcile. Retain recovery
refs through failed or partial pushes. After verifying the intended result on
every affected remote branch remove those refs and rely on published history.
Refresh checks and final review on affected PRs. Other destructive operations
keep the root's explicit permission requirement.

## Independent review and merge evidence

Give independent reviewers the intended outcome and constraints, but require
them to inspect the implementation and affected callers or shared behavior.
Review both acceptance criteria and bugs or oversights beyond the feature's
happy path: regressions, missing cases, error handling, and effects on existing
behavior. Check security, data integrity, concurrency, and lifecycle assumptions
where relevant. A review that only confirms the feature description is incomplete.

Make findings actionable: identify the affected location, triggering conditions,
expected and actual behavior, and consequence. Support them with the most useful
evidence available: an exact error excerpt, failing test or minimal reproduction,
annotated screenshot, recording, or diagram. Use inline comments and small code
suggestions where appropriate. Keep the explanation understandable without relying
on an image alone, distinguish reproduced failures from inferred risks, and apply
the PR evidence guidance above. Review evidence should clarify the finding without
expanding the PR's scope.

### Review in proportion to the change

- **Initial review.** Normally use independent Claude and GPT reviewers for
  substantial work. Give them complementary angles. One independent reviewer
  can cover a small, straightforward change. Authors cannot approve their
  own work. Laptop NPU models do not perform final review.
- **Corrections.** Test the fix and reply to the reviewer who raised the
  finding when supported. Include the relevant diff, the original trigger
  and the result. Focus on the fix and nearby behavior. Widen the review
  when a change invalidates earlier conclusions. Follow the
  [runtime rules](delegation.md#choose-providers-and-models) for rechecks.
- **Final review.** After corrections, have one fresh independent reviewer
  assess the complete PR against its base at the exact final HEAD. Give them
  the goal and constraints so they can form their own judgment. A focused
  recheck alone cannot clear the PR. If a fresh full review already passed
  on the unchanged result, it counts. If the final review finds a blocker,
  fix it and get a fresh review of the corrected result once it settles.
  Avoid restarting both reviews after each edit.

If a benign request was misunderstood, clarify it once. Respect refusals and
usage limits. If a provider remains unavailable, report the gap. The lead may
rely on one independent reviewer for low-risk work with a clear recovery path.
For consequential changes, get a second independent perspective, using a
different focus within the available family if needed. Avoid repeating a
failed approach without new evidence. This fallback applies only to review
and never waives required approvals or the independent final pass.

### Decide whether to merge

Record the reviewed commit, scope, findings and resolutions, verification,
gaps and recommendation under the destination's publication rules above.
Assess findings in good faith. Resolve correctness and safety problems,
explain disagreements with evidence and keep optional work separate.
A linked follow-up cannot clear a blocker.

Check the final revision, required checks and approvals, deployments,
migrations and other external effects against the [decision workflow](decisions.md).
Proceed only after a clean independent final review, passing required checks,
required approvals and resolution of correctness and safety findings. Confirm
that HEAD and the reviewed result still match. If anything is missing, keep
working or report the specific blocker. Missing results are never passes.

When ready, judge the actual impact and recovery path. A narrow, tested fix
with a straightforward rollback can merge autonomously within scope. Verify
the merge and report the result. If broad impact, a hard-to-reverse effect
or a judgment call warrants Mathis's decision, leave it open and send a
short readiness note with the PR link, evidence and decision needed. Respect
explicit holds, project rules and existing authorization. Keep monitoring
until merge, closure or handoff.

## PR monitoring and rollout

The lead follows each PR opened, taken over or pushed to, including every
affected stack layer. Start with existing feedback and checks. Track comments,
reviews, CI, conflicts and previews until merge, closure or explicit handoff.
Use runtime monitoring where available. In T3 use its PR watch for pending
checks and reviews. Track deployments separately if needed. Report monitoring
gaps. Watching confers no additional merge or deployment authority.

Check human, agent and bot feedback against current behavior. Answer each
substantive question or finding in its thread, including follow-ups.
Fix and test valid scoped defects, push, refresh checks and review, then
reply with evidence. Seek another perspective on disputed findings when
useful. Explain disagreements and investigate new evidence. Skip routine
status updates and duplicate acknowledgments. For important
independent work reuse or create a linked issue and delegate a separate PR
where authorized. Preserve scope and publication limits.

Before merging, check what will ship, pending migrations and how to recover.
In Mathis's projects the normal automatic production rollout of a routine
recoverable authorized merge is included. Respect holds, costs and limits on
unrelated releases. Follow deployment to completion even after PR monitoring
ends. Verify the expected version and safely exercise the changed behavior.
Report the result and verification gaps. Investigate failures and recover
within scope. Escalate promptly if recovery needs additional authority.
