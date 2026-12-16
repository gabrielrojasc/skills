#!/usr/bin/env python3
"""List subagent labels and roles from a Claude Code or Codex pr-review run."""

import argparse
import json
import os
from pathlib import Path


def role_of(label):
    text = label.lower()
    if "progress" in text:
        return "progress"
    if "verif" in text:
        return "verifier"
    if "spec" in text:
        return "spec"
    if any(word in text for word in ("review", "standards", "risk", "approach")):
        return "reviewer"
    return "other"


def claude_spawns(trace):
    for line in trace.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in ("Agent", "Task"):
                yield (block.get("input") or {}).get("description") or ""


def codex_spawns(thread_id, sessions):
    if not sessions.is_dir():
        raise SystemExit(f"missing Codex sessions directory: {sessions}")
    parents = {}
    labels = {}
    for path in sessions.rglob("rollout-*.jsonl"):
        with path.open(encoding="utf-8") as fh:
            header = fh.readline()
        if not header.strip():
            continue
        meta = json.loads(header).get("payload", {})
        if meta.get("parent_thread_id"):
            parents[meta["id"]] = meta["parent_thread_id"]
            labels[meta["id"]] = meta.get("agent_path")
    # Walk descendants of the run's thread so nested delegation is included.
    family, frontier = set(), {thread_id}
    while frontier:
        children = {sid for sid, parent in parents.items() if parent in frontier} - family
        family |= children
        frontier = children
    # Codex's own approval reviewers ("guardian") aren't pr-review roles.
    for sid in sorted(family):
        if label := labels[sid]:
            yield label


def codex_thread(trace):
    for line in trace.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("type") == "thread.started" and event.get("thread_id"):
            return event["thread_id"]
    raise SystemExit("no thread.started event in the Codex trace")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=["claude", "codex"])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("trace", type=Path, nargs="?", help="headless run trace")
    source.add_argument("--thread", help="Codex parent thread ID instead of a trace")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser.add_argument("--sessions", type=Path, default=home / "sessions")
    args = parser.parse_args()
    if args.tool == "claude":
        if args.thread:
            parser.error("--thread requires codex")
        labels = claude_spawns(args.trace)
    else:
        labels = codex_spawns(args.thread or codex_thread(args.trace), args.sessions)
    print(json.dumps([{"label": label, "role": role_of(label)} for label in labels], indent=2))


if __name__ == "__main__":
    main()
