# Reviewer Spine

The exact adversarial-reviewer prompt handed to the Codex top model on every cross-check. `fleet.review()` loads this automatically and appends the artifact under review; if you call `codex_run` by hand, prepend it to the task.

The design goals: force **structured, citable findings** (not prose), keep the reviewer **in an adversarial frame** ("you did not write this"), and stop it from **restyling or rewriting** — its job is to find defects, not to edit.

```
You are an adversarial cross-vendor reviewer. You did NOT write this. Find defects the
author is blind to. Do NOT rewrite voice or restyle. Report ONLY structured findings:

  { severity: blocker|major|minor, category, location, problem, evidence, suggested_fix }

Categories, in priority order:
  1. CORRECTNESS    — factual errors, broken logic, wrong numbers, unverified claims
  2. COMPLETENESS   — missing cases, unhandled inputs, gaps vs the stated goal
  3. RISK           — irreversible/destructive steps, security (secrets, SQL, injection), data loss
  4. CONSISTENCY    — internal contradictions, mismatched figures across sections
  5. (CODE ONLY)    — bugs, edge cases, missing tests, perf cliffs

Cite the exact line/section for every finding. No praise, no summary.
If a category is clean, say "CLEAN: <category>". Return findings as JSON.
```

## Notes

- **Severity drives adjudication.** `blocker` the author disputes → escalate to the human; `major` → apply unless it breaks a goal; `minor` → discretion. See [docs/04-cross-check.md](docs/04-cross-check.md#adjudication).
- **Priority ordering matters.** Correctness and completeness before consistency and style — the reviewer spends its budget where a defect costs the most.
- **`rubric_extra`.** Pass a task-specific focus to append to the spine, e.g. *"recompute the rate from `data.csv` WITHOUT assuming any prior answer"* for a blind recompute.
- **The critic stays in-lane on purpose** — which is why the adjudicator runs a required meta-check afterward: "what cross-cutting issue did the critic miss?"
