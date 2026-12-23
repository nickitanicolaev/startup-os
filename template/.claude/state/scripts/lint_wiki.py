#!/usr/bin/env python3
"""lint_wiki.py: automated health check for the wiki layer (wiki/).

Implements deterministic Karpathy checks + work pointer lifecycle checks:
  1. Index catalog (pages on disk vs wiki/index.md; dead index links are HIGH)
  2. Orphans (wiki pages no other page links to; wiki/log.md does not count, the index does)
  3. Frontmatter delimiter present
  4. Pointer coverage (every work/**/*.md outside the pointer-exempt trees has a pointer)
  5. Pointer health (artifact_path present and resolving, artifact_status valid; HIGH)
Deadlines, signals and markers are read by hello_digest.py, not here.
CI runs this with --strict: any HIGH finding fails the build.

Usage:
  python3 .claude/state/scripts/lint_wiki.py [--json] [--strict]
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])

EXCLUDE_FROM_ORPHANS = {
    "wiki/index.md",
    "wiki/log.md",
    "wiki/AGENTS.md",
    "wiki/README.md",
    "wiki/CLAUDE.md",
}

EXCLUDE_FROM_INDEX = {
    "wiki/states/",
    "wiki/pointers/",
    "wiki/templates/",
}

def _shared_exempt():
    """One pointer-exempt list, owned by register_pointer.py (so the generator and the check agree)."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "register_pointer_exempt", Path(__file__).resolve().parent / "register_pointer.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return tuple(mod.EXEMPT)
    except Exception:
        return ("work/research/",)


EXEMPT_POINTER_PREFIXES = _shared_exempt()

LINK_RE = re.compile(r"\]\(([^)\s#]+?\.md)(?:#[^)]*)?\)")


def find_wiki_pages():
    pages = []
    wiki_root = REPO / "wiki"
    if not wiki_root.exists():
        return pages
    for root, dirs, files in os.walk(wiki_root):
        # Exclude archive directories from orphan checks if desired
        for f in files:
            if f.endswith(".md") and not f.startswith("."):
                rel = Path(root, f).relative_to(REPO).as_posix()
                pages.append(rel)
    return sorted(pages)


def check_index_catalog(pages):
    index_path = REPO / "wiki/index.md"
    findings = []
    if not index_path.exists():
        return [{"severity": "high", "type": "missing_index", "msg": "wiki/index.md not found"}]

    content = index_path.read_text(encoding="utf-8")
    
    # Extract relative links like (entities/people/name.md) or [slug](entities/...)
    links = set(re.findall(r"\(([\w\-\.\/]+\.md)\)", content))
    # Normalize links relative to wiki/
    normalized_links = set()
    for link in links:
        if link.startswith("wiki/"):
            normalized_links.add(link)
        else:
            normalized_links.add(f"wiki/{link}")

    # Check for pages missing from index (excluding states, index, log, AGENTS, README, pointers, templates)
    for p in pages:
        if p in EXCLUDE_FROM_ORPHANS or any(p.startswith(prefix) for prefix in EXCLUDE_FROM_INDEX) or p.endswith("/README.md"):
            continue
        if p not in normalized_links:
            findings.append({
                "severity": "medium",
                "type": "unindexed_page",
                "page": p,
                "msg": f"Page {p} exists on disk but is not cataloged in wiki/index.md"
            })

    # Check for dead links in index
    for link in normalized_links:
        if not (REPO / link).exists():
            findings.append({
                "severity": "high",
                "type": "dead_index_link",
                "page": link,
                "msg": f"wiki/index.md points to non-existent file {link}"
            })

    return findings


def check_orphans(pages):
    findings = []
    content_map = {}
    
    # Preload content of all wiki files
    for p in pages:
        file_path = REPO / p
        try:
            content_map[p] = file_path.read_text(encoding="utf-8")
        except Exception:
            content_map[p] = ""

    # Inbound = a markdown link from another page that resolves to this page.
    # wiki/log.md does not count (an append-only history, not navigation); wiki/index.md does.
    from urllib.parse import unquote
    linked = set()
    for other_p, txt in content_map.items():
        if other_p == "wiki/log.md":
            continue
        base = os.path.dirname(other_p)
        for m in LINK_RE.finditer(re.sub(r"```.*?```", "", txt, flags=re.S)):
            target = os.path.normpath(os.path.join(base, unquote(m.group(1))))
            if target != other_p:
                linked.add(target)

    for p in pages:
        if (p in EXCLUDE_FROM_ORPHANS or p.startswith("wiki/states/")
                or p.startswith("wiki/templates/") or p.endswith("/README.md")):
            continue
        if p not in linked:
            findings.append({
                "severity": "low",
                "type": "orphan_page",
                "page": p,
                "msg": f"Page {p} has no inbound link from another wiki page (wiki/log.md not counted)"
            })
    return findings


def check_frontmatter(pages):
    findings = []
    for p in pages:
        if (
            p in {"wiki/index.md", "wiki/log.md", "wiki/README.md", "wiki/AGENTS.md", "wiki/CLAUDE.md"}
            or p.startswith("wiki/templates/")
            or p.endswith("/README.md")
        ):
            continue
        content = (REPO / p).read_text(encoding="utf-8")
        if not content.startswith("---"):
            findings.append({
                "severity": "low",
                "type": "missing_frontmatter",
                "page": p,
                "msg": f"Page {p} lacks YAML frontmatter header"
            })
    return findings


