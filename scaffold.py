#!/usr/bin/env python3
"""scaffold.py: write the startup workspace in template/ into a new repository.

Usage: python3 scaffold.py --answers answers.json TARGET [--keep-existing]

TARGET is an existing folder, usually a fresh clone of an empty repository. The answers file is a
JSON object with the same shape as .claude/os.config.json; keys you leave out keep their default.
company.name and founder.name are required.

What it does:
  1. Checks the answers. A bad config, or a file that already exists in TARGET, stops the run
     before anything is written. --keep-existing keeps the files you have when they are seeds
     (a README, for example); an OS file is never kept.
  2. Writes .claude/os.config.json first, because every hook and script reads it.
  3. Copies each file listed in os-manifest.json. In seed files it fills the placeholders company,
     founder and date. Other files are copied byte for byte.
  4. Writes .claude/os.lock.json: the version, and what each OS file looked like. os_sync.py
     compares with it to tell your edits from its own.
It never commits, never uses the network and never writes outside TARGET.
"""
import argparse
import copy
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template"
CONFIG = ".claude/os.config.json"
LOCK = ".claude/os.lock.json"
LOCK_SCHEMA = 1
BLOCK = re.compile(r"^# managed block: startup-os.*?^# end managed block$", re.S | re.M)
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")

sys.dont_write_bytecode = True
sys.path.insert(0, str(TEMPLATE / ".claude/state/scripts"))
import os_config  # noqa: E402


class ScaffoldError(Exception):
    pass


def load_manifest(path=HERE / "os-manifest.json"):
    """{path: class}. Raises when a path is listed twice."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for cls in ("os", "merge", "seed"):
        for p in data["files"][cls]:
            if p in out:
                raise ScaffoldError(f"os-manifest.json lists {p} twice")
            out[p] = cls
    return out


def read_text(path):
    """UTF-8 text with \\n line ends, so a checkout with Windows line ends compares equal."""
    return Path(path).read_bytes().decode("utf-8").replace("\r\n", "\n")


def blob(text):
    """The SHA that git gives a file with this text."""
    data = text.encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def managed_block(text):
    """The part of .gitignore or .gitattributes that startup-os owns, or None."""
    found = BLOCK.findall(text)
    return found[0] if len(found) == 1 else None


def build_lock(manifest_file=HERE / "os-manifest.json", skip=lambda path: False):
    """What this release puts into a startup. `skip` names the paths a startup excludes."""
    data = json.loads(Path(manifest_file).read_text(encoding="utf-8"))
    files, blocks, merge = {}, {}, {}
    for p in data["files"]["os"]:
        if skip(p):
            continue
        text = read_text(TEMPLATE / p)
        if p in data["managed_blocks"]:
            blocks[p] = blob(managed_block(text))
        else:
            files[p] = blob(text)
    for p in data["files"]["merge"]:
        if not skip(p):
            merge[p] = json.loads(read_text(TEMPLATE / p))
    return {"_note": "Written by scaffold.py and os_sync.py. Don't edit it: it is how an update tells your changes from its own.",
            "schema_version": LOCK_SCHEMA, "version": data["version"], "files": files, "blocks": blocks,
            "merge": merge, "manifest": data["files"]}


def write_lock(target, lock):
    text = json.dumps(lock, indent=1, ensure_ascii=False) + "\n"
    dest = Path(target) / LOCK
    if not dest.exists() or read_text(dest) != text:
        dest.write_text(text, encoding="utf-8")


def merged(base, over, path=""):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k not in base and not (path == "tracker" and k in os_config.BACKENDS):
            raise ScaffoldError(f"answers: unknown key {path + '.' if path else ''}{k}")
        nested = isinstance(v, dict) and isinstance(out.get(k), dict) and k != "status_map"
        out[k] = merged(out[k], v, f"{path}.{k}" if path else k) if nested else v
    return out


def build_config(answers):
    """The seed config with the answers on top, checked. Raises ScaffoldError."""
    if not isinstance(answers, dict):
        raise ScaffoldError("answers: not a JSON object")
    seed = json.loads((TEMPLATE / CONFIG).read_text(encoding="utf-8"))
    company = str((answers.get("company") or {}).get("name") or "").strip()
    seed["company"] = {"name": company, "persona": f"{company} PM"}
    seed["founder"]["name"] = ""
    cfg = merged(seed, answers)
    bad = os_config.problems(cfg)
    if bad:
        raise ScaffoldError("answers: " + "; ".join(bad))
    return cfg


def fill(text, values, where):
    def rep(m):
        if m.group(1) not in values:
            raise ScaffoldError(f"{where}: unknown placeholder {m.group(1)}")
        return values[m.group(1)]
    return PLACEHOLDER.sub(rep, text)


def scaffold(answers, target, keep_existing=False):
    """Write the workspace. Returns (written, kept) as lists of paths."""
    target = Path(target).resolve()
    if not target.is_dir():
        raise ScaffoldError(f"{target} is not a folder")
    if target == HERE or HERE in target.parents:
        raise ScaffoldError("the target lies inside startup-os")
    manifest = load_manifest()
    cfg = build_config(answers)
    values = {"company": cfg["company"]["name"], "founder": cfg["founder"]["name"],
              "date": os_config.today(cfg).isoformat()}
    existing = [p for p in [*manifest, LOCK] if (target / p).exists() or (target / p).is_symlink()]
    kept = [p for p in existing if keep_existing and manifest.get(p) == "seed" and p != CONFIG]
    clash = sorted(set(existing) - set(kept))
    if clash:
        raise ScaffoldError("nothing written, these files already exist: " + ", ".join(clash))

    # Render everything first, so an error leaves the target untouched.
    texts = {CONFIG: json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"}
    for p, cls in manifest.items():
        if cls == "seed" and p != CONFIG and p not in kept:
            texts[p] = fill((TEMPLATE / p).read_text(encoding="utf-8"), values, p)
        elif not (TEMPLATE / p).is_file():
            raise ScaffoldError(f"os-manifest.json lists {p}, but template/ does not have it")
    if cfg["dev_repo"]:  # a clone of the product code inside this repo must never be committed
        name = cfg["dev_repo"]["repo"].split("/")[1]
        texts[".gitignore"] = (TEMPLATE / ".gitignore").read_text(encoding="utf-8") + f"\n/{name}/\n"

    written = []
    for p in [CONFIG] + sorted(set(manifest) - {CONFIG} - set(kept)):
        dest = target / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        if p in texts:
            dest.write_text(texts[p], encoding="utf-8")
            shutil.copymode(TEMPLATE / p, dest)
        else:
            shutil.copy(TEMPLATE / p, dest)
        written.append(p)
    write_lock(target, build_lock())
    return written, kept


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the startup workspace into a new repository")
    ap.add_argument("target")
    ap.add_argument("--answers", required=True, help="JSON file with the config values")
    ap.add_argument("--keep-existing", action="store_true", help="keep seed files that already exist")
    a = ap.parse_args(argv)
    try:
        answers = json.loads(Path(a.answers).read_text(encoding="utf-8"))
        written, kept = scaffold(answers, a.target, a.keep_existing)
    except (ScaffoldError, OSError, ValueError) as e:
        print(f"scaffold: {e}", file=sys.stderr)
        return 1
    print(f"scaffold: wrote {len(written)} files to {Path(a.target).resolve()}"
          + (f", kept {len(kept)}: {', '.join(kept)}" if kept else ""))
    print("Next: python3 .claude/state/scripts/health_check.py, then commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
