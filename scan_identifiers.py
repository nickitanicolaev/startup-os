#!/usr/bin/env python3
"""scan_identifiers.py: fail when a file holds something that identifies a person or a machine.

Usage: python3 scan_identifiers.py [REPO] [--manifest os-manifest.json]
REPO is a git repository: startup-os itself (default) or a scaffolded startup. Tracked files and
new files that are not ignored are scanned, contents and paths.

Findings:
  email        an address outside example.com
  uuid         a UUID outside tests/fixtures/
  home-path    a path in someone's home folder (Linux or Windows)
  placeholder  two opening braces in a file that the manifest does not class as `seed`
  binary       a file that is not UTF-8 text

It knows no company names, so it is safe to publish. A clean scan does not prove that a file is
free of company data: maintainers also scan against a private list before each commit.
Prints file, line and kind, never the text it found. Exit 0 clean, 1 findings, 2 cannot scan.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@(?!(?:[A-Za-z0-9-]+\.)*example\.com(?![\w.-]*\w))[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),
    ("uuid", re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}(?![0-9a-fA-F])")),
    ("home-path", re.compile(r"/home/[A-Za-z0-9_]|/Users/[A-Za-z0-9_]|[A-Za-z]:[\\/]+Users[\\/]")),
]
PLACEHOLDER = "{" * 2
FIXTURES = "tests/fixtures/"


def tracked(repo):
    p = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                       capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip() or "git ls-files failed")
    names = {n for n in p.stdout.decode("utf-8", "surrogateescape").split("\0") if n}
    return sorted(n for n in names if (repo / n).is_file())


def no_placeholder_paths(manifest, prefix):
    data = json.loads(Path(manifest).read_text(encoding="utf-8"))
    return {prefix + p for cls in ("os", "merge") for p in data["files"][cls]}


def scan(repo, manifest):
    repo = Path(repo)
    prefix = "template/" if (repo / "template").is_dir() and (repo / "os-manifest.json").exists() else ""
    strict = no_placeholder_paths(manifest, prefix)
    names = tracked(repo)
    if not names:
        raise RuntimeError("no files to scan")
    out = []
    for name in names:
        for kind, rx in PATTERNS:
            if rx.search(name):
                out.append((name, 0, kind))
        try:
            text = (repo / name).read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            text = "\0"
        if "\0" in text:
            out.append((name, 0, "binary"))
            continue
        for n, line in enumerate(text.split("\n"), 1):
            for kind, rx in PATTERNS:
                if rx.search(line) and not (kind == "uuid" and name.startswith(FIXTURES)):
                    out.append((name, n, kind))
            if name in strict and PLACEHOLDER in line:
                out.append((name, n, "placeholder"))
    return names, out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find emails, UUIDs, home paths, leftover placeholders and binaries")
    ap.add_argument("repo", nargs="?", default=str(HERE))
    ap.add_argument("--manifest", default=str(HERE / "os-manifest.json"))
    a = ap.parse_args(argv)
    try:
        names, found = scan(a.repo, a.manifest)
    except (OSError, ValueError, KeyError, RuntimeError) as e:
        print(f"scan_identifiers: cannot scan: {e}", file=sys.stderr)
        return 2
    for name, line, kind in found:
        print(f"{name}:{line}: {kind}" if line else f"{name}: {kind}")
    print(f"scan_identifiers: {len(names)} files, {len(found)} findings")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
