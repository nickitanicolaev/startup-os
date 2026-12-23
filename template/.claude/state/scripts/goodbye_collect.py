#!/usr/bin/env python3
"""goodbye_collect.py: fold every chat's pushed work into the one daily /goodbye.

Every chat commits and pushes to its own `claude/*` branch. /goodbye Step 0 runs this from the
closing chat (one /goodbye per day, fold in everything):

  python3 .claude/state/scripts/goodbye_collect.py --dry-run    # list what would fold in (fetch only; the default)
  python3 .claude/state/scripts/goodbye_collect.py --merge      # merge every clean one into this branch
  python3 .claude/state/scripts/goodbye_collect.py --resolve B  # merge branch B, leave conflicts to resolve

Folded: every origin/claude/* branch with commits that are neither in origin/main nor in
HEAD, oldest first, whatever its age. With
--days N, branches older than N days are listed as stale instead.

Conflicts: wiki/log.md, wiki/index.md and .claude/state/memory/MEMORY.md keep both sides
(.gitattributes merge=union). wiki/states/*.md keeps this chat's version (derived cache,
rebuilt by /hello; driver `keepours` is set by this script). Any other conflict aborts that
branch's --merge and reports it; the remaining branches still fold in. /goodbye then folds it
with --resolve, which leaves the conflicted files for the agent to resolve and commit, so
every chat ends up merged.

After a fold-in, run `tasks.py assign`: chats create tasks under temporary IDs so that two
chats never claim the same number.

Only this checkout and its claude/* branches; never the dev repo; never deletes or
force-pushes anything. Exit 0 when everything folded (or nothing to do), 1 when a branch was
skipped (resolve it with --resolve), 2 on a precondition or git error, 3 when --resolve left
conflicts in the working tree.
Tests: .claude/state/scripts/tests/test_goodbye_collect.py
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
TZ = os_config.tz(os_config.load(REPO)[0])
MERGE_CFG = ["-c", "merge.keepours.name=keep this chat's version",
             "-c", "merge.keepours.driver=true"]


def git(*args, timeout=120):
    try:
        p = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                           timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, "", str(e)


def fetch():
    rc, _, err = git("fetch", "--quiet", "--prune", "origin",
                     "+refs/heads/claude/*:refs/remotes/origin/claude/*",
                     "+refs/heads/main:refs/remotes/origin/main")
    return rc == 0, err


def current_branch():
    rc, out, _ = git("rev-parse", "--abbrev-ref", "HEAD")
    return out if rc == 0 else ""


def candidates(days, now=None):
    """Unmerged claude/* branches: (fresh, stale) lists of dicts, oldest first."""
    now = now or time.time()
    me = current_branch()
    rc, out, _ = git("for-each-ref", "--format=%(refname:short) %(committerdate:unix)",
                     "refs/remotes/origin/claude/")
    fresh, stale = [], []
    for line in out.splitlines() if rc == 0 else []:
        ref, ts = line.rsplit(" ", 1)
        name = ref[len("origin/"):]
        if name == me:
            continue
        ahead_head = git("rev-list", "--count", f"HEAD..{ref}")[1]
        ahead_main = git("rev-list", "--count", f"origin/main..{ref}")[1]
        if not ahead_head.isdigit() or int(ahead_head) == 0 or ahead_main == "0":
            continue
        subjects = git("log", "--format=%s", "-5", f"HEAD..{ref}")[1].splitlines()
        files = [f for f in git("diff", "--name-only", f"HEAD...{ref}")[1].splitlines() if f]
        item = {"branch": name, "ref": ref, "commits": int(ahead_head), "files": len(files),
                "last": datetime.fromtimestamp(int(ts), TZ).strftime("%Y-%m-%d %H:%M"),
                "ts": int(ts), "subjects": subjects}
        (fresh if not days or now - int(ts) <= days * 86400 else stale).append(item)
    key = lambda c: c["ts"]  # noqa: E731
    return sorted(fresh, key=key), sorted(stale, key=key)


def ensure_history():
    """Merging needs merge bases: a shallow clone is deepened once."""
    rc, out, _ = git("rev-parse", "--is-shallow-repository")
    if rc == 0 and out == "true":
        rc, _, err = git("fetch", "--quiet", "--unshallow", "origin", timeout=600)
        if rc != 0:
            git("fetch", "--quiet", "--deepen=1000", "origin", timeout=600)


def identity_cfg():
    """Merge commits need a committer. Use the configured one; fall back to the agent's
    identity only when git has none (e.g. a CI runner)."""
    if git("config", "user.email")[1] or os.environ.get("GIT_COMMITTER_EMAIL"):
        return []
    return ["-c", "user.name=Claude", "-c", "user.email=claude@example.com"]


def merge(item):
    """Merge one branch. Returns (status, detail)."""
    rc, _, err = git(*MERGE_CFG, *identity_cfg(), "merge", "--no-ff", "--no-edit", "-m",
                     f"Fold in {item['branch']} (goodbye Step 0)", item["ref"])
    if rc == 0:
        return "merged", ""
    conflicts = [f for f in git("diff", "--name-only", "--diff-filter=U")[1].splitlines() if f]
    git("merge", "--abort")
    if conflicts:
        return "skipped", (f"conflict in {', '.join(conflicts[:5])}: run "
                           f"goodbye_collect.py --resolve {item['branch']}")
    return "skipped", (err.splitlines() or ["merge failed"])[-1][:160]


def resolve(branch, res):
    """Merge one branch and leave any conflict in place for the agent to resolve."""
    ensure_history()
    name = branch[len("origin/"):] if branch.startswith("origin/") else branch
    ref = f"origin/{name}"
    rc, _, err = git(*MERGE_CFG, *identity_cfg(), "merge", "--no-ff", "--no-edit", "-m",
                     f"Fold in {name} (goodbye Step 0, resolved)", ref)
    if rc == 0:
        print(f"✔ merged {name} cleanly")
        return 0
    conflicts = [f for f in git("diff", "--name-only", "--diff-filter=U")[1].splitlines() if f]
    if not conflicts:
        git("merge", "--abort")
        print(f"✖ {name}: {(err.splitlines() or ['merge failed'])[-1][:160]}")
        return 2
    print(f"… {name}: resolve these files, then `git add` them and `git commit --no-edit`:")
    for f in conflicts:
        print(f"- {f}")
    return 3


def clean_tree():
    rc, out, _ = git("status", "--porcelain", "--untracked-files=no")
    return rc == 0 and out == ""


def render(res):
    lines = [f"## Fold-in (goodbye Step 0) — {len(res['branches'])} branch(es) on {res['into']}"]
    if res.get("error"):
        lines.append(f"- ✖ {res['error']}")
    for b in res["branches"]:
        tag = {"merged": "✔ merged", "skipped": "✖ skipped", "pending": "• to fold"}[b["status"]]
        detail = f" — {b['detail']}" if b.get("detail") else ""
        subj = f": \"{b['subjects'][0]}\"" if b["subjects"] else ""
        lines.append(f"- {tag} {b['branch']} — {b['commits']} commit(s), {b['files']} file(s), "
                     f"last {b['last']}{subj}{detail}")
    for s in res["stale"]:
        lines.append(f"- · stale {s['branch']} — last {s['last']}, not folded (older than "
                     f"{res['days']} days)")
    if not res["branches"] and not res["stale"] and not res.get("error"):
        lines.append("- nothing to fold in: every chat's work is already here or on main")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fold every chat's claude/* branch into this one")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--merge", action="store_true", help="merge the branches into HEAD")
    mode.add_argument("--dry-run", action="store_true", help="only list what would fold in (default)")
    mode.add_argument("--resolve", metavar="BRANCH",
                    help="merge one claude/* branch and leave its conflicts for the agent")
    ap.add_argument("--days", type=int, default=0, help="0 (default): every branch, any age")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args(argv)
    res = {"into": current_branch(), "days": a.days, "branches": [], "stale": []}
    code = 0
    if not a.no_fetch:
        ok, err = fetch()
        if not ok:
            res["error"] = f"git fetch failed: {err[:160]}"
            code = 2
    if code == 0 and (a.merge or a.resolve) and not clean_tree():
        res["error"] = "uncommitted changes: commit them first, then rerun with --merge"
        code = 2
    if code == 0 and a.resolve:
        return resolve(a.resolve, res)
    if code == 0:
        ensure_history()  # counts, diffs and merges all need the merge bases
        fresh, stale = candidates(a.days)
        res["stale"] = stale
        for item in fresh:
            status, detail = merge(item) if a.merge else ("pending", "")
            item.update(status=status, detail=detail)
            res["branches"].append(item)
            if status == "skipped":
                code = 1
    for b in res["branches"] + res["stale"]:
        b.pop("ref", None)
        b.pop("ts", None)
    print(json.dumps(res, indent=2) if a.json else render(res))
    return code


if __name__ == "__main__":
    sys.exit(main())
