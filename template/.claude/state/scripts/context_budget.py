#!/usr/bin/env python3
"""context_budget.py — what the workspace loads into model context, plus the Jev router's track record.

Usage: python3 .claude/state/scripts/context_budget.py [--json] [--learn] [--outputs] [--since YYYY-MM-DD]
READ-ONLY, no network, no model calls. Tokens are estimated as bytes/4 (an approximation; run
`/context` in a fresh session for exact numbers). Output stays short so measuring costs almost nothing.

Sections:
  every turn   CLAUDE.md and what it imports, skill listing (skips disable-model-invocation skills and
               honours settings skillOverrides), agent listing
  per session  wiki/CLAUDE.md + wiki/AGENTS.md (auto-injected on the first wiki/ read), /hello
               main-thread reads, /goodbye body
  per launch   each specialist brief (+ its shared protocol file, if present)
  router       launches by path and model, Fable count, errors, redos, Jev tokens, latency,
               subagent tokens by resolved model (from .claude/state/jev-router/log/*.jsonl)
  --learn      resolved models of agent types the router left alone (to learn built-in defaults)
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
STATE_PAGES = ["current-sprint", "pending-decisions", "active-blockers", "hot-signals", "active-tasks", "commitments"]


def size(p):
    try:
        return (REPO / p).stat().st_size
    except OSError:
        return 0


def tok(b):
    return round(b / 4)


def frontmatter(text):
    """Parse simple YAML frontmatter incl. block scalars (> and |). Returns dict of str."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    out, key, block = {}, None, []
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            if key and block:
                out[key] = " ".join(block).strip()
            key, val = m.group(1), m.group(2).strip()
            if val in (">", "|", ">-", "|-", ">+", "|+"):
                block = []
            else:
                out[key], key, block = val.strip("\"'"), None, []
        elif key is not None:
            block.append(line.strip())
    if key and block:
        out[key] = " ".join(block).strip()
    return out


def skill_overrides():
    try:
        return json.loads((REPO / ".claude/settings.json").read_text()).get("skillOverrides", {}) or {}
    except (OSError, ValueError):
        return {}


def every_turn():
    over = skill_overrides()
    listed, hidden, name_only, chars = 0, 0, 0, 0
    for d in sorted((REPO / ".claude/skills").glob("*")):
        f = d / "SKILL.md"  # exact case: Linux does not load skill.md
        if not f.is_file():
            continue
        fm = frontmatter(f.read_text(encoding="utf-8", errors="replace"))
        name = fm.get("name") or d.name
        mode = over.get(name) or over.get(d.name)
        if fm.get("disable-model-invocation", "").lower() == "true" or mode in ("off", "user-invocable-only"):
            hidden += 1
            continue
        listed += 1
        if mode == "name-only":
            name_only += 1
            chars += len(name)
        else:
            chars += len(name) + len(fm.get("description", "")) + len(fm.get("when_to_use", ""))
    agent_chars = sum(len(frontmatter(f.read_text(encoding="utf-8")).get("description", ""))
                      for f in sorted((REPO / ".claude/agents").glob("*.md")) if not f.name.startswith("_"))
    core = sum(size(f) for f in ("CLAUDE.md", "AGENTS.md", "COMPANY.md", ".claude/os.config.json"))
    return {"core_bytes": core, "skills_listed": listed, "skills_hidden": hidden, "skills_name_only": name_only,
            "skill_listing_chars": chars, "agent_listing_chars": agent_chars,
            "tokens": tok(core) + tok(chars) + tok(agent_chars)}


