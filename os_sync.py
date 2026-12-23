#!/usr/bin/env python3
"""os_sync.py: update a startup's workspace to this version of startup-os.

Usage: python3 os_sync.py REPO [--dry-run] [--restore PATH ...]

REPO is a workspace that scaffold.py made, with no uncommitted changes. Run the copy of this script
that belongs to the release you want: it installs the template/ next to it.

What happens to each class in os-manifest.json:
  os      Updated, added or deleted to match this release. .gitignore and .gitattributes: only the
          managed block, your own lines stay.
  merge   .claude/settings.json is joined key by key. A key you changed or added stays, a key you
          left alone follows the release. Hook events that startup-os registers belong to it.
  seed    Yours. Never changed. A seed that is new in this release is created once.
Every other file, such as local_*.py and local-* files, is never touched.

Locally edited OS files stop the run: nothing is written, the files are listed and the exit code
is 1. For each one, either
  --restore PATH             take the version of startup-os, your edit is lost, or
  "exclude" in the config    keep yours for good; a path, or a folder that ends in "/"

.claude/os.lock.json records what the last run installed. Edits are found by comparing with it.
Migrations (migrations/v1_0_0.py) of the versions in between run after the OS files are updated.
Never commits, never uses the network. Exit 0 done or up to date, 1 refused, 2 cannot run.
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import scaffold
from scaffold import CONFIG, HERE, LOCK, TEMPLATE, blob, managed_block, read_text

sys.dont_write_bytecode = True
import os_config  # noqa: E402  (scaffold puts its folder on the path)

MISSING = object()


class SyncError(Exception):
    pass


def version(text):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(text))
    if not m:
        raise SyncError(f"{text!r} is not a version")
    return tuple(int(x) for x in m.groups())


def load_json(path, what):
    try:
        data = json.loads(read_text(path))
    except FileNotFoundError:
        raise SyncError(f"{what} is missing")
    except ValueError as e:
        raise SyncError(f"{what} is not readable JSON ({e})")
    if not isinstance(data, dict):
        raise SyncError(f"{what} is not a JSON object")
    return data


def exclusions(raw):
    """The `exclude` list as a test for paths. Read leniently: a migration may still have to fix
    the rest of the config."""
    items = raw.get("exclude") or []
    bad = os_config.exclude_problem(items)
    if bad:
        raise SyncError(f"{CONFIG}: {bad}")
    return items, lambda p: any(p == x or (x.endswith("/") and p.startswith(x)) for x in items)


# ---------- settings.json ----------

def merge3(base, mine, new, path=(), conflicts=None):
    """Join the release's change (base -> new) into `mine`. Returns the joined value."""
    if mine == base or mine == new:
        return new
    if new == base:
        return mine
    if len(path) == 2 and path[0] == "hooks":  # a hook event that startup-os registers
        conflicts.append(".".join(path))
        return mine
    if isinstance(mine, dict) and isinstance(new, dict):
        old = base if isinstance(base, dict) else {}
        out = {}
        for k in [*new, *(k for k in mine if k not in new)]:
            v = merge3(old.get(k, MISSING), mine.get(k, MISSING), new.get(k, MISSING), (*path, k), conflicts)
            if v is not MISSING:
                out[k] = v
        return out
    if isinstance(mine, list) and isinstance(new, list):
        old = base if isinstance(base, list) else []
        kept = [x for x in mine if x in new or x not in old]
        return kept + [x for x in new if x not in old and x not in kept]
    return mine  # both changed one value: the founder's wins


def edited_hooks(base, mine):
    """Hook events of startup-os that differ from what it installed."""
    theirs, ours = base.get("hooks") or {}, mine.get("hooks")
    ours = ours if isinstance(ours, dict) else {}
    return [f"hooks.{e}" for e in theirs if ours.get(e) != theirs[e]]


# ---------- the plan ----------

class Plan:
    def __init__(self):
        self.write, self.delete, self.refused, self.notes = {}, [], [], []


def inside(repo, path):
    """False when the path, or a folder on the way to it, is a link."""
    p = repo / path
    return p.resolve() == p


def local_text(repo, path):
    """The file's text, None when there is no file, MISSING when it is not a normal text file."""
    p = repo / path
    if not inside(repo, path):
        return MISSING
    if not p.exists():
        return None
    try:
        return read_text(p)
    except (OSError, UnicodeDecodeError):
        return MISSING


