# Guardrails

The hard rules that keep the Codex integration safe and actually useful. Each is a constraint, not a judgment call — violating one is a defect.

| # | Rule | Why |
|---|---|---|
| **G1** | **Never send secrets, tokens, PII, or identifying data to Codex.** No `.env` files, auth tokens, private keys, personal data, client identities, or anything that re-identifies a person or organization — including value *combinations* that re-identify. Scrub before any hand-off, including blind-recompute inputs. If it can't be cleanly de-identified, it stays on Claude. | Third-party egress of sensitive data is a security and confidentiality breach. Codex should only ever see de-identified data, public content, and read-only checkouts. |
| **G2** | **Voice/brand generation stays on Claude.** Another model may run a *structural or factual* check of voice content, but never a voice *rewrite*. | Voice fidelity lives in the orchestrator's context and style references; an external model produces plausible-but-off output. |
| **G3** | **Context-bound work stays on Claude.** If a task needs live tool/MCP state or the conversation itself, it can't be offloaded — Codex can't see any of it. | Codex has no session, no MCP, no auth. Offloading context-dependent work yields confident, wrong answers. |
| **G4** | **A cross-check reviewer is always top-tier.** Never a cheap model reviewing a frontier output. | A weak model checking a strong one adds noise, not perspective. |
| **G5** | **Keep concurrency at 1 per box.** `FLEET_MAX_CONCURRENCY=1`. | Subscription-auth ban-avoidance — behave like one human user per account. |
| **G6** | **Codex reviews artifacts and emits self-contained output — it never "runs" a pipeline.** No MCP, skills, auth, or context. Every offload is "Claude produces X → Codex reviews/transforms X," never "Codex runs the build/crawl/migration." Free local commands (git, lint, tests) stay on the orchestrator. | Codex structurally lacks the tools and credentials; "Codex runs X" tasks either fail or would need credentials it must not have (G1). |
| **G7** | **Never a gate on an irreversible write.** A context-blind second opinion is never the greenlight on a destructive or production action. Run the grounded check first; Codex is at most a second opinion. | False confidence from a context-blind gate on an irreversible action is the dangerous failure mode. |
| **G8** | **Respect "free."** An inline orchestrator turn is already paid for. Offload only when parallelism or a genuinely independent frontier beats it — never on sub-minute work where the round-trip is net-negative. | The premise of the setup is that the orchestrator is the cheap default; offload has to earn its cost and latency. |

## The scrub checklist (before any hand-off)

Before pointing Codex at anything, strip:

- Secrets, tokens, API keys, `.env` contents, auth files.
- Personal data and any person's identity.
- Organization/client/entity names where they're not public.
- Unique identifiers and unique values (IDs, reference numbers, one-of-a-kind amounts).
- Verbatim excerpts of private communications or documents.
- **Value combinations** that re-identify even when each field alone is innocuous.

If what's left can't answer the question, the task stays on Claude.
