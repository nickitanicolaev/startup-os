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
It never commits, never uses the network and never writes outside TARGET.
"""
import argparse
import copy
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "template"
CONFIG = ".claude/os.config.json"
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
    existing = [p for p in manifest if (target / p).exists() or (target / p).is_symlink()]
    kept = [p for p in existing if keep_existing and manifest[p] == "seed" and p != CONFIG]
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