def plan_file(plan, repo, path, was, new, restore):
    """`was` is the SHA of the last installed version (None: never), `new` the text now (None: gone)."""
    have = local_text(repo, path)
    if have is MISSING:
        plan.refused.append((path, "is a link or not a text file"))
        return
    now = None if have is None else blob(have)
    if have == new:
        return
    if now != was and path not in restore:
        why = ("deleted here" if have is None else "a file of yours has the name of a new OS file" if was is None
               else "edited here, and no longer part of startup-os" if new is None else "edited here")
        plan.refused.append((path, why))
    elif new is None:
        plan.delete.append(path)
    else:
        plan.write[path] = new


def plan_block(plan, repo, path, was, new, restore):
    have = local_text(repo, path)
    if have is MISSING:
        plan.refused.append((path, "is a link or not a text file"))
        return
    mine = managed_block(have) if have is not None else None
    if mine == new:
        return
    if (mine is None or blob(mine) != was) and path not in restore:
        plan.refused.append((path, "the managed block was edited or removed here"))
    elif mine is None:
        plan.write[path] = new + "\n" + (have or "")
    else:
        plan.write[path] = have.replace(mine, new)


def plan_merge(plan, repo, path, base, new, restore):
    have = local_text(repo, path)
    try:
        mine = json.loads(have) if isinstance(have, str) else None
    except ValueError:
        mine = None
    if not isinstance(mine, dict):
        if have is MISSING or path not in restore:
            plan.refused.append((path, "missing or not readable JSON"))
        else:
            plan.write[path] = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
        return
    if path in restore:  # only the hooks of startup-os, never the founder's other settings
        hooks = mine["hooks"] if isinstance(mine.get("hooks"), dict) else {}
        mine = {**mine, "hooks": {**hooks, **(base.get("hooks") or {}), **(new.get("hooks") or {})}}
        for event in set(base.get("hooks") or {}) - set(new.get("hooks") or {}):
            del mine["hooks"][event]
    else:
        same = new.get("hooks") or {}
        bad = [h for h in edited_hooks(base, mine) if (mine.get("hooks") or {}).get(h[6:]) != same.get(h[6:], MISSING)]
        if bad:
            plan.refused.append((path, f"{', '.join(bad)} edited here; your own hooks go in .claude/hooks/local_<name>.py"))
            return
    conflicts = []
    out = merge3(base, mine, new, (), conflicts)
    if conflicts:
        plan.refused.append((path, f"{', '.join(conflicts)}: yours and a new one of startup-os"))
    elif out != json.loads(have):
        plan.write[path] = json.dumps(out, indent=2, ensure_ascii=False) + "\n"


def make_plan(repo, old, new, skip, restore):
    plan, manifest = Plan(), scaffold.load_manifest()
    for path in sorted({*old["files"], *new["files"]}):
        if skip(path):
            continue
        if path not in new["files"] and path in manifest:
            continue  # it changed class, for example to a seed: the startup's from now on
        text = read_text(TEMPLATE / path) if path in new["files"] else None
        plan_file(plan, repo, path, old["files"].get(path), text, restore)
    for path in sorted(new["blocks"]):
        plan_block(plan, repo, path, old["blocks"].get(path), managed_block(read_text(TEMPLATE / path)), restore)
    for path in sorted(set(old["blocks"]) - set(new["blocks"])):
        if not skip(path):
            plan.notes.append(f"{path}: no longer managed, the file is yours now")
    for path in sorted(new["merge"]):
        plan_merge(plan, repo, path, old["merge"].get(path, {}), new["merge"][path], restore)
    return plan


# ---------- the run ----------

def migrations(old, new, folder=HERE / "migrations"):
    """[(version, path)] of the migrations after version `old`, up to `new`, oldest first."""
    out = []
    for p in folder.glob("*.py"):
        m = re.fullmatch(r"v(\d+)_(\d+)_(\d+)", p.stem)
        if not m:
            raise SyncError(f"migrations/{p.name}: the name must look like v1_0_0.py")
        v = tuple(int(x) for x in m.groups())
        if old < v <= new:
            out.append((v, p))
    return sorted(out)


def run_migration(path, repo):
    spec = importlib.util.spec_from_file_location(f"os_migration_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return [str(line) for line in mod.migrate(repo) or []]


def put(repo, path, text):
    dest = repo / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    shutil.copymode(TEMPLATE / path, dest)


def remove(repo, path):
    (repo / path).unlink()
    for folder in (repo / path).parents:
        if folder == repo or any(folder.iterdir()):
            break
        folder.rmdir()


def new_seeds(repo, old, skip):
    seeds = json.loads(read_text(HERE / "os-manifest.json"))["files"]["seed"]
    known = {p for paths in old["manifest"].values() for p in paths}
    out = []
    for p in seeds:
        if p in known or skip(p):
            continue
        if not inside(repo, p):
            raise SyncError(f"{p}: a folder on the way is a link")
        if not (repo / p).exists():
            out.append(p)
    return out


def check_repo(repo):
    p = subprocess.run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if p.returncode or Path(p.stdout.strip()).resolve() != repo:
        raise SyncError(f"{repo} is not the top folder of a git repository")
    p = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True)
    if p.returncode or p.stdout.strip():
        raise SyncError("the workspace has uncommitted changes. Commit them first, so that this update can be undone")