def check_pointer_coverage():
    findings = []
    work_root = REPO / "work"
    if not work_root.exists():
        return findings

    # Gather registered artifact paths
    pointers_dir = REPO / "wiki/pointers"
    registered = set()
    if pointers_dir.exists():
        for f in pointers_dir.glob("*.md"):
            txt = f.read_text(encoding="utf-8")
            m = re.search(r"^artifact_path:\s*([^\s]+)", txt, re.MULTILINE)
            if m:
                registered.add(m.group(1).strip().strip("'\""))
    # A registered folder README covers every doc under that folder . A kit
    # like work/sales/reference/outreach-kit/ has one pointer, not one per page.
    covered_dirs = tuple(p[: -len("README.md")] for p in registered if p.endswith("/README.md"))

    # Scan work/ deliverables
    # Every work/ doc needs a pointer, not only deliverables/. Symlinks are aliases, not docs.
    for root, dirs, files in os.walk(work_root):
        for f in files:
            if not f.endswith(".md") or f in {"README.md", "index.md"}:
                continue
            path = Path(root, f)
            if path.is_symlink():
                continue
            rel = path.relative_to(REPO).as_posix()
            if any(rel.startswith(prefix) for prefix in EXEMPT_POINTER_PREFIXES):
                continue
            if rel not in registered and not rel.startswith(covered_dirs):
                findings.append({
                    "severity": "medium",
                    "type": "unregistered_work_doc",
                    "page": rel,
                    "msg": f"work/ doc {rel} has no wiki/pointers status file (run register_pointer.py)"
                })

    return findings


def check_pointer_health():
    findings = []
    pointers_dir = REPO / "wiki/pointers"
    if not pointers_dir.exists():
        return findings

    valid_statuses = {"in-progress", "validated", "archived"}

    for f in pointers_dir.glob("*.md"):
        if f.name == "README.md":
            continue
        txt = f.read_text(encoding="utf-8")
        rel_pointer = f.relative_to(REPO).as_posix()
        
        m_path = re.search(r"^artifact_path:\s*([^\s]+)", txt, re.MULTILINE)
        m_status = re.search(r"^artifact_status:\s*([^\s]+)", txt, re.MULTILINE)

        if not m_path:
            findings.append({
                "severity": "high",
                "type": "pointer_missing_artifact_path",
                "page": rel_pointer,
                "msg": f"Pointer {rel_pointer} lacks artifact_path in frontmatter"
            })
        else:
            art_path = m_path.group(1).strip().strip("'\"")
            if not (REPO / art_path).exists():
                findings.append({
                    "severity": "high",
                    "type": "pointer_dangling_path",
                    "page": rel_pointer,
                    "msg": f"Pointer {rel_pointer} points to missing artifact: {art_path}"
                })

        if m_status:
            st = m_status.group(1).strip().strip("'\"")
            if st not in valid_statuses:
                findings.append({
                    "severity": "medium",
                    "type": "pointer_invalid_status",
                    "page": rel_pointer,
                    "msg": f"Pointer {rel_pointer} has invalid artifact_status: {st}"
                })
        else:
            findings.append({
                "severity": "medium",
                "type": "pointer_missing_status",
                "page": rel_pointer,
                "msg": f"Pointer {rel_pointer} lacks artifact_status in frontmatter"
            })

    return findings


def run_all_checks():
    pages = find_wiki_pages()
    findings = []
    findings.extend(check_index_catalog(pages))
    findings.extend(check_orphans(pages))
    findings.extend(check_frontmatter(pages))
    findings.extend(check_pointer_coverage())
    findings.extend(check_pointer_health())
    return pages, findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Wiki linter")
    parser.add_argument("--json", action="store_true", help="Output JSON findings")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if high-severity issues found")
    args = parser.parse_args(argv)

    pages, findings = run_all_checks()

    high = [f for f in findings if f.get("severity") == "high"]
    medium = [f for f in findings if f.get("severity") == "medium"]
    low = [f for f in findings if f.get("severity") == "low"]

    if args.json:
        print(json.dumps({
            "total_pages": len(pages),
            "findings_count": len(findings),
            "high_severity": len(high),
            "medium_severity": len(medium),
            "low_severity": len(low),
            "findings": findings
        }, indent=2))
    else:
        print("=== Wiki Lint Summary ===")
        print(f"Pages Scanned: {len(pages)}")
        print(f"Findings: {len(findings)} (High: {len(high)}, Medium: {len(medium)}, Low: {len(low)})\n")

        if high:
            print(f"🔴 HIGH SEVERITY ({len(high)}):")
            for h in high[:10]:
                print(f"  - [{h['type']}] {h['msg']}")
            if len(high) > 10:
                print(f"  ... and {len(high) - 10} more")
            print()

        if medium:
            print(f"🟡 MEDIUM SEVERITY ({len(medium)}):")
            for m in medium[:10]:
                print(f"  - [{m['type']}] {m['msg']}")
            if len(medium) > 10:
                print(f"  ... and {len(medium) - 10} more")
            print()

        if low:
            print(f"🟢 LOW SEVERITY ({len(low)}):")
            for l in low[:10]:
                print(f"  - [{l['type']}] {l['msg']}")
            if len(low) > 10:
                print(f"  ... and {len(low) - 10} more")
            print()

        if not findings:
            print("No findings from the 5 checks (index catalog, orphans, frontmatter delimiter, "
                  "pointer coverage, pointer path + status). Other /lint checks are not covered here.")

    if args.strict and high:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
