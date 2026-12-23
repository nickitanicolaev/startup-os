"""Shared test fixture: a throwaway workspace for a fictional company.

The hooks and scripts under test read their config from the repo they live in, so a test copies
them into a temp folder with its own .claude/os.config.json. Nothing here touches the real repo,
and no test depends on this startup's own config or wiki content.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPTS = ROOT / ".claude/state/scripts"
HOOKS = ROOT / ".claude/hooks"

COMPANY = "Acme Robotics"
FOUNDER = "Ada Example"
DEV_NAME = "acme-app"
DEV_SLUG = f"acme-robotics/{DEV_NAME}"
DEV_ORIGIN = f"https://github.com/{DEV_SLUG}"
PLANE_PROJECT = "-".join(("0" * 8, "0" * 4, "4" + "0" * 3, "8" + "0" * 3, "0" * 11 + "1"))
PERSON = {"name": "Grace Sample", "tokens": ["grace", "sample"]}

CONFIG = {
    "schema_version": 1,
    "company": {"name": COMPANY, "persona": "Acme PM"},
    "founder": {"name": FOUNDER, "email": "ada@example.com", "pronouns": "she/her"},
    "timezone": "UTC",
    "protected_people": [PERSON],
    "dev_repo": {"repo": DEV_SLUG, "branch": "main", "authors": ["Lin Dev"]},
    "tracker": {"backend": "inhouse"},
}


def write_config(repo, **over):
    """Write a valid config; keyword arguments replace top-level keys."""
    p = Path(repo) / ".claude/os.config.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({**CONFIG, **over}), encoding="utf-8")
    return p


def workspace(path, **over):
    """A folder with the OS hooks and scripts plus a fictional config. Returns its real path."""
    path = Path(path)
    skip = shutil.ignore_patterns("__pycache__", "tests", "local_*.py")
    shutil.copytree(HOOKS, path / ".claude/hooks", ignore=skip, dirs_exist_ok=True)
    shutil.copy(HOOKS / "local_hooks.py", path / ".claude/hooks/local_hooks.py")
    shutil.copytree(SCRIPTS, path / ".claude/state/scripts", ignore=skip, dirs_exist_ok=True)
    write_config(path, **over)
    return path.resolve()


def load(script, repo):
    """Import a script bound to `repo`: scripts read OS_REPO once, when they are imported. The
    scripts it imports in turn are dropped first, so they bind to the same repo."""
    os.environ["OS_REPO"] = str(repo)
    for name in ("dev_repo", "tasks", "tracker", "tracker_remote"):
        sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location(f"{script}_{abs(hash(str(repo)))}", SCRIPTS / f"{script}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_hook(repo, name, payload, cwd=None, env=None, timeout=20):
    """Run a hook of the workspace the way Claude Code does. Returns the completed process."""
    e = {k: v for k, v in os.environ.items() if k not in ("OS_DEV_REPO", "OS_REPO")}
    e.update(env or {})
    raw = payload if isinstance(payload, bytes) else (
        payload.encode() if isinstance(payload, str) else json.dumps(payload).encode())
    return subprocess.run([sys.executable, str(Path(repo) / f".claude/hooks/{name}.py")], input=raw,
                          capture_output=True, cwd=cwd, env=e, timeout=timeout)


def decision(proc):
    """allow | ask | deny from a hook's output."""
    out = proc.stdout.decode()
    return json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out.strip() else "allow"
