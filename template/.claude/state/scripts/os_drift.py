#!/usr/bin/env python3
"""os_drift.py: do the live docs still describe the workspace that actually exists?

Usage: python3 .claude/state/scripts/os_drift.py [--json] [--ci] [--max N]
READ-ONLY, no network. Run by /lint, the weekly health run and CI.

Config, both in .claude/state/scripts/:
  drift_terms.json        synced from startup-os: which docs are "live", terms no startup should use
  drift_terms.local.json  yours: extra live docs, your retired terms, paths to ignore
List keys of the two files are joined.

Checks:
  counts   stated counts ("9 specialists", "8 hook scripts", "7 state pages") vs reality
  paths    repo paths cited in live docs (backticks + markdown links) that do not exist
  retired  retired terms still in live docs
  config   hard errors: invalid agent model/effort, registered hook script missing (health_check)
--ci exits 1 only on `config` errors; every other finding is a warning (exit 0).
Why: rules and counts drift across docs unless something compares them with the files.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
HERE = Path(__file__).resolve().parent
TOP_DIRS = ("wiki/", "work/", "raw/", ".claude/", "archive/", "tasks/", "os/")
PLACEHOLDER = re.compile(r"[<>{}*?$]|YYYY|NNN|\.\.\.|…|<slug>|\bslug\b|\bX+\b")
BACKTICK = re.compile(r"`([^`\s]+)`")
MDLINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
COUNT_PATTERNS = [
    ("specialists", re.compile(r"\b(\d+) specialists?(?: subagents| agents)?\b(?! skill| dispatch| domain)", re.I)),
    ("hook scripts", re.compile(r"\b(\d+) hook scripts\b", re.I)),
    ("state pages", re.compile(r"\b(\d+) (?:`wiki/states/\*\.md` pages|state pages)\b", re.I)),
]


def load_config():
    cfg = json.loads((HERE / "drift_terms.json").read_text(encoding="utf-8"))
    local = HERE / "drift_terms.local.json"
    if local.exists():
        for key, value in json.loads(local.read_text(encoding="utf-8")).items():
            if isinstance(value, list):
                cfg[key] = cfg.get(key, []) + value
    return cfg


def expand(pattern):
    m = re.search(r"\{([^}]+)\}", pattern)
    if m:
        out = []
        for alt in m.group(1).split(","):
            out += expand(pattern[:m.start()] + alt + pattern[m.end():])
        return out
    return sorted(REPO.glob(pattern)) if any(c in pattern for c in "*?[") else [REPO / pattern]


def live_docs(cfg):
    files = []
    for pat in cfg.get("live_docs", []):
        files += [p for p in expand(pat) if p.is_file()]
    return sorted(set(files))


def registered_hooks():
    try:
        s = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    out = set()
    for groups in (s.get("hooks") or {}).values():
        for g in groups or []:
            for h in g.get("hooks") or []:
                out.update(re.findall(r"\.claude/hooks/([\w.-]+\.py)", h.get("command", "")))
    return out


def reality():
    agents = [p.name for p in (REPO / ".claude/agents").glob("*.md")]
    # The docs count the specialists of the OS. A startup's own ones are named local-*.md.
    return {"specialists": {len(agents), len([a for a in agents if not a.startswith("local-")])},
            "hook scripts": {len(registered_hooks())},
            "state pages": {len(list((REPO / "wiki/states").glob("*.md")))}}


def strip_code_blocks(text):
    return re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def check_counts(files):
    real, out = reality(), []
    for f in files:
        text = strip_code_blocks(f.read_text(encoding="utf-8", errors="replace"))
        for ln, line in enumerate(text.split("\n"), 1):
            if any(w in line.lower() for w in HISTORY):
                continue
            for name, rx in COUNT_PATTERNS:
                for m in rx.finditer(line):
                    n = int(m.group(1))
                    if n not in real[name]:
                        out.append(f"{f.relative_to(REPO).as_posix()}:{ln} says {n} {name}, reality {sorted(real[name])}")
    return out


def candidate_paths(f, text):
    for m in BACKTICK.finditer(text):
        yield m.group(1), "root"
    for m in MDLINK.finditer(text):
        yield m.group(1), "rel"


IGNORE = set()
HISTORY = ()


def check_paths(files):
    out = []
    dev = os_config.dev_repo(os_config.load(REPO)[0])
    dev_name = dev["name"] + "/" if dev else None
    for f in files:
        text = strip_code_blocks(f.read_text(encoding="utf-8", errors="replace"))
        text = "\n".join(l for l in text.split("\n") if not any(w in l.lower() for w in HISTORY))
        seen = set()
        for raw, kind in candidate_paths(f, text):
            p = re.sub(r":\d+$", "", raw.strip().rstrip(".,;:)")).replace("%20", " ")
            if (p.startswith(("http", "mailto:")) or (dev_name and p.startswith(dev_name)) or PLACEHOLDER.search(p) or "|" in p
                    or p in seen or p in IGNORE):
                continue
            seen.add(p)
            if kind == "root":
                if not p.startswith(TOP_DIRS):
                    continue
                target = REPO / p
            else:
                target = (f.parent / p).resolve()
                try:
                    target.relative_to(REPO.resolve())
                except ValueError:
                    continue
            if not target.exists():
                out.append(f"{f.relative_to(REPO).as_posix()}: dead path {p}")
    return out


def check_retired(files, cfg):
    out = []
    for item in cfg.get("retired", []):
        rx = re.compile(item["term"])
        allow = set(item.get("allow", []))
        for f in files:
            r = f.relative_to(REPO).as_posix()
            if r in allow or r.startswith(".claude/state/scripts/drift_terms."):
                continue
            for ln, line in enumerate(f.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
                low = line.lower()
                if rx.search(line) and not any(w in low for w in HISTORY):
                    out.append(f"{r}:{ln} retired term /{item['term']}/ ({item['why']})")
    return out


def check_config():
    spec = importlib.util.spec_from_file_location("health_check_for_drift", HERE / "health_check.py")
    hc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hc)
    hc.REPO = REPO
    out = []
    for name, fn in (("hooks", hc.check_hooks), ("agents", hc.check_agents)):
        status, detail = fn()
        if status == "fail":
            out.append(f"{name}: {detail}")
    return out


def collect():
    global IGNORE, HISTORY
    cfg = load_config()
    IGNORE = set(cfg.get("ignore_paths", [])) | set(cfg.get("planned_outputs", []))
    HISTORY = tuple(cfg.get("history_words", []))
    files = live_docs(cfg)
    return {"config": check_config(), "counts": check_counts(files),
            "retired": check_retired(files, cfg), "paths": check_paths(files), "files": len(files)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ci", action="store_true")
    ap.add_argument("--max", type=int, default=12)
    a = ap.parse_args(argv)
    res = collect()
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        print(f"os_drift: {res['files']} live docs — config {len(res['config'])}, counts {len(res['counts'])}, "
              f"retired {len(res['retired'])}, dead paths {len(res['paths'])}")
        for k in ("config", "counts", "retired", "paths"):
            for line in res[k][:a.max]:
                print(f"  [{k}] {line}")
            if len(res[k]) > a.max:
                print(f"  [{k}] … {len(res[k]) - a.max} more (--json)")
    return 1 if (a.ci and res["config"]) else 0


if __name__ == "__main__":
    sys.exit(main())