def sync(repo, dry_run=False, restore=()):
    """Update `repo`. Returns (exit code, lines for the founder)."""
    repo = Path(repo).resolve()
    if repo == HERE or HERE in repo.parents:
        raise SyncError("that is startup-os itself")
    check_repo(repo)
    old = load_json(repo / LOCK, LOCK)
    if old.get("schema_version") != scaffold.LOCK_SCHEMA:
        raise SyncError(f"{LOCK}: unknown schema_version")
    items, skip = exclusions(load_json(repo / CONFIG, CONFIG))
    new = scaffold.build_lock(skip=skip)
    before, after = version(old["version"]), version(new["version"])
    if after < before:
        raise SyncError(f"the workspace has {old['version']}, this is the older {new['version']}")
    todo = migrations(before, after)

    plan = make_plan(repo, old, new, skip, set(restore))
    known = {*old["files"], *old["blocks"], *old["merge"], *new["files"], *new["blocks"], *new["merge"]}
    for p in sorted(set(restore) - {q for q in known if not skip(q)}):
        raise SyncError(f"--restore {p}: not an OS file, or excluded in the config")
    listed = [q for paths in new["manifest"].values() for q in paths]
    listed += [q for paths in old["manifest"].values() for q in paths]
    plan.notes += [f"exclude: {x} matches no file of startup-os" for x in items
                   if not any(q == x or (x.endswith("/") and q.startswith(x)) for q in listed)]
    head = f"startup-os {old['version']} -> {new['version']}" if before != after else f"startup-os {new['version']}"
    if plan.refused:
        lines = [f"os_sync: {head}: refused, nothing written. {len(plan.refused)} OS file(s) differ from what was installed:"]
        lines += [f"  {p}: {why}" for p, why in plan.refused]
        lines += ["For each: --restore <path> takes the version of startup-os and drops your edit,",
                  f'or add the path to "exclude" in {CONFIG} to keep yours.']
        return 1, lines

    seeds = new_seeds(repo, old, skip)
    lines = [f"  update {p}" if (repo / p).exists() else f"  add {p}" for p in sorted(plan.write)]
    lines += [f"  delete {p}" for p in plan.delete]
    lines += [f"  add {p} (yours from now on)" for p in seeds]
    count = f"{len(lines)} file(s)"
    lines += [f"  note: {n}" for n in plan.notes]
    if dry_run:
        lines += [f"  migration {p.stem}" for _, p in todo]
        return 0, [f"os_sync: {head}: would change {count}, run {len(todo)} migration(s)", *lines]

    try:
        for p, text in plan.write.items():
            put(repo, p, text)
        for p in plan.delete:
            remove(repo, p)
        for _, p in todo:
            lines += [f"  migration {p.stem}: {line}" for line in run_migration(p, repo) or ["nothing to change"]]
        if seeds:
            cfg, error = os_config.load(repo)
            if error:
                raise SyncError(error)
            values = {"company": cfg["company"]["name"], "founder": cfg["founder"]["name"],
                      "date": os_config.today(cfg).isoformat()}
            for p in seeds:
                put(repo, p, scaffold.fill(read_text(TEMPLATE / p), values, p))
        scaffold.write_lock(repo, new)
    except Exception as e:
        raise SyncError(f"stopped halfway ({type(e).__name__}: {e}). Undo with: git restore . && git clean -n, "
                        "then remove the new files it lists that you don't know")
    error = os_config.load(repo)[1]
    if error:
        lines.append(f"  note: {error}")
    return 0, [f"os_sync: {head}: changed {count}, ran {len(todo)} migration(s)", *lines]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Update a startup's workspace to this version of startup-os")
    ap.add_argument("repo")
    ap.add_argument("--dry-run", action="store_true", help="say what would change, write nothing")
    ap.add_argument("--restore", nargs="+", default=[], metavar="PATH", help="replace these edited OS files")
    a = ap.parse_args(argv)
    try:
        code, lines = sync(a.repo, a.dry_run, a.restore)
    except (SyncError, scaffold.ScaffoldError, OSError, ValueError, KeyError) as e:
        print(f"os_sync: {e}", file=sys.stderr)
        return 2
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
