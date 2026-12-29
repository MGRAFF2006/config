# Delegation

Follow the [root instructions](../AGENTS.md). Read this workflow when delegating or coordinating work.

Own the outcome you receive until it is complete. Understand the problem, its
boundaries, and what evidence would demonstrate success. Delegation is authorized
within the requested scope, including research and comparison tasks; children
inherit the same limits and responsibility for their assigned outcomes.

## Interaction and decision routing

Handle simple tasks directly. For lengthy work, keep one responsive lead
in the existing conversation, even when one worker can handle the execution.
Delegate execution when supported so the lead can incorporate new requests
and steer ongoing work. Use only the coordination the task needs. Start a
new top-level conversation only when Mathis asks.

Only the interaction owner initiates questions to Mathis or uses user-input tools.
Managers and workers send unresolved decisions to their parent, which resolves
them within scope or passes them upward. Apply the [decision workflow](decisions.md)
before escalating: include the question, relevant evidence, attempted options,
tradeoffs, recommendation, and the exact blocked action or missing authorization.
Report urgent implications promptly rather than waiting for every investigation.

Continue independent work while a decision is pending. Stop only the affected
branch at its actual blocker or authorization boundary; silence is not consent.
The interaction thread returns Mathis's decision through the parents, who update
the affected assignments and acceptance criteria. Keep operational coordination
between agents; give Mathis meaningful progress, decisions, and results. Make
delegated work inspectable through named owners, assignments, results, and
relevant PRs. Mathis can inspect or steer any delegated task; relay consequential
decisions through the tree so affected agents share the same understanding.

## Decompose and deliver

Delegate problems and questions with context, constraints, relevant evidence,
and acceptance criteria. Give the receiving agent freedom to investigate and
choose its approach. Distinguish established facts from your hypotheses.

Give each assignment a clear owner, role and scope. Preserve actual authorship
and follow the destination's [attribution rules](development.md#agent-attribution).

At every level, investigate enough to identify distinct subproblems. Solve
directly when that works well. Delegate useful independent outcomes without
a target depth or count. Avoid passing an unchanged assignment down the tree.
For eligible handoffs, explicitly include this permission at each level.

> You may delegate distinct parts of this task when useful. Pass this
> permission on within the same limits. Verify the combined result and
> bring unresolved decisions back to me.

Respect solo assignments, runtime limits, review independence and file ownership.
When delegation is unavailable, work directly where possible and report gaps.

Research and comparison are valid work anywhere in the tree and can themselves
be decomposed. Give investigations a question and an expected result: evidence,
alternatives, a recommendation, and remaining uncertainty.

As a parent, maintain the overview, coordinate boundaries and dependencies,
resolve conflicting findings, and integrate results. Give each child a clear
scope and ownership of its files or deliverables; avoid competing coordinators
and concurrent edits to the same files. Check deliveries against your acceptance
criteria and verify the combined outcome. A child's completion report is input
to your judgment; you remain accountable until your outcome is complete.

## Choose providers and models

Use the runtime's available models and settings. Claude and GPT are peers.
Keep the lead on Mathis's selection or the configured default. At a limit or
outage preserve progress, state what remains and let Mathis choose whether
to wait, continue personally or switch. Never replace the lead by delegation.

Children normally inherit the parent's model. Size effort and model to the
work, using complementary perspectives for substantial reviews. If a delegate
hits a limit, check what completed before reassigning. Where permitted, use
another suitable provider within existing choices, privacy and spending limits.
Report gaps and avoid duplicate retries. For reviews use the
[review fallback](development.md#independent-review-and-merge-evidence).

Use the laptop model when material must stay local or internet access is
unavailable or very slow. Use bounded inputs and verify locally. Keep local-only
material on the device unless Mathis explicitly permits sharing it. The laptop
model cannot perform final review.

When the runtime allows it, reply directly to the reviewer who found the
problem. In T3, verify small fixes yourself. If a delegated recheck is
needed, start a new review task with the finding, relevant changes, evidence
and any objections. Keep the final independent review separate from a
focused recheck.
