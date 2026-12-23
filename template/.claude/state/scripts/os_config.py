#!/usr/bin/env python3
"""os_config.py: read `.claude/os.config.json`, the one place company values live.

Every OS script and hook gets company names, people, the time zone, the dev repo and the
tracker from here. OS files never hard-code them.

  cfg, error = load(root)   never raises. `cfg` is the defaults merged with the file;
                            `error` is None, or one line saying what is wrong.

Missing or invalid config: hooks fail open (they get the defaults, so the rules that need a
company value are off), and health_check.py reports `config` red.

The file holds no secrets. Keys go through the environment's credential store.

Usage: python3 .claude/state/scripts/os_config.py [--check] [key.path]
"""
import argparse
import copy
import datetime
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

CONFIG = ".claude/os.config.json"
SCHEMA_VERSION = 1
PREFIXES = ["PM", "DES", "SMM", "SALES", "LEG", "REL", "FIN", "IR", "BRAND", "MKT", "OPS", "ENG"]
BACKENDS = ("inhouse", "plane", "linear", "github")
STATUSES = ("backlog", "todo", "in-progress", "blocked", "done", "cancelled")
# What each external tracker needs in its own block. Plane also takes `api`, for a self-hosted server.
TRACKER_BLOCK = {
    "plane": {"workspace": (r"[\w-]+", "the workspace slug"),
              "project_id": (r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", "the project's UUID")},
    "linear": {"team": (r"\S(?:.*\S)?", "the team's name or key")},
    "github": {"repo": (r"[\w.-]+/[\w.-]+", "owner/name")},
}
DEFAULTS = {
    "schema_version": SCHEMA_VERSION,
    "company": {"name": "", "persona": ""},
    "founder": {"name": "", "email": "", "pronouns": "they/them"},
    "timezone": "UTC",
    "languages": {"default": "en", "second": None},
    "jurisdiction": "",
    "protected_people": [],
    "dev_repo": None,
    "tracker": {"backend": "inhouse", "prefixes": PREFIXES, "status_map": {}},
    "ceremony": {"calendar": False, "calendar_id": None},
    "router": {"enabled": False},
    "goodbye": {"auto_merge": False},
    "exclude": [],
}
SECRET_KEY = re.compile(r"(secret|token|password|api_?key|credential)s?$", re.I)
DEFAULT_PROTECTED_FOLDERS = ["work/relations/"]


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def exclude_problem(items):
    """What is wrong with `exclude`, or None. os_sync.py of startup-os reads the same list."""
    if not isinstance(items, list) or not all(isinstance(x, str) and x.strip("/") for x in items):
        return "exclude must be a list of paths"
    if any(x.startswith(("/", "./")) or ".." in x.split("/") or "*" in x or "\\" in x for x in items):
        return "exclude takes plain paths from the repository root; a folder ends in /"
    return None


def problems(raw):
    """Every reason this parsed config is not usable, as short lines."""
    if not isinstance(raw, dict):
        return ["the file is not a JSON object"]
    bad = []
    if raw.get("schema_version") != SCHEMA_VERSION:
        bad.append(f"schema_version must be {SCHEMA_VERSION}")
    for key, default in DEFAULTS.items():
        if isinstance(default, dict) and key in raw and not isinstance(raw[key], dict):
            bad.append(f"{key} must be an object")
    if bad:
        return bad
    cfg = _merge(DEFAULTS, raw)
    for path in (("company", "name"), ("founder", "name")):
        v = cfg[path[0]][path[1]]
        if not isinstance(v, str) or not v.strip():
            bad.append(f"{'.'.join(path)} is empty")
    if "{" * 2 in json.dumps(raw):
        bad.append("an unfilled placeholder is left in the file")
    try:
        ZoneInfo(cfg["timezone"])
    except Exception:
        bad.append(f"timezone {cfg['timezone']!r} is not an IANA name")
    people = cfg["protected_people"]
    if not isinstance(people, list):
        bad.append("protected_people must be a list")
    else:
        for i, p in enumerate(people):
            if not isinstance(p, dict) or not p.get("name") or not _is_str_list(p.get("tokens")) or not p["tokens"]:
                bad.append(f"protected_people[{i}] needs a name and a non-empty tokens list")
            elif "folders" in p and not _is_str_list(p["folders"]):
                bad.append(f"protected_people[{i}].folders must be a list of paths")
    dev = cfg["dev_repo"]
    if dev is not None:
        if not isinstance(dev, dict) or not re.fullmatch(r"[\w.-]+/[\w.-]+", str(dev.get("repo") or "")):
            bad.append('dev_repo must be null or {"repo": "owner/name", "branch": "main", "authors": []}')
        elif not isinstance(dev.get("authors", []), list):
            bad.append("dev_repo.authors must be a list")
    tr = cfg["tracker"]
    if tr.get("backend") not in BACKENDS:
        bad.append(f"tracker.backend must be one of {', '.join(BACKENDS)}")
    if not _is_str_list(tr.get("prefixes")) or not all(re.fullmatch(r"[A-Z]{2,8}", p) for p in tr["prefixes"]):
        bad.append("tracker.prefixes must be a list of 2-8 capital letters each")
    names = tr["status_map"]
    if not isinstance(names, dict) or not all(k in STATUSES and isinstance(v, str) and v.strip() for k, v in names.items()):
        bad.append(f"tracker.status_map must map {', '.join(STATUSES)} to names in the tracker")
    if tr.get("backend") in TRACKER_BLOCK:
        block = tr.get(tr["backend"])
        for key, (pattern, example) in TRACKER_BLOCK[tr["backend"]].items():
            if not isinstance(block, dict) or not re.fullmatch(pattern, str(block.get(key) or "")):
                bad.append(f"tracker.{tr['backend']}.{key} is missing or wrong (expected {example})")
        api = block.get("api") if isinstance(block, dict) else None
        if api and not re.match(r"https://[\w.-]+|http://(?:127\.0\.0\.1|localhost)[:/]", str(api)):
            bad.append("tracker.plane.api must be an https address")
    if exclude_problem(cfg["exclude"]):
        bad.append(exclude_problem(cfg["exclude"]))

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if path != "protected_people" and SECRET_KEY.search(k) and isinstance(v, str) and v:
                    bad.append(f"{path + '.' if path else ''}{k} looks like a secret: keep keys out of the config")
                walk(v, f"{path}.{k}" if path else k)
    walk(raw, "")
    return bad


def load(root):
    """(config merged over the defaults, error line or None). Never raises."""
    try:
        raw = json.loads((Path(root) / CONFIG).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return copy.deepcopy(DEFAULTS), f"{CONFIG} is missing"
    except (OSError, ValueError) as e:
        return copy.deepcopy(DEFAULTS), f"{CONFIG} is not readable JSON ({type(e).__name__})"
    bad = problems(raw)
    if bad:
        return copy.deepcopy(DEFAULTS), f"{CONFIG}: " + "; ".join(bad)
    cfg = _merge(DEFAULTS, raw)
    if not cfg["company"].get("persona"):
        cfg["company"]["persona"] = f"{cfg['company']['name']} PM"
    return cfg, None


def tz(cfg):
    try:
        return ZoneInfo(cfg["timezone"])
    except Exception:
        return ZoneInfo("UTC")


def today(cfg):
    return datetime.datetime.now(tz(cfg)).date()


def founder(cfg):
    """The founder's first name, or `the founder` when the config is missing."""
    name = (cfg["founder"].get("name") or "").split()
    return name[0] if name else "the founder"


# ---------- dev repo ----------

def dev_repo(cfg):
    """None when there is no dev repo, else {slug, name, branch, authors}."""
    dev = cfg.get("dev_repo")
    if not dev:
        return None
    slug = dev["repo"]
    return {"slug": slug, "name": slug.split("/", 1)[1], "branch": dev.get("branch") or "main",
            "authors": list(dev.get("authors") or [])}


def url_is(url, slug):
    """True when a git remote URL names exactly this owner/name (https, ssh or local proxy)."""
    u = (url or "").strip().rstrip("/")
    u = u[:-4] if u.endswith(".git") else u
    return bool(re.search(r"(?:^|[/:])" + re.escape(slug) + r"$", u, re.I))


def origin_url(git_top):
    """origin URL from a checkout's git config, without running git (hooks stay fast)."""
    g = Path(git_top) / ".git"
    try:
        if g.is_file():  # linked worktree or submodule: `gitdir: <path>`
            d = Path(g.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
            g = d if d.is_absolute() else Path(git_top) / d
            common = g / "commondir"
            if common.exists():
                g = (g / common.read_text(encoding="utf-8").strip()).resolve()
        text = (g / "config").read_text(encoding="utf-8", errors="replace")
    except (OSError, IndexError):
        return ""
    m = re.search(r'\[remote "origin"\](.*?)(?=^\s*\[|\Z)', text, re.S | re.M)
    u = re.search(r"^\s*url\s*=\s*(.+?)\s*$", m.group(1), re.M) if m else None
    return u.group(1).strip('"') if u else ""


def dev_roots(root, dev):
    """Paths that are the dev repo by location, whether or not they exist yet."""
    env = os.environ.get("OS_DEV_REPO")
    paths = [Path(root).resolve().parent / dev["name"], Path.home() / dev["name"], Path(root).resolve() / dev["name"]]
    if env:
        paths.append(Path(env).expanduser())
    return sorted({str(q) for p in paths for q in (os.path.normpath(os.path.abspath(p)), os.path.realpath(p))})


def in_dev_repo(path, dev, roots):
    """Is this absolute path inside the dev repo? By known location, else by the origin URL
    of the checkout that holds it. Symlinks are resolved, also for a file that does not exist."""
    norm = os.path.normpath(path)
    for cand in {norm, os.path.realpath(norm)}:
        if any(cand == r or cand.startswith(r + os.sep) for r in roots):
            return True
        p = Path(cand)
        for top in (p, *p.parents):
            if (top / ".git").exists():
                if url_is(origin_url(top), dev["slug"]):
                    return True
                break
    return False


# ---------- protected people ----------

def token_re(tokens):
    """Whole-token match, any case. `_`, `-`, `.` and spaces separate tokens, letters do not:
    `ada` matches ada-memo.md and make_ada_pdf.py, never `adapter.py`."""
    alt = "|".join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))
    return re.compile(r"(?<![^\W_])(?:" + alt + r")(?![^\W_])", re.I)


def protected_people(cfg):
    """[{name, rx, folders}] for work_guard."""
    out = []
    for p in cfg.get("protected_people") or []:
        folders = [f.strip("/") + "/" for f in (p.get("folders") or DEFAULT_PROTECTED_FOLDERS)]
        out.append({"name": p["name"], "rx": token_re(p["tokens"]), "folders": tuple(folders)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read the OS config")
    ap.add_argument("key", nargs="?", help="dotted key, e.g. tracker.backend")
    ap.add_argument("--check", action="store_true", help="exit 1 when the config is missing or invalid")
    args = ap.parse_args(argv)
    root = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
    cfg, error = load(root)
    if error:
        print(f"config: {error}", file=sys.stderr)
    if args.key:
        node = cfg
        for part in args.key.split("."):
            if not isinstance(node, dict) or part not in node:
                print(f"no such key: {args.key}", file=sys.stderr)
                return 2
            node = node[part]
        print(node if isinstance(node, str) else json.dumps(node, ensure_ascii=False))
    elif not error:
        print(f"config: OK ({cfg['company']['name']}, {cfg['timezone']}, tracker {cfg['tracker']['backend']})")
    return 1 if error and args.check else 0


if __name__ == "__main__":
    sys.exit(main())