def current_state_bytes(page):
    """Bytes of a state page's '## Current state' section (what /hello Step 2 reads)."""
    try:
        text = (REPO / f"wiki/states/{page}.md").read_text(encoding="utf-8")
    except OSError:
        return 0
    m = re.search(r"^## Current state\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return len(m.group(1).encode("utf-8")) if m else len(text.encode("utf-8"))


def per_session():
    wiki = size("wiki/CLAUDE.md") + size("wiki/AGENTS.md")
    hello_text = (REPO / ".claude/skills/hello/SKILL.md").read_text(encoding="utf-8", errors="replace") if size(".claude/skills/hello/SKILL.md") else ""
    current_only = "## Current state" in hello_text and "awk" in hello_text  # Step 2 reads Current-state sections only
    hello_parts = {"skill": size(".claude/skills/hello/SKILL.md"),
                   "state_pages": sum(current_state_bytes(p) if current_only else size(f"wiki/states/{p}.md") for p in STATE_PAGES),
                   "memory": 0 if "refresh-prompt.md" in hello_text else size(".claude/state/memory/MEMORY.md"),
                   "sessions_readme": 0 if "sessions/README.md" not in hello_text else size(".claude/state/sessions/README.md")}
    goodbye = size(".claude/skills/goodbye/SKILL.md")
    return {"wiki_autoload_bytes": wiki, "hello_main_bytes": sum(hello_parts.values()), "hello_parts": hello_parts,
            "goodbye_bytes": goodbye, "goodbye_helper_bytes": size(".claude/skills/goodbye/helper.md"),
            "tokens": tok(wiki + sum(hello_parts.values()) + goodbye)}


def per_launch():
    shared = 0  # no shared protocol: briefs are self-contained
    briefs = {f.stem: f.stat().st_size + shared for f in sorted((REPO / ".claude/agents").glob("*.md"))
              if not f.name.startswith("_")}
    return {"briefs_bytes": briefs, "avg_tokens": tok(sum(briefs.values()) / max(1, len(briefs)))}


def router(since=None):
    rows = []
    for f in sorted((REPO / ".claude/state/jev-router/log").glob("*.jsonl")):
        if since and f.name[:10] < since:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    pre = [r for r in rows if r.get("event") == "pre"]
    post = {r.get("tool_use_id"): r for r in rows if r.get("event") == "post"}
    paths, models, errors, by_cfg = {}, {}, {}, {}
    lat, jev_tokens, redo, fable, sub_tok, linked, malformed = [], 0, 0, 0, {}, 0, 0
    for r in pre:
        paths[r.get("path")] = paths.get(r.get("path"), 0) + 1
        # Rows carry cfg_hash; rows without one are grouped as "v1" so reviews compare like with like.
        c = by_cfg.setdefault(r.get("cfg_hash") or "v1", {"launches": 0, "scored": 0, "routed": {}})
        c["launches"] += 1
        if (r.get("jev") or {}).get("called") and not (r.get("jev") or {}).get("error"):
            c["scored"] += 1
        if r.get("path") in ("routed", "pinned"):
            m = r.get("final_model") or "default"
            c["routed"][m] = c["routed"].get(m, 0) + 1
        linked += 1 if r.get("redo_of") else 0
        malformed += 1 if r.get("has_routing_line") and r.get("routing_fields") not in (None, 4) else 0
        j = r.get("jev") or {}
        if j.get("error"):
            errors[j["error"]] = errors.get(j["error"], 0) + 1
        if j.get("latency_ms") is not None:
            lat.append(j["latency_ms"])
        jev_tokens += j.get("input_tokens") or 0
        redo += 1 if r.get("redo") else 0
        if r.get("path") == "routed":
            m = r.get("final_model") or "default"
            models[m] = models.get(m, 0) + 1
            fable += 1 if r.get("requested_model") == "fable" else 0
    for p in post.values():
        m = p.get("resolved_model") or "unknown"
        if isinstance(p.get("total_tokens"), (int, float)):
            sub_tok.setdefault(m, []).append(p["total_tokens"])
    lat.sort()
    pct = lambda q: lat[min(len(lat) - 1, int(q * len(lat)))] if lat else None
    return {"launches": len(pre), "sessions": len({r.get("session_id") for r in pre}), "paths": paths,
            "routed_models": models, "fable": fable, "errors": errors, "redos": redo, "redos_linked": linked,
            "malformed_routing_lines": malformed, "by_config": by_cfg, "jev_input_tokens": jev_tokens,
            "latency_p50_ms": pct(0.5), "latency_p95_ms": pct(0.95),
            "subagent_tokens_by_model": {m: {"n": len(v), "avg": round(sum(v) / len(v))} for m, v in sub_tok.items()}}


def learn():
    rows = []
    for f in (REPO / ".claude/state/jev-router/log").glob("*.jsonl"):
        rows += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    post = {r.get("tool_use_id"): r.get("resolved_model") for r in rows if r.get("event") == "post"}
    seen = {}
    for r in rows:
        if r.get("event") == "pre" and r.get("path") in ("observe", "fallback", "disabled", "plan_skip") or (
                r.get("event") == "pre" and r.get("path") == "routed" and not r.get("requested_model")):
            m = post.get(r.get("tool_use_id"))
            if m:
                seen.setdefault(r.get("agent_type"), {}).setdefault(m, 0)
                seen[r.get("agent_type")][m] += 1
    return seen


def outputs():
    """Writing-system KPI: assistant words per turn, from session YAML telemetry blocks."""
    rows = []
    for f in sorted((REPO / ".claude/state/sessions").glob("*.yaml")):
        t = f.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"assistant_words_median:\s*(\d+)", t)
        if m:
            o = re.findall(r"output:\s*(\d+)", t)
            rows.append({"session": f.stem, "words_median": int(m.group(1)),
                         "output_tokens": sum(int(x) for x in o) if o else None})
    med = sorted(r["words_median"] for r in rows)
    return {"sessions": rows[-10:], "sessions_with_telemetry": len(rows),
            "median_of_medians": med[len(med) // 2] if med else None, "target_words_median": 60}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--outputs", action="store_true", help="chat words per turn from session telemetry")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--learn", action="store_true")
    ap.add_argument("--since")
    a = ap.parse_args(argv)
    if a.learn:
        print(json.dumps(learn(), indent=2))
        return 0
    if a.outputs:
        o = outputs()
        if a.json:
            print(json.dumps(o, indent=2))
            return 0
        print(f"# Chat output (target: median <= {o['target_words_median']} words per assistant turn)")
        print(f"sessions with telemetry: {o['sessions_with_telemetry']}; median of medians: {o['median_of_medians']}")
        for r in o["sessions"]:
            print(f"  {r['session']}: {r['words_median']} words/turn, output {r['output_tokens']} tok")
        print("current session: python3 .claude/state/scripts/session_telemetry.py")
        return 0
    rep = {"every_turn": every_turn(), "per_session": per_session(), "per_launch": per_launch(), "router": router(a.since)}
    if a.json:
        print(json.dumps(rep, indent=2))
        return 0
    et, ps, pl, rt = rep["every_turn"], rep["per_session"], rep["per_launch"], rep["router"]
    print("# Context budget (tokens ≈ bytes/4)")
    print(f"- every turn: ~{et['tokens']:,} tok — core {tok(et['core_bytes']):,}, skills {tok(et['skill_listing_chars']):,} "
          f"({et['skills_listed']} listed, {et['skills_name_only']} name-only, {et['skills_hidden']} hidden), agents {tok(et['agent_listing_chars']):,}")
    hp = ps["hello_parts"]
    print(f"- per session: ~{ps['tokens']:,} tok — wiki auto-load {tok(ps['wiki_autoload_bytes']):,}, /hello main {tok(ps['hello_main_bytes']):,} "
          f"(skill {tok(hp['skill']):,}, states {tok(hp['state_pages']):,}, memory {tok(hp['memory']):,}), /goodbye {tok(ps['goodbye_bytes']):,}"
          + (f" + helper {tok(ps['goodbye_helper_bytes']):,}" if ps["goodbye_helper_bytes"] else ""))
    big = sorted(pl["briefs_bytes"].items(), key=lambda x: -x[1])[:3]
    print(f"- per specialist launch: avg ~{pl['avg_tokens']:,} tok (largest: " + ", ".join(f"{k} {tok(v):,}" for k, v in big) + ")")
    if rt["launches"]:
        print(f"- router: {rt['launches']} launches / {rt['sessions']} sessions; paths {rt['paths']}; routed {rt['routed_models']}; "
              f"fable {rt['fable']}; redos {rt['redos']}; errors {rt['errors'] or 'none'}")
        print(f"- jev: {rt['jev_input_tokens']:,} input tok total; latency p50 {rt['latency_p50_ms']} ms, p95 {rt['latency_p95_ms']} ms; "
              f"subagent tokens by model {rt['subagent_tokens_by_model'] or 'n/a'}")
    else:
        print("- router: no launches logged yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
