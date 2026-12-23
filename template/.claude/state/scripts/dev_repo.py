#!/usr/bin/env python3
"""dev_repo.py: find the dev repo (the product code) and read its latest branch tip.

The repo is `dev_repo` in .claude/os.config.json: {"repo": "owner/name", "branch": "main",
"authors": []}. null means this startup has no dev repo: every check that needs one is `off`.

Lookup:
  - $OS_DEV_REPO set: that path only (explicit override, also used by tests).
  - otherwise the first git checkout whose origin URL is the configured owner/name among:
    <this repo's parent>/<name>, the same next to the main checkout when this repo runs from
    a linked worktree, ~/<name>, and last <this repo>/<name>.
Cloud sessions clone every attached repository side by side, so the first one is usual.

Read-only. The only network action is `git fetch origin <branch>` into
refs/remotes/origin/<branch>. A shallow clone is deepened to 15 days when its history is
shorter, never cut back. Read files at the latest tip with `git show origin/<branch>:<path>`
(read_main): the working tree stays where it was cloned, and the guards forbid pull/checkout.

Usage: python3 .claude/state/scripts/dev_repo.py [--fetch] [--json | --path]
  --path prints only the checkout path. When no checkout is found it prints
  /nonexistent/dev-repo-checkout-not-found and exits 1, so
  `git -C "$(python3 .../dev_repo.py --path)" log` fails loudly instead of answering from the
  current repo. Safe idiom:
  D="$(python3 "$(git rev-parse --show-toplevel)/.claude/state/scripts/dev_repo.py" --path)" && git -C "$D" log -1 origin/HEAD
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
DEV = os_config.dev_repo(os_config.load(REPO)[0])  # None when the config names no dev repo
NAME = DEV["name"] if DEV else None
BRANCH = DEV["branch"] if DEV else "main"
SHALLOW_WINDOW_DAYS = 15
MAIN_REFSPEC = f"+refs/heads/{BRANCH}:refs/remotes/origin/{BRANCH}"
NOT_FOUND = "/nonexistent/dev-repo-checkout-not-found"
MISSING_HINT = (f"attach {DEV['slug'] if DEV else 'the dev repo'} to this session or routine, "
                "or set OS_DEV_REPO to a local checkout")


def default_run(cmd, timeout=60):
    """Run a command; on timeout send SIGTERM first so git can remove its lock files."""
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as e:
        return 1, "", str(e)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out.strip(), err.strip()
    except subprocess.TimeoutExpired:
        p.terminate()
        try:
            p.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
        return -1, "", f"timed out after {timeout}s"


def _main_checkout(repo, run):
    """Top of this workspace's main checkout (differs from `repo` inside a linked worktree).
    Plain --git-common-dir (no --path-format) so git < 2.31 works too."""
    rc, out, _ = run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], timeout=20)
    out = out.strip()
    if rc != 0 or not out or out.startswith("--"):
        return None
    common = Path(out) if Path(out).is_absolute() else Path(repo) / out
    common = common.resolve()
    return common.parent if common.name == ".git" else None


def candidates(repo, run=default_run):
    if not DEV:
        return []
    env = os.environ.get("OS_DEV_REPO")
    if env:
        return [Path(env).expanduser().resolve()]
    repo = Path(repo).resolve()
    out = [repo.parent / NAME]
    main = _main_checkout(repo, run)
    if main is not None:
        out.append(main.resolve().parent / NAME)
    out += [Path.home() / NAME, repo / NAME]
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def is_checkout(path, run=default_run):
    """True when `path` is the top of a git checkout whose origin is the configured repo.
    The toplevel check stops git from walking up into an enclosing repo."""
    if not DEV or not (path / ".git").exists():
        return False
    rc, top, _ = run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], timeout=20)
    if rc != 0 or Path(top.strip()).resolve() != path.resolve():
        return False
    rc, url, _ = run(["git", "-C", str(path), "config", "--get", "remote.origin.url"], timeout=20)
    return rc == 0 and os_config.url_is(url, DEV["slug"])


def find(repo, run=default_run):
    for p in candidates(repo, run):
        if is_checkout(p, run):
            return p
    return None


def _git_file(path, name, run):
    rc, out, _ = run(["git", "-C", str(path), "rev-parse", "--git-path", name], timeout=20)
    if rc != 0 or not out.strip():
        return None
    p = Path(out.strip())
    return p if p.is_absolute() else Path(path) / p


def _deepening_mode(path, run, now=None):
    """None (complete enough), "since" (whole history younger than the window: deepen to it)
    or "deepen" (a side branch is cut inside the window: add commits, never cut back).
    Judged on the shallow boundary commits, so merged side branches count too."""
    rc, shallow, _ = run(["git", "-C", str(path), "rev-parse", "--is-shallow-repository"], timeout=20)
    if rc != 0 or shallow.strip() != "true":
        return None
    f = _git_file(path, "shallow", run)
    try:
        shas = [x for x in f.read_text().split() if x] if f else []
    except OSError:
        shas = []
    if not shas:
        return "since"
    rc, out, _ = run(["git", "-C", str(path), "log", "--no-walk", "--format=%ct", *shas], timeout=30)
    stamps = [int(x) for x in out.split() if x.strip().isdigit()] if rc == 0 else []
    if not stamps:
        return "since"
    cutoff = (now if now is not None else time.time()) - SHALLOW_WINDOW_DAYS * 86400
    if min(stamps) > cutoff:
        return "since"
    return "deepen" if max(stamps) > cutoff else None


def fetch_main(path, run=default_run, timeout=90):
    """Fetch the latest tip into origin/<branch>. Returns (ok, verdict).
    Both attempts share one `timeout` budget and a timeout is never retried, so /hello
    Step 0 stays under ~2 min. History is deepened, never cut back."""
    lock = _git_file(path, "shallow.lock", run)
    if lock is not None and lock.exists() and time.time() - lock.stat().st_mtime > 600:
        return False, (f"FAILED: stale {lock} from an interrupted fetch; remove it by hand "
                       "(the read-only guard blocks the agent)")
    start = time.time()
    base = ["git", "-C", str(path), "fetch", "--quiet", "origin", MAIN_REFSPEC]
    mode = _deepening_mode(path, run)
    if mode:
        extra = [f"--shallow-since={SHALLOW_WINDOW_DAYS} days ago"] if mode == "since" else ["--deepen=500"]
        rc, _, err = run(base + extra, timeout=timeout)
        if rc == 0:
            return True, "OK"
        if rc == -1:
            return False, f"FAILED: {err or 'timed out'}"
    left = max(10, int(timeout - (time.time() - start)))
    rc, _, err = run(base, timeout=left)
    return (True, "OK") if rc == 0 else (False, f"FAILED: {err or 'rc=' + str(rc)}")


def fetch_head(path, run=default_run):
    """Path of the checkout's FETCH_HEAD (works for plain clones and worktrees)."""
    return _git_file(path, "FETCH_HEAD", run)


