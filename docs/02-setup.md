# Setup

How Codex is installed, isolated, kept running, and registered into Claude Code. Paths use `~` for the home directory.

## 1. Install the Codex CLI

Install the OpenAI Codex CLI (Homebrew on macOS puts it at `/opt/homebrew/bin/codex`). Verify:

```bash
codex --version    # e.g. 0.141.0
```

## 2. Isolate the Codex home

This is the one non-obvious step. Codex reads its auth and config from `CODEX_HOME` (default `~/.codex`). If anything else on the machine already uses `~/.codex`, point Codex at a **dedicated** directory so the two don't stomp on each other:

```bash
export CODEX_HOME="$HOME/.codex-openai"
```

Everything below assumes `CODEX_HOME=~/.codex-openai`. Set it in the worker's environment file so the service always uses it.

## 3. Log in with a subscription

Authenticate the CLI against a **Codex/ChatGPT subscription** (deliberately, over an API key — the subscription runs in parallel to your Claude usage). Run the interactive login against the isolated home:

```bash
CODEX_HOME="$HOME/.codex-openai" codex login
CODEX_HOME="$HOME/.codex-openai" codex   # whoami-style check that it's authed
```

One subscription account per worker box. Keep concurrency at 1 per box (below) so each box behaves like a single human user.

## 4. Worker environment file

Create `~/.codex-openai/fleet.env` (mode `0600`) with the worker's settings and the shared token:

```bash
CODEX_HOME=$HOME/.codex-openai
FLEET_PORT=8787
FLEET_TOKEN=<a long random string>       # must match codex-fleet.json
FLEET_MAX_CONCURRENCY=1                   # ban-avoidance: one job at a time per box
```

## 5. Run the worker as a supervised service (launchd)

The worker must never be a bare `nohup` process — if it dies, nothing restarts it and Codex silently goes "down." Run it under **launchd** with `RunAtLoad` + `KeepAlive` so it starts on login and respawns on crash.

`~/Library/LaunchAgents/com.<you>.codex-fleet.plist` execs a small foreground wrapper that sources `fleet.env`, puts `/opt/homebrew/bin` on `PATH`, and `exec`s `worker.py`. Logs go to `~/Library/Logs/codex-fleet/`.

A `fleetctl.sh` helper drives launchd (never hand-start with `nohup` — it would fight the service for port 8787):

```bash
./fleetctl.sh start      # bootstrap + start the service
./fleetctl.sh stop       # bootout (stays down until start)
./fleetctl.sh restart    # kickstart -k (kill + respawn)
./fleetctl.sh status     # launchd state + /health
./fleetctl.sh logs       # tail the worker log
./fleetctl.sh login      # codex login against the isolated CODEX_HOME
./fleetctl.sh health     # dispatcher view of the whole fleet
./fleetctl.sh run "..."  # offload a task and print the result
```

> **Don't host the worker on a cloud PaaS.** A persistent server is required (rules out serverless), and authenticating a personal subscription from a datacenter IP is a ban risk with zero benefit — the consumer (Claude Code) is on the same Mac, so co-locate the worker there.

## 6. Fleet config

Drop `~/.claude/codex-fleet.json` describing the fleet (copy [`examples/codex-fleet.example.json`](../examples/codex-fleet.example.json)):

```json
{
  "default_mode": "full-auto",
  "poll_interval": 6,
  "default_timeout": 1800,
  "servers": [
    { "name": "local-mac", "url": "http://127.0.0.1:8787", "token": "<same as FLEET_TOKEN>" }
  ]
}
```

To scale, add more `servers` entries (each its own box + subscription); the dispatcher load-balances across them.

## 7. Register the MCP server in Claude Code

Add the `codex-fleet` MCP server to Claude Code's config (`~/.claude.json`) so the tools appear in-session. It's a stdio server — just Python running `server.py`:

```jsonc
// in ~/.claude.json, under "mcpServers"
"codex-fleet": {
  "type": "stdio",
  "command": "/opt/homebrew/bin/python3",
  "args": ["~/.claude/mcp-servers/codex-fleet/server.py"],
  "env": {}
}
```

Reload the Claude Code window so the server loads. `codex_servers`, `codex_run`, `codex_submit`, `codex_status`, `codex_result`, and `codex_cancel` are now callable in-session.

## 8. Verify end to end

```bash
# worker is up and authed
./fleetctl.sh status

# dispatcher can reach it and route a job
python3 ~/.claude/api_helpers/codex_fleet.py health
python3 ~/.claude/api_helpers/codex_fleet.py run "Reply with exactly: OK"
```

Then, in a Claude Code session, `codex_servers` should list the box as healthy and logged in.

## Gotchas worth knowing

- **`codex exec` hangs if it can read stdin.** The worker runs it with `stdin=DEVNULL`.
- **`--full-auto` is deprecated.** Use `-s workspace-write` for the no-network write mode.
- **Stale MCP bridge processes.** One `server.py` process spawns per Claude session and isn't always reaped — harmless, and distinct from the single worker on 8787.
- **A logged-out box is useless.** The dispatcher's router skips any box whose `/health` reports it isn't authed.
