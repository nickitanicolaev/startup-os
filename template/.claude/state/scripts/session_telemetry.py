#!/usr/bin/env python3
"""session_telemetry.py: real numbers for one session: tokens by model, chat length, subagents.

Usage: python3 .claude/state/scripts/session_telemetry.py [--transcript PATH] [--yaml | --json]
READ-ONLY, no network. Run by the /goodbye helper, which pastes the --yaml block into the
session YAML.

Transcript: --transcript, else every ~/.claude/projects/*/<CLAUDE_CODE_SESSION_ID>.jsonl (a cloud
session resumed from another folder writes a second file under a second project slug),
else the newest *.jsonl in ~/.claude/projects/<repo path with / → ->/.
Counts (assistant messages de-duplicated by message id):
  tokens            input / output / cache_read / cache_write per model
  assistant_turns   assistant messages that carry text
  assistant_words   median and p90 words per text-bearing assistant message (the writing-system KPI;
                    target: median ≤60, AGENTS.md Length budgets)
  subagent_launches Agent tool calls; subagent tokens + result words from the Jev router log
  duration_min      first → last transcript timestamp
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
from pathlib import Path

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])


def default_transcripts():
    """All transcript files of the running session, oldest first; else the repo's newest one."""
    projects = Path.home() / ".claude/projects"
    sid = re.sub(r"[^A-Za-z0-9_-]", "", os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
    if sid:
        files = sorted(projects.glob(f"*/{sid}.jsonl"), key=lambda p: p.stat().st_mtime)
        if files:
            return files
    proj = projects / str(REPO.resolve()).replace("/", "-")
    files = sorted(proj.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:1]


def parse_ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def _lines(paths):
    for path in paths:
        yield from Path(path).read_text(encoding="utf-8", errors="replace").splitlines()


def summarize(paths):
    """paths: one transcript path or a list of them (parts of one session; messages de-duplicated by id)."""
    if isinstance(paths, (str, Path)):
        paths = [paths]
    msgs, words_by_id, ts, agent_calls, session_id = {}, {}, [], 0, None
    seen_tool_ids, seen_uuids = set(), set()
    for line in _lines(paths):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        u = r.get("uuid") if isinstance(r, dict) else None
        if u:  # a resumed session can copy records into its second transcript file
            if u in seen_uuids:
                continue
            seen_uuids.add(u)
        t = parse_ts(r.get("timestamp"))
        if t:
            ts.append(t)
        session_id = session_id or r.get("sessionId")
        if r.get("type") != "assistant" or r.get("isSidechain"):
            continue
        m = r.get("message") or {}
        mid = m.get("id") or r.get("uuid")
        if m.get("usage"):
            msgs[mid] = (m.get("model") or "unknown", m["usage"])
        for c in m.get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "text" and isinstance(c.get("text"), str):
                words_by_id[mid] = words_by_id.get(mid, 0) + len(c["text"].split())
            elif c.get("type") == "tool_use" and c.get("name") == "Agent":
                tid = c.get("id")
                if tid is None or tid not in seen_tool_ids:  # the same call can appear in both files
                    seen_tool_ids.add(tid)
                    agent_calls += 1
    tokens = {}
    for model, u in msgs.values():
        t = tokens.setdefault(model, {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0})
        t["input"] += int(u.get("input_tokens") or 0)
        t["output"] += int(u.get("output_tokens") or 0)
        t["cache_read"] += int(u.get("cache_read_input_tokens") or 0)
        t["cache_write"] += int(u.get("cache_creation_input_tokens") or 0)
    words = sorted(w for w in words_by_id.values() if w > 0)
    p90 = words[min(len(words) - 1, int(round(0.9 * (len(words) - 1))))] if words else 0
    out = {
        "session_id": session_id,
        "duration_min": round((max(ts) - min(ts)).total_seconds() / 60) if len(ts) > 1 else None,
        "tokens": tokens,
        "assistant_turns": len(words),
        "assistant_words_median": round(statistics.median(words)) if words else 0,
        "assistant_words_p90": p90,
        "subagent_launches": agent_calls,
    }
    out.update(router_stats(session_id))
    return out


def router_stats(session_id):
    if not session_id:
        return {}
    rows = []
    for f in (REPO / ".claude/state/jev-router/log").glob(f"*_{session_id}.jsonl"):
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    post = [r for r in rows if r.get("event") == "post"]
    if not post:
        return {}
    rw = [r["result_words"] for r in post if isinstance(r.get("result_words"), int)]
    return {"subagent_tokens": sum(r.get("total_tokens") or 0 for r in post),
            "subagent_result_words_median": round(statistics.median(rw)) if rw else None,
            "subagent_models": sorted({r.get("resolved_model") for r in post if r.get("resolved_model")})}


def to_yaml(d, indent=2):
    pad = " " * indent
    lines = [f"{pad}telemetry:"]
    for k, v in d.items():
        if k == "tokens":
            lines.append(f"{pad}  tokens:")
            for model, t in v.items():
                counts = ", ".join(f"{n}: {t[n]}" for n in ("input", "output", "cache_read", "cache_write"))
                lines.append(f"{pad}    {model}: " + "{" + counts + "}")
        elif isinstance(v, list):
            lines.append(f"{pad}  {k}: [{', '.join(v)}]")
        else:
            lines.append(f"{pad}  {k}: {'null' if v is None else v}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--transcript")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--yaml", action="store_true")
    g.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    paths = [Path(a.transcript)] if a.transcript else default_transcripts()
    paths = [p for p in paths if p and p.exists()]
    if not paths:
        print("  telemetry: null  # no transcript found" if a.yaml else "session_telemetry: no transcript found")
        return 0
    d = summarize(paths)
    d["transcript_files"] = len(paths)
    if a.yaml:
        print(to_yaml(d))
    elif a.json:
        print(json.dumps(d, indent=1))
    else:
        tot = {k: sum(t[k] for t in d["tokens"].values()) for k in ("input", "output", "cache_read", "cache_write")}
        print(f"session {d['session_id']}: {d['duration_min']} min, {d['assistant_turns']} assistant turns, "
              f"words/turn median {d['assistant_words_median']} (p90 {d['assistant_words_p90']}), "
              f"output {tot['output']:,} tok, cache read {tot['cache_read']:,}, "
              f"{d['subagent_launches']} subagent launches")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"  telemetry: null  # session_telemetry error: {e}")
        sys.exit(0)