def newest_main(path, run=default_run):
    """Commit date (YYYY-MM-DD) of origin/<branch>'s tip, or None."""
    rc, out, _ = run(["git", "-C", str(path), "log", "-1", "--format=%cs", f"origin/{BRANCH}"], timeout=20)
    return out.strip() if rc == 0 and out.strip() else None


def read_main(path, rel, timeout=30):
    """Exact text of `rel` at origin/<branch> (not the working tree), or None when absent.
    Bytes are decoded as UTF-8 with replacement, so binary files never raise."""
    try:
        p = subprocess.run(["git", "-C", str(path), "show", f"origin/{BRANCH}:{rel}"],
                           capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.decode("utf-8", errors="replace") if p.returncode == 0 else None


def missing():
    if not DEV:
        return "no dev repo configured (dev_repo is null in .claude/os.config.json)"
    return f"{NAME} checkout not found: {MISSING_HINT}"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Locate the dev repo")
    ap.add_argument("--fetch", action="store_true", help="fetch the latest tip first")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--path", action="store_true", help="print only the checkout path")
    args = ap.parse_args(argv)
    path = find(REPO)
    res = {"path": str(path) if path else None, "fetch": "SKIPPED", "newest_main": None, "configured": bool(DEV)}
    if path:
        if args.fetch:
            ok, res["fetch"] = fetch_main(path)
            if not ok:
                print(f"dev repo fetch {res['fetch']}: origin/{BRANCH} may be stale", file=sys.stderr)
        res["newest_main"] = newest_main(path)
    if args.path:
        if path:
            print(path)
        else:
            print(NOT_FOUND)
            print(missing(), file=sys.stderr)
    elif args.json:
        print(json.dumps(res))
    elif path:
        print(f"{path} | fetch {res['fetch']} | origin/{BRANCH} newest commit {res['newest_main']}")
    else:
        print(missing())
    return 0 if path else 1


if __name__ == "__main__":
    sys.exit(main())
