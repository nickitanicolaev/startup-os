#!/usr/bin/env python3
"""health_check.py: is every dependency of this workspace actually working right now?

Usage: python3 .claude/state/scripts/health_check.py [--json] [--no-network]
Runs in /hello Step 0 (with the digest), in the weekly health run, and on demand. Read-only;
the only network calls are one `git ls-remote` and, with
the Plane tracker, one read of its states (both skipped with --no-network). Always exits 0.
The last line is the verdict:
  OS: OK | OS: DEGRADED (<failing checks>)

Checks (status ok | warn | fail | off):
  config     .claude/os.config.json exists and is valid
  hooks      every hook script registered in .claude/settings.json exists and compiles
  hooks-live the hooks actually loaded in THIS Claude Code session: the SessionStart heartbeat
             (.claude/state/hooks_heartbeat.json) or a router log row has this session's id.
             A session that runs from outside this repo never reads .claude/settings.json, so
             every guard is off.
  agents     every .claude/agents/*.md has a valid model + effort
  tracker    the task tracker; `off` when tasks live in this repo (tasks/) and nothing external
             is needed; fails on a duplicate or malformed task file. Plane: the key works and every
             status has a state. Linear, GitHub: writes that the agent never confirmed.
  dev-repo   the dev repo's checkout is found and its branch is readable; `off` when none is set
  router     Jev router: `off` unless enabled; kill switch, error rate over the last 20 launches
  git        commits on this branch not yet on origin/main; unmerged claude/* session branches
  shallow    shallow clone (lint counter is a lower bound when history starts after last lint)
  ceremony   calendar steps: `off` unless ceremony.calendar is on in the config
Why: integrations fail silently for weeks when nothing checks them.
Tests: python3 -m unittest discover -s .claude/state/scripts/tests -v
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev_repo  # noqa: E402
import os_config  # noqa: E402
import tasks  # noqa: E402
import tracker  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
VALID_MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
VALID_EFFORT = {"low", "medium", "high", "xhigh", "max"}


def run(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except (subprocess.TimeoutExpired, OSError) as e:
        return -1, "", str(e)


def check_config():
    cfg, error = os_config.load(REPO)
    if error:
        return "fail", error
    return "ok", f"{cfg['company']['name']}, {cfg['timezone']}, tracker {cfg['tracker']['backend']}"


def check_hooks():
    try:
        settings = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return "fail", f"settings.json unreadable: {e}"
    scripts = set()
    for groups in (settings.get("hooks") or {}).values():
        for g in groups or []:
            for h in g.get("hooks") or []:
                for m in re.finditer(r"\.claude/hooks/[\w.-]+\.py", h.get("command", "")):
                    scripts.add(m.group(0))
    bad = []
    for s in sorted(scripts):
        p = REPO / s
        if not p.exists():
            bad.append(f"{p.name} missing")
            continue
        try:
            compile(p.read_text(encoding="utf-8"), str(p), "exec")
        except (SyntaxError, ValueError, UnicodeDecodeError):
            bad.append(f"{p.name} does not compile")
    if not scripts:
        return "fail", "no hook scripts registered"
    if bad:
        return "fail", "; ".join(bad)
    return "ok", f"{len(scripts)}/{len(scripts)} hook scripts present and compiling"


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    out = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^(\w[\w-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip("'\"")
    return out


def check_agents():
    files = sorted((REPO / ".claude/agents").glob("*.md"))
    if not files:
        return "warn", "no agent briefs found"
    bad = []
    for f in files:
        fm = frontmatter(f.read_text(encoding="utf-8", errors="replace"))
        model = fm.get("model", "inherit")
        if model not in VALID_MODELS and not re.fullmatch(r"claude-[a-z0-9.-]{1,48}", model):
            bad.append(f"{f.stem} model '{model}'")
        effort = fm.get("effort")
        if effort and effort not in VALID_EFFORT:
            bad.append(f"{f.stem} effort '{effort}'")
        if "reasoning_effort" in fm:
            bad.append(f"{f.stem} uses reasoning_effort (not a Claude Code key)")
    if bad:
        return "fail", "; ".join(bad[:3]) + (" …" if len(bad) > 3 else "")
    return "ok", f"{len(files)} briefs, models + effort valid"


def check_tracker(network=True):
    backend = os_config.load(REPO)[0]["tracker"]["backend"]
    if backend == "plane":
        if not network:
            return "ok", "Plane, not asked (network off)"
        try:
            return tracker.backend(REPO).check()
        except tracker.TrackerError as e:
            return "fail", str(e)
    if backend != "inhouse":
        waiting = [i["intent"] for i in tracker.intents(REPO) if i["intent"].startswith("w-")]
        if waiting:
            return "warn", f"{len(waiting)} {backend} write(s) never confirmed (tracker.py pending): {', '.join(waiting[:3])}"
        return "ok", f"{backend}, through the agent's MCP tools; no open writes"
    bad = tasks.problems(REPO)
    if bad:
        return "fail", "; ".join(bad[:3]) + (" …" if len(bad) > 3 else "")
    n = len(tasks.load_all(REPO))
    return "off", f"no external tracker: tasks live in tasks/ ({n} file{'' if n == 1 else 's'})"


def check_dev_repo():
    if not dev_repo.DEV:
        return "off", "no dev repo configured"
    path = dev_repo.find(REPO, run=run)
    if path is None:
        return "fail", dev_repo.missing()
    newest = dev_repo.newest_main(path, run=run)
    if not newest:
        return "fail", f"{path} found but origin/{dev_repo.BRANCH} is unreadable (run dev_repo.py --fetch)"
    return "ok", f"{path}, origin/{dev_repo.BRANCH} newest commit {newest}"


def check_router():
    if not os_config.load(REPO)[0]["router"].get("enabled"):
        return "off", "router.enabled is false: subagents run on their default models"
    if (REPO / ".claude/state/jev_router_off").exists():
        return "warn", "router disabled (.claude/state/jev_router_off present)"
    logdir = REPO / ".claude/state/jev-router/log"
    rows = []
    for f in sorted(logdir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]:
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("event") == "pre":
                rows.append(r)
    rows = sorted(rows, key=lambda r: r.get("ts", ""))[-20:]
    if not rows:
        return "ok", "no launches logged yet"
    errs = [r for r in rows if (r.get("jev") or {}).get("error") or r.get("error_class")]
    rate = len(errs) / len(rows)
    if rate > 0.25:
        return "warn", f"Jev errors on {len(errs)}/{len(rows)} recent launches (launches still run on defaults)"
    return "ok", f"{len(rows)} recent launches, {len(errs)} Jev errors"


def check_git(network):
    rc, branch, _ = run(["git", "branch", "--show-current"])
    rc2, ahead, _ = run(["git", "rev-list", "--count", "origin/main..HEAD"])
    parts = []
    status = "ok"
    if rc2 == 0 and ahead.isdigit() and int(ahead) > 0 and branch != "main":
        parts.append(f"{branch}: {ahead} commits not on main")
    if network:
        rc3, out, _ = run(["git", "ls-remote", "--heads", "origin", "claude/*"], timeout=15)
        if rc3 == 0:
            unmerged = []
            for line in out.splitlines():
                sha, ref = line.split("\t", 1)
                name = ref.replace("refs/heads/", "")
                if name == branch:
                    continue
                rc4, _, _ = run(["git", "merge-base", "--is-ancestor", sha, "origin/main"])
                if rc4 == 1:
                    unmerged.append(name)
                elif rc4 != 0:
                    unmerged.append(name + "?")
            if unmerged:
                status = "warn"
                parts.append(f"{len(unmerged)} other session branch(es) not merged: {', '.join(unmerged[:3])}")
    return status, "; ".join(parts) or "branch in sync with main"


def check_shallow():
    rc, out, _ = run(["git", "rev-parse", "--is-shallow-repository"])
    if rc == 0 and out == "true":
        return "warn", "shallow clone: git-history counts start at the clone boundary"
    return "ok", "full history"


def check_ceremony():
    cer = os_config.load(REPO)[0]["ceremony"]
    if not cer.get("calendar"):
        return "off", "calendar steps are off"
    if not cer.get("calendar_id"):
        return "fail", "ceremony.calendar is on but ceremony.calendar_id is empty"
    return "ok", "calendar steps are on"


def heartbeat_path():
    return REPO / ".claude/state/hooks_heartbeat.json"


def claude_cwd():
    """Root folder of the running Claude Code process (Linux /proc), else None."""
    pid = os.environ.get("CLAUDE_PID", "")
    if not pid.isdigit():
        return None
    try:
        return Path(os.readlink(f"/proc/{pid}/cwd"))
    except OSError:
        return None


def claude_started():
    """Epoch start time of the running Claude Code process (Linux /proc), else None.

    A resumed session keeps its id, so evidence from before the current process started (old
    heartbeat, old router rows) proves nothing about this process.
    """
    pid = os.environ.get("CLAUDE_PID", "")
    if not pid.isdigit():
        return None
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        btime = next(int(l.split()[1]) for l in Path("/proc/stat").read_text().splitlines() if l.startswith("btime"))
        return btime + int(stat[19]) / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError, IndexError, StopIteration):
        return None


def _epoch(ts):
    try:
        return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except (TypeError, ValueError):
        return None


def start_dir_hooks(start, repo):
    """A session with several repositories starts in the folder above the clones and skips each
    repo's hooks. An environment setup script can copy this repo's hooks into
    <start>/.claude/settings.json with absolute paths; True when that copy is in place."""
    if start != repo.parent:
        return False
    try:
        hooks = json.loads((start / ".claude/settings.json").read_text(encoding="utf-8")).get("hooks") or {}
    except (OSError, ValueError, AttributeError):
        return False
    pinned = str(repo / ".claude/hooks") + "/"
    return any(pinned in str(h.get("command", "")) for groups in hooks.values() for g in groups
               for h in g.get("hooks", []))


def check_hooks_live():
    sid = re.sub(r"[^A-Za-z0-9_-]", "", os.environ.get("CLAUDE_CODE_SESSION_ID", ""))[:80]
    if not sid:
        return "off", "outside a Claude Code session"
    root = claude_cwd()
    if root is not None:
        r, repo = root.resolve(), REPO.resolve()
        if r != repo and repo not in r.parents and not start_dir_hooks(r, repo):
            return "fail", (f"NOT loaded: Claude runs from {root}, so .claude/settings.json is unread "
                            f"(guards off). Start a new session in {repo.name}; in a two-repo "
                            f"session the environment setup script must write {root}/.claude/settings.json")
    since = claude_started()
    try:
        beat = (json.loads(heartbeat_path().read_text(encoding="utf-8")).get("sessions") or {}).get(sid)
    except (OSError, ValueError, AttributeError):
        beat = None
    if isinstance(beat, dict):
        t = _epoch(beat.get("ts"))
        if since is None or (t is not None and t >= since - 120):
            return "ok", f"loaded this session (SessionStart {beat.get('ts', '?')}, {beat.get('source') or 'start'})"
    for f in (REPO / ".claude/state/jev-router/log").glob(f"*_{sid}.jsonl"):
        if f.stat().st_size > 0 and (since is None or f.stat().st_mtime >= since):
            return "ok", "loaded this session (router log rows)"
    return "warn", "no hook heartbeat for this session yet"


ORDER = ["config", "hooks", "hooks-live", "agents", "tracker", "dev-repo", "router", "git", "shallow", "ceremony"]


def collect(network=True):
    fns = {"config": check_config, "hooks": check_hooks, "hooks-live": check_hooks_live, "agents": check_agents,
           "tracker": lambda: check_tracker(network),
           "dev-repo": check_dev_repo, "router": check_router, "git": lambda: check_git(network),
           "shallow": check_shallow, "ceremony": check_ceremony}
    out = {}
    for name in ORDER:
        try:
            out[name] = fns[name]()
        except Exception as e:  # a broken check must not hide the others
            out[name] = ("fail", f"check crashed: {type(e).__name__}: {e}")
    return out


def verdict(results):
    failing = [n for n in ORDER if results[n][0] == "fail"]
    return "OS: OK" if not failing else f"OS: DEGRADED ({', '.join(failing)})"


ICON = {"ok": "✔", "warn": "⚠", "fail": "✖", "off": "·"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-network", action="store_true")
    a = ap.parse_args(argv)
    res = collect(network=not a.no_network)
    if a.json:
        print(json.dumps({"checks": {k: {"status": s, "detail": d} for k, (s, d) in res.items()},
                          "verdict": verdict(res)}, indent=1))
        return 0
    for name in ORDER:
        s, d = res[name]
        if s == "ok" and name in ("shallow",):
            continue
        print(f"{ICON[s]} {name}: {d}")
    print(verdict(res))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"OS: UNKNOWN (health_check crashed: {e})")
        sys.exit(0)
