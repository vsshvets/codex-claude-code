# Usage

Three ways to reach Codex, one model/tier table, and the sandbox modes.

## A. From inside a Claude Code session (MCP tools)

Claude calls these directly. Typical shapes:

```jsonc
// See what's available
codex_servers {}

// Synchronous hand-off — block for the answer
codex_run {
  "task": "<full self-contained instruction>",
  "mode": "read-only",
  "model": "gpt-5.5",
  "reasoning_effort": "high",
  "workspace": "/abs/path/to/a/repo"   // omit for an isolated scratch workspace
}

// Async fan-out — submit now, poll later
codex_submit { "task": "<long task>" }        // -> { server, job_id }
codex_status { "server": "local-mac", "job_id": "..." }
codex_result { "server": "local-mac", "job_id": "..." }
codex_cancel { "server": "local-mac", "job_id": "..." }
```

`workspace` points Codex at a real directory it should treat as its working root (e.g. a checked-out repo). Omit it and the worker gives the job an isolated scratch workspace.

## B. From Python (the dispatcher)

Any script, Workflow, or cron job can import the dispatcher:

```python
import sys; sys.path.insert(0, "~/.claude/api_helpers")   # expand ~ in real code
from codex_fleet import CodexFleet

fleet = CodexFleet()
fleet.health()                                   # list workers + load

rec = fleet.run("Summarize this file in 5 bullets", workspace="/abs/repo")
print(rec["result"])

recs = fleet.run_many(["task A", "task B", "task C"])   # fan out across the fleet

findings = fleet.review(                          # the cross-check path (see 04)
    artifact_path="/abs/artifact.md",
    workspace="/abs/workspace",
    model="gpt-5.5", mode="read-only", reasoning_effort="xhigh",
)
```

## C. From the CLI

```bash
python3 ~/.claude/api_helpers/codex_fleet.py health
python3 ~/.claude/api_helpers/codex_fleet.py run    "Summarize the repo in 5 bullets"
python3 ~/.claude/api_helpers/codex_fleet.py submit "Long task" --mode workspace-write
python3 ~/.claude/api_helpers/codex_fleet.py status local-mac <job_id>
python3 ~/.claude/api_helpers/codex_fleet.py wait   local-mac <job_id>
```

## Models and tiers

Model IDs are read from Codex's own model cache; verify against `~/.codex-openai/models_cache.json` before baking any string into automation.

| Tier | Model + effort | Use for |
|---|---|---|
| **Cheap** | `gpt-5.4-mini`, `reasoning_effort=low` | Mechanical, low-stakes, parallel grunt: structural extraction, boilerplate from a template, format conversion of public data. |
| **Top** | `gpt-5.5`, `reasoning_effort=xhigh` | Important/hard work — **and always the cross-check reviewer**. |

Reasoning effort is `low | medium | high | xhigh` (threaded to `codex exec` as `-c model_reasoning_effort=<level>`).

> **Plan note:** `gpt-5.5-pro` is **not** available on the Codex ChatGPT **Plus** plan — `codex exec` returns `400 invalid_request_error` for it. On Plus, the top tier is `gpt-5.5` at `xhigh`. `gpt-5.5-pro` requires the Codex **Pro** plan; switch the top-tier string to it only after upgrading.

## Sandbox modes

| Mode | Read | Write | Network | When |
|---|---|---|---|---|
| `read-only` | ✓ | — | — | **Reviews / cross-checks** — no reason to let a reviewer write. |
| `workspace-write` | ✓ | workspace only | — | Deterministic transforms with no network. (Use this instead of the deprecated `--full-auto`.) |
| `full-auto` | ✓ | workspace | ✓ | Default. Agentic work that may fetch. |
| `danger` | ✓ | broad | ✓ | Escape hatch; avoid. |

## Choosing sync vs async

- **`codex_run` / `fleet.run`** when you want the answer before continuing (most cross-checks).
- **`codex_submit` + poll**, or **`run_many`**, when the job is long or you're fanning out several at once and don't want to block.
