# Architecture

Four pieces sit between a Claude Code session and the Codex model. Each is deliberately small and single-purpose.

```
Claude Code session
      │  calls MCP tool (codex_run / codex_submit / …)
      ▼
codex-fleet MCP server        server.py — stdio JSON-RPC, zero deps
      │  imports + calls
      ▼
CodexFleet dispatcher         codex_fleet.py — HTTP client, load-balances
      │  HTTP POST /jobs        across one or more worker boxes
      ▼
worker.py                     launchd service on 127.0.0.1:8787
      │  subprocess             queue, token auth, per-job workspace
      ▼
`codex exec`                  the Codex CLI, own subscription, isolated home
```

## 1. The MCP server — how Claude reaches Codex

`mcp-servers/codex-fleet/server.py` is a **thin stdio MCP wrapper** (newline-delimited JSON-RPC 2.0, standard library only). It imports the dispatcher and exposes six tools to Claude Code:

| Tool | Blocking? | Purpose |
|---|---|---|
| `codex_servers` | — | List workers with live health/load. Call first to see what's available. |
| `codex_run` | yes | Submit a task and **block until it finishes**, returning the result. The synchronous hand-off. |
| `codex_submit` | no | Submit async, get `{server, job_id}` back immediately. For long jobs or fan-out. |
| `codex_status` | — | Short status summary for a submitted job. |
| `codex_result` | — | Full job record: result text + stdout/stderr tails. |
| `codex_cancel` | — | Cancel a running/queued job. |

Because it's registered as an MCP server, these show up as native tools in a Claude Code session — Claude decides when to call them.

## 2. The dispatcher — routing and job lifecycle

`api_helpers/codex_fleet.py` defines the `CodexFleet` class: a pure-HTTP client (no third-party deps) that any Python script, Workflow, or cron job can `import` directly, and which the MCP server wraps.

Responsibilities:
- **Config load** from `codex-fleet.json` — the list of worker boxes, default mode, poll interval, default timeout.
- **Health + routing** — `health()` reports every box; `_pick()` chooses the **least-loaded healthy** box (most available slots, then fewest queued), skipping any box that isn't logged in.
- **Job lifecycle** — `submit()` → `status()` → `wait()` (polls to a terminal state) → `run()` (submit + wait in one call).
- **Fan-out** — `run_many(tasks)` spreads a list of tasks across the fleet concurrently, bounded by a semaphore, and returns results aligned to the input list.
- **Cross-check** — `review(artifact_path, …)` loads the adversarial reviewer spine, appends the artifact, and runs it on the top tier. This is the feedback path — see [04-cross-check.md](04-cross-check.md).

Terminal job states: `done`, `error`, `timeout`, `canceled`.

## 3. The worker — the box that actually runs Codex

`codex-fleet/worker/worker.py` is a **zero-dependency stdlib HTTP job runner** that wraps the `codex exec` CLI. One worker box:

- Listens on `127.0.0.1:8787`, authenticates requests with a shared fleet token.
- Maintains a job **queue** and a per-job **workspace** directory.
- Runs `codex exec` as a subprocess, captures stdout/stderr and the final message.
- Enforces `FLEET_MAX_CONCURRENCY=1` — behaves like a single human user against the subscription.
- Supports the four sandbox modes (`read-only`, `workspace-write`, `full-auto`, `danger`).

Runs as a supervised **launchd service** so it's always up and auto-respawns on crash (setup in [02-setup.md](02-setup.md)).

### HTTP surface (worker)

| Method + path | Does |
|---|---|
| `GET /health` | Load, available slots, queued count, codex version, whether the box is logged in. |
| `POST /jobs` | Enqueue a job: `{task, mode, model?, reasoning_effort?, timeout?, workspace?}`. Returns `{job_id, status}`. |
| `GET /jobs/{id}` | Full job record. |
| `POST /jobs/{id}/cancel` | Cancel it. |
| `GET /jobs` | List jobs. |

## 4. The Codex CLI — the model itself

The actual model call is `codex exec`, authenticated with a **Codex/ChatGPT subscription** (not an API key), running under an **isolated home directory** so it doesn't share state with any other tool that uses the default `~/.codex`. Model selection, tiers, and sandbox modes are covered in [03-usage.md](03-usage.md).

## Why this shape

- **Small, composable, standard-library.** The MCP server, dispatcher, and worker each do one thing and have no external dependencies — nothing to break on a version bump.
- **A worker box maps to a subscription.** Scaling is "add another box with another account"; the dispatcher load-balances automatically.
- **The consumer and the worker are co-located.** Running the worker on the same machine as Claude Code keeps latency low and avoids authenticating a personal subscription from a datacenter IP (a ban risk with no upside).
