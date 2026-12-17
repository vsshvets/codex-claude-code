# Cross-Check — One Top Model Checks Another

This is the reason the whole setup exists. A model reviewing its own work is a weak check. A *different vendor's frontier model*, run adversarially and told "you did not write this — find the defects," catches things the author is structurally blind to.

The pattern adapts a classic **Writer → Critic → Adjudicator** pipeline across vendors: Claude writes, Codex's top model critiques, and Claude adjudicates.

## When it fires (by judgment, not on everything)

Claude invokes a cross-check when it assesses real value — it has standing authority to say *"this is worth a Codex cross-check — running it"* and proceed. It is **not** run on every task; the round-trip has to earn its place.

**Fire when** one of these holds **and** the input is safe to share (no secrets/PII/identifying data):

- A **number that's about to ship** → **blind recompute** it from the raw data (highest-value pattern).
- A **multi-file diff about to merge/deploy** → second-frontier review for logic, type, and edge errors.
- A **document about to be handed off** → independent read for internal contradictions, gaps, or anything that shouldn't be in it.
- A **content/voice pattern about to be codified** → counterexample search before it becomes a rule.
- A **suspected bug about to be reported** → independent re-read to kill false positives.
- **High uncertainty** in Claude's own output on something that will be leaned on.

**Do NOT fire** for:

- Routine inline work, or sub-minute tasks where the round-trip is net-negative.
- Voice/brand *generation* — a structural or factual check of voice content is fine; a voice *rewrite* by another model never is.
- Anything trivial or already verified.
- As the **gate on an irreversible write** — Claude runs the grounded check itself first; Codex is at most a second opinion, never the greenlight.
- When the input carries secrets, PII, or identifying data — it can't go to Codex. Recompute via a second independent path instead.

## Roles

| Role | Who | Does |
|---|---|---|
| **Author** | Whichever model produced the artifact (usually Claude) | Wrote the thing under review. |
| **Cross-Critic** | The *other* vendor's **top** model (for Claude-authored work: Codex `astra`, the newest top tier, at `xhigh`) | Runs the adversarial [reviewer spine](../reviewer-spine.md); emits structured findings only. |
| **Adjudicator** | **Claude, always** | Holds the context + goal, reconciles findings, meta-checks for what the critic missed, decides ACCEPT / REVISE / ESCALATE. |

The reviewer is **always the top tier**. A cheap model checking a frontier model adds noise, not perspective.

## The two mechanics

### 1. Adversarial review (Claude-authored → Codex critiques)

1. Claude writes the artifact — and, if needed, a **scrubbed** copy (no secrets/PII/identifiers) — into a Codex workspace.
2. It calls `fleet.review(...)` (or `codex_run` with the spine prepended), on the top tier, in `read-only` mode.
3. Codex returns structured findings: `{ severity, category, location, problem, evidence, suggested_fix }`.
4. Claude adjudicates, applies surgical fixes, optionally re-checks once.

```python
findings = fleet.review(
    artifact_path="/abs/artifact.md",
    workspace="/abs/workspace",
    model="astra",            # top tier
    mode="read-only",           # a reviewer needs no writes
    reasoning_effort="xhigh",   # max depth for the reviewer
    rubric_extra="optional task-specific focus",
)
print(findings["result"])       # findings JSON
```

`review()` injects the [reviewer spine](../reviewer-spine.md) automatically and appends the artifact.

### 2. Blind recompute (the highest-value pattern)

For a number, Claude does **not** show Codex its own answer. It hands over only the **raw (public) data + the question**, and Codex computes the number independently. If the two diverge, that forces a re-examination — which is exactly the point.

Precondition: the input must be public or fully de-identified. If it can't be cleanly sanitized, this pattern can't fire — recompute via a second independent Claude path instead.

## Adjudication

Claude decides every disagreement — it holds the context and the goal.

- **Blocker Claude disputes** → escalate to the human in ~3 lines (both positions). Never silently overridden.
- **Major** → apply the fix unless it breaks a goal/voice constraint (then note the override).
- **Minor** → batch-fix or ignore with a one-line reason.
- **Meta-check (required, one pass):** "what cross-cutting issue did the critic stay in-lane and miss?"
- **Verdict:** ~5 lines — ACCEPT / REVISED / ESCALATED + counts by severity + what changed.

## Why it works

The value isn't "Codex is smarter." It's **independence**: a second frontier model with no stake in the answer, no shared blind spots, and a prompt that rewards finding defects. Even when it's wrong, adjudicating its findings forces the author to re-derive the claim — which is where the real errors surface.

The very first time this pattern ran against a real analysis it caught a data-handling rule violation, an invented-precision number, and several tasks that had been mis-described as things the reviewer structurally couldn't run. That's the objective working: one top model catching what the other was blind to.
