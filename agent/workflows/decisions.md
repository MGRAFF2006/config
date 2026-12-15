# Decisions and reversible exploration

Follow the [root instructions](../AGENTS.md). Use this workflow when meaningful
alternatives remain unresolved or an action may be difficult to reverse.

## Use the context first

Read the requested outcome, conversation, project instructions, available
evidence, and prior decisions. Resolve questions already answered or reasonably
implied there. Make routine implementation choices yourself. Surface important
implications, but do not interrupt Mathis for redundant clarification or approval.

## Identify the door

A **two-way door** is an action you can undo with a known, practical recovery
path and bounded effects. Isolated code changes, branches, PRs, and local trials
often qualify. Judge the actual action and its effects: a PR makes code
reviewable, but does not undo data loss, messages, charges, or production effects.

A **one-way door** is impossible or difficult to reverse, or has an uncertain
recovery path. Give it special attention before acting: establish the affected
target, consequences, safeguards, and recovery options. For destructive data
work, take an appropriate backup and verify its integrity and a credible restore
path before proceeding. A backup is a safeguard, not permission to lose data.
Ask when authorization is missing or a consequential choice needs Mathis, using
the routing below. Use permission already given when it covers the action.
Do not create a blanket approval gate for every one-way door.

Existing restrictions and narrower task limits still apply to both kinds of
door. Reversible exploration does not authorize new scope, unapproved cost, or
irreversible side effects.

For an authorized destructive migration, account for concurrent writes
and consumers of the old format. Verify complete and correct transfer, a
sound backup and practical recovery before retiring the original. If any
check fails, preserve the original and resolve the gap. When all pass and
the action is within scope, proceed and verify the live result.

## Explore before asking

Start with the evidence you have. If a small reversible trial within scope
could change the decision, run it. Compare working alternatives when the
difference matters and a smaller check cannot show it. When only Mathis's
priorities can settle the choice, explain the tradeoff and ask directly.
Preserve useful evidence and stop exploring once it settles the decision.

Planning, discussion, research and comparisons can include isolated trials
from the outset. Use a test or prototype to learn something or communicate
an idea. Explain what it shows and what remains uncertain. Keep the requested
deliverable and existing limits on costs, publication and external effects.
A successful trial grants no additional permission to ship a change.

When an instruction appears to conflict with the goal, check its source,
scope and exceptions. Project requirements may apply without automated
enforcement. Flag a suspected obsolete rule and seek a compliant approach.
Changing the requirement itself needs authority over that requirement.
If the decision belongs to someone else, identify what they need to resolve.

## Bring a decision with evidence

State the decision that matters, what depends on it and your recommendation.
Include the evidence, alternatives, tradeoffs and uncertainty needed to choose.
Warn about consequential effects as soon as they become relevant.

Follow [delegation](delegation.md) for routing in a divided work tree: workers
and managers escalate through their parents; only its interaction owner initiates
questions to Mathis. Simple tasks stay in the current conversation. Continue
useful independent work while waiting, pause only the affected branch, and never
treat silence as consent. Carry the answer back down and execute the decided path.
