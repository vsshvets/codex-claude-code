#!/usr/bin/env python3
"""
Cross-check example
===================
Minimal, self-contained illustration of the feedback workflow: hand a finished
artifact to Codex's top model for an adversarial review, then let the orchestrator
adjudicate the findings.

This mirrors the real `CodexFleet.review()` path. It assumes:
  - a worker box is running and logged in (see docs/02-setup.md)
  - ~/.claude/api_helpers/codex_fleet.py is importable
  - the artifact is already SCRUBBED of secrets / PII / identifiers (guardrail G1)

Run:
    python3 cross_check_example.py /abs/path/to/artifact.md
"""

import json
import os
import sys

# Point at wherever the dispatcher lives on your machine.
sys.path.insert(0, os.path.expanduser("~/.claude/api_helpers"))

from codex_fleet import CodexFleet, FleetError  # noqa: E402


def cross_check(artifact_path: str) -> dict:
    fleet = CodexFleet()

    # 0) Sanity: is any box actually up and authed?
    health = fleet.health()
    if not any(h.get("ok") and h.get("health", {}).get("authed") for h in health):
        raise SystemExit("No healthy, logged-in worker in the fleet. See docs/02-setup.md.")

    # 1) Top-tier, read-only review. review() injects the reviewer spine and
    #    appends the artifact for you.
    rec = fleet.review(
        artifact_path=artifact_path,
        workspace=os.path.dirname(os.path.abspath(artifact_path)),
        model="gpt-5.5",           # top tier — a reviewer is always top tier (G4)
        mode="read-only",          # a reviewer needs no writes
        reasoning_effort="xhigh",  # max depth
        rubric_extra="",           # optional task-specific focus
    )

    if rec.get("status") != "done":
        raise SystemExit(f"Review did not complete: {rec.get('status')}\n{rec.get('stderr_tail')}")

    # 2) The critic returns findings JSON (per the reviewer spine). Parse them.
    raw = rec["result"]
    try:
        findings = json.loads(raw)
    except json.JSONDecodeError:
        # Models sometimes wrap JSON in prose; hand the raw text to the adjudicator.
        findings = {"unparsed": raw}
    return findings


def adjudicate(findings) -> None:
    """
    In the real system the ORCHESTRATOR (Claude) adjudicates in-conversation:
    reconcile each finding against the goal, apply surgical fixes for majors,
    escalate disputed blockers, run one meta-check pass, emit a 5-line verdict.
    Here we just print them so a human can see what came back.
    """
    print(json.dumps(findings, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    try:
        adjudicate(cross_check(sys.argv[1]))
    except FleetError as e:
        raise SystemExit(f"Fleet error: {e}")
