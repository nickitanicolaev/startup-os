#!/usr/bin/env python3
"""goodbye_reconcile.py: deterministic pre-compute for the /goodbye reconciliation step.

Status: ASSISTIVE REPORT (see hello_digest.py). READ-ONLY: it writes nothing, and the LLM
keeps propose-and-confirm.

Fail-closed contract: a git or input failure prints an ERROR banner, never says "clean", and
exits 2 so the skill's fallback fires.

Session scoping: if /hello's cache (.claude/state/last_digest.json) exists and is same-day,
paths that were ALREADY dirty at /hello are labeled "pre-existing at /hello (possibly another
session's)" and excluded from gap checks; only session-scoped changes drive log/catalog gap
proposals. Without a valid baseline the whole tree is checked and that limitation is stated.

Reports: session wiki diff (porcelain -z: renames + spaces + two-column
statuses handled), wiki/log.md coverage gaps, wiki/index.md count drift
(missing headers are errors, not "no drift"), catalog-bullet gaps
(incl. rename old-path stale bullets).

Usage: python3 .claude/state/scripts/goodbye_reconcile.py
       [--json] [--date YYYY-MM-DD] [--no-baseline]
Tests: tests/test_scripts.py (env OS_REPO overrides repo root).
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os_config  # noqa: E402

SCRIPT_VERSION = "2.0"
REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
TZ = os_config.tz(os_config.load(REPO)[0])

# index section header -> (folder, recursive). Counting rule: *.md files,
# README.md excluded; non-recursive globs naturally exclude archive subdirs.
SECTIONS = {
    "People": ("wiki/entities/people", False),
    "Companies": ("wiki/entities/companies", False),
    "Vendors": ("wiki/entities/vendors", False),
    "Concepts": ("wiki/concepts", True),
    "Decisions": ("wiki/decisions", False),
    "Signals": ("wiki/signals", False),
    "Meetings": ("wiki/meetings", False),
    "Phases": ("wiki/phases", False),
    "Overviews": ("wiki/overviews", False),
    "States": ("wiki/states", False),
    "Sources": ("wiki/sources", False),
    "Synthesis": ("wiki/synthesis", True),
}

BOOKKEEPING = {"wiki/log.md", "wiki/index.md"}
EXCLUDE_FROM_CATALOG = ("wiki/pointers/", "wiki/templates/", "wiki/states/")

ERRORS = []  # any entry -> exit 2, no "clean" language


def err(msg):
    ERRORS.append(msg)


def run(cmd, cwd=None, timeout=60):
    try:
        p = subprocess.run(cmd, cwd=str(cwd or REPO), capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr.strip()
    except (subprocess.TimeoutExpired, OSError) as e:
        return -1, "", str(e)


def parse_porcelain_z(raw):
    """git status --porcelain=v1 -z entries -> [{x, y, path, old_path}].
    Handles renames (old path retained), spaces (no quoting in -z), and
    all two-column statuses."""
    toks, out, i = raw.split("\0"), [], 0
    while i < len(toks):
        t = toks[i]
        if len(t) < 4:
            i += 1
            continue
        xy, path = t[:2], t[3:]
        entry = {"x": xy[0], "y": xy[1], "path": path, "old_path": None}
        if "R" in xy or "C" in xy:
            i += 1
            entry["old_path"] = toks[i] if i < len(toks) else None
        out.append(entry)
        i += 1
    return out


def classify(e):
    """One porcelain entry -> semantic change rows (a rename yields both an
    'added' new path and a 'deleted' old path)."""
    xy = e["x"] + e["y"]
    rows = []
    if e["old_path"]:
        rows.append({"kind": "added", "path": e["path"], "status": xy,
                     "renamed_from": e["old_path"]})
        rows.append({"kind": "deleted", "path": e["old_path"], "status": xy,
                     "renamed_to": e["path"]})
        return rows
    if "?" in xy or "A" in xy:
        kind = "added"
    elif "D" in xy:
        kind = "deleted"
    else:
        kind = "modified"
    rows.append({"kind": kind, "path": e["path"], "status": xy})
    return rows


def wiki_diff():
    rc, out, stderr = run(["git", "status", "--porcelain=v1", "-z",
                           "--", "wiki/"])
    if rc != 0:
        err(f"git status failed: {stderr or rc} — diff UNAVAILABLE, "
            f"reconciliation cannot run")
        return None
    changes = []
    for e in parse_porcelain_z(out):
        changes.extend(classify(e))
    return changes


def diff_base():
    """Base for committed wiki changes, so a session that commits mid-way is still seen.
    Order: merge-base with origin/main, then the /hello repo_head, then none (working tree only)."""
    rc, out, _ = run(["git", "merge-base", "origin/main", "HEAD"])
    if rc == 0 and out.strip():
        return out.strip(), f"committed changes since merge-base with origin/main ({out.strip()[:7]})"
    cache = REPO / ".claude/state/last_digest.json"
    try:
        head = (json.loads(cache.read_text(encoding="utf-8")).get("repo_head") or "").strip()
    except (OSError, ValueError):
        head = ""
    if head and run(["git", "cat-file", "-e", head])[0] == 0:
        return head, f"committed changes since the /hello repo_head ({head[:7]})"
    return None, "working tree only (no merge-base with origin/main, no /hello repo_head)"


def parse_name_status_z(raw):
    """git diff --name-status -z output -> change rows shaped like classify() output."""
    toks, rows, i = [t for t in raw.split("\0")], [], 0
    while i < len(toks):
        st = toks[i]
        if not st:
            i += 1
            continue
        if st[0] in "RC" and i + 2 < len(toks):
            old, new = toks[i + 1], toks[i + 2]
            rows.append({"kind": "added", "path": new, "status": "C" + st[0], "renamed_from": old})
            rows.append({"kind": "deleted", "path": old, "status": "C" + st[0], "renamed_to": new})
            i += 3
            continue
        if i + 1 >= len(toks):
            break
        kind = {"A": "added", "D": "deleted"}.get(st[0], "modified")
        rows.append({"kind": kind, "path": toks[i + 1], "status": "C" + st[0]})
        i += 2
    return rows


def committed_changes(base):
    rc, out, _ = run(["git", "diff", "--name-status", "-z", base, "HEAD", "--", "wiki/"])
    return parse_name_status_z(out) if rc == 0 else []


def load_baseline(today):
    """Same-day /hello cache -> set of paths already dirty at /hello."""
    cache = REPO / ".claude/state/last_digest.json"
    if not cache.exists():
        return None, "no /hello cache found (.claude/state/last_digest.json)"
    try:
        d = json.loads(cache.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"cache unreadable: {e}"
    if d.get("date") != today.isoformat():
        return None, f"cache dated {d.get('date')}, not today"
    dirty = d.get("wiki_dirty_at_start")
    if dirty is None:
        return None, "cache has no wiki_dirty_at_start (pre-v2 cache)"
    return set(dirty), (f"baseline from /hello cache generated "
                        f"{d.get('generated_at', '?')}")


def relevant_md(c):
    return c["path"].endswith(".md") and c["path"] not in BOOKKEEPING


def log_coverage(changes, today):
    logp = REPO / "wiki/log.md"
    if not logp.exists():
        err("wiki/log.md missing — coverage check cannot run")
        return {"error": "wiki/log.md missing"}
    text = logp.read_text(encoding="utf-8")
    todays, keep = [], False
    for line in text.splitlines():
        m = re.match(r"^## \[(\d{4}-\d{2}-\d{2})\]", line)
        if m:
            keep = m.group(1) == today.isoformat()
        if keep:
            todays.append(line)
    todays_text = "\n".join(todays)
    covered, gaps = [], []
    for c in changes:
        if not relevant_md(c) or c["kind"] == "deleted":
            continue
        name = Path(c["path"]).name
        (covered if (name in todays_text or c["path"] in todays_text)
         else gaps).append(c["path"])
    return {"todays_entry_count":
            len(re.findall(r"^## \[", todays_text, re.M)),
            "covered": covered, "gaps": gaps}


def count_section(folder, recursive):
    base = REPO / folder
    if not base.exists():
        return None
    files = (base.rglob("*.md") if recursive else base.glob("*.md"))
    return len([p for p in files if p.name != "README.md"])


def index_counts():
    idx = REPO / "wiki/index.md"
    if not idx.exists():
        err("wiki/index.md missing — count check cannot run")
        return {"error": "wiki/index.md missing"}
    text = idx.read_text(encoding="utf-8")
    results, drift, problems = [], [], []
    for section, (folder, recursive) in SECTIONS.items():
        m = re.search(rf"^## {re.escape(section)} \((\d+)", text, re.M)
        header_n = int(m.group(1)) if m else None
        actual_n = count_section(folder, recursive)
        row = {"section": section, "header": header_n, "on_disk": actual_n}
        results.append(row)
        if header_n is None:
            row["note"] = "header not found / not N-countable"
            problems.append(f"§{section}: header missing or not "
                            f"N-countable — verify by hand")
        elif actual_n is None:
            row["note"] = f"folder {folder} missing"
            problems.append(f"§{section}: folder {folder} missing")
        elif header_n != actual_n:
            drift.append(row)
    return {"sections": results, "drift": drift, "problems": problems}


def catalog_gaps(changes):
    idx = REPO / "wiki/index.md"
    if not idx.exists():
        return {"error": "wiki/index.md missing"}
    text = idx.read_text(encoding="utf-8")
    missing, stale = [], []
    for c in changes:
        if not relevant_md(c) or any(c["path"].startswith(prefix) for prefix in EXCLUDE_FROM_CATALOG):
            continue
        name = Path(c["path"]).name
        cited = name in text or c["path"].replace("wiki/", "") in text
        if c["kind"] == "added" and not cited:
            missing.append(c["path"]
                           + (f" (renamed from {c['renamed_from']})"
                              if c.get("renamed_from") else ""))
        elif c["kind"] == "deleted" and cited:
            stale.append(c["path"]
                         + (f" (renamed to {c['renamed_to']})"
                            if c.get("renamed_to") else ""))
    return {"missing_bullets": missing, "stale_bullets": stale}


def render_md(d):
    L = [f"# /goodbye reconcile — {d['date']} (script v{SCRIPT_VERSION}, "
         f"assistive report)", ""]

    if d["errors"]:
        L.append(f"## ✖ ERRORS ({len(d['errors'])}) — reconciliation "
                 f"INCOMPLETE, do not treat as clean")
        for e in d["errors"]:
            L.append(f"- {e}")
        L.append("")

    L.append(f"## Baseline — {d['baseline_note']}")
    L.append(f"- Diff base: {d.get('diff_base_note', 'n/a')}")
    L.append("")

    sess, pre = d.get("session_changes", []), d.get("pre_existing", [])
    L.append(f"## Session wiki diff — {len(sess)} session-scoped change(s)"
             + (f" + {len(pre)} pre-existing at /hello" if pre else ""))
    for c in sess:
        extra = (f" (renamed from {c['renamed_from']})"
                 if c.get("renamed_from") else "")
        L.append(f"- [{c['status']}] {c['kind']}: {c['path']}{extra}")
    if not sess and not d["errors"]:
        L.append("- (no session-scoped wiki changes — skip Step 3.6 "
                 "gap proposals)")
    if pre:
        L.append("- Pre-existing at /hello (possibly another session's — "
                 "do NOT propose entries for these):")
        for c in pre:
            L.append(f"  - [{c['status']}] {c['kind']}: {c['path']}")

    lc = d.get("log_coverage", {})
    if "error" in lc:
        L += ["", f"## Log coverage — ✖ {lc['error']}"]
    else:
        L += ["", f"## Log coverage — {lc.get('todays_entry_count', 0)} "
                  f"entry(ies) dated today; {len(lc.get('gaps', []))} gap(s) "
                  f"(session-scoped only)"]
        for p in lc.get("gaps", []):
            L.append(f"- ⚠ log gap: {p} changed but no today-entry "
                     f"mentions it")
        if not lc.get("gaps") and sess:
            L.append("- all session-scoped wiki changes covered by "
                     "today's entries")

    ic = d.get("index_counts", {})
    if "error" in ic:
        L += ["", f"## Index counts — ✖ {ic['error']}"]
    else:
        L += ["", f"## Index counts — {len(ic.get('drift', []))} drift(s) "
                  f"across {len(ic.get('sections', []))} sections"]
        for r in ic.get("drift", []):
            L.append(f"- ⚠ §{r['section']}: header says {r['header']}, "
                     f"on disk {r['on_disk']} "
                     f"({r['on_disk'] - r['header']:+d})")
        for p in ic.get("problems", []):
            L.append(f"- ✖ {p}")
        if not ic.get("drift") and not ic.get("problems"):
            L.append("- all section headers match folder counts")

    cg = d.get("catalog_gaps", {})
    if "error" not in cg:
        L += ["", f"## Catalog bullets — "
                  f"{len(cg.get('missing_bullets', []))} missing, "
                  f"{len(cg.get('stale_bullets', []))} stale "
                  f"(session-scoped only)"]
        for p in cg.get("missing_bullets", []):
            L.append(f"- ⚠ new file with no index bullet: {p}")
        for p in cg.get("stale_bullets", []):
            L.append(f"- ⚠ deleted file still cited in index: {p}")
        if not cg.get("missing_bullets") and not cg.get("stale_bullets"):
            L.append("- no catalog gaps detected")

    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--date", help="override today (YYYY-MM-DD, testing)")
    ap.add_argument("--no-baseline", action="store_true",
                    help="skip the /hello-cache session baseline")
    args = ap.parse_args(argv)
    ERRORS.clear()
    today = (datetime.strptime(args.date, "%Y-%m-%d").date()
             if args.date else datetime.now(TZ).date())

    changes = wiki_diff()
    base_note = "not computed (working-tree diff unavailable)"
    if changes is not None:
        base, base_note = diff_base()
        if base:
            seen = {c["path"] for c in changes}
            changes.extend(c for c in committed_changes(base) if c["path"] not in seen)
    baseline, note = ((None, "baseline disabled (--no-baseline)")
                      if args.no_baseline else load_baseline(today))
    if baseline is None and not args.no_baseline:
        note = (f"{note} — checking the WHOLE working tree; some changes "
                f"may belong to another session")

    session_changes, pre_existing = [], []
    for c in (changes or []):
        bucket_path = c.get("renamed_from") or c["path"]
        if baseline is not None and (c["path"] in baseline
                                     or bucket_path in baseline):
            pre_existing.append(c)
        else:
            session_changes.append(c)

    report = {
        "date": today.isoformat(),
        "generated_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "script_version": SCRIPT_VERSION,
        "baseline_note": note,
        "diff_base_note": base_note,
        "session_changes": session_changes,
        "pre_existing": pre_existing,
        "log_coverage": (log_coverage(session_changes, today)
                         if changes is not None else {"error": "no diff"}),
        "index_counts": index_counts(),
        "catalog_gaps": (catalog_gaps(session_changes)
                         if changes is not None else {"error": "no diff"}),
    }
    report["errors"] = list(ERRORS)

    print(json.dumps(report, indent=2) if args.json else render_md(report))
    if ERRORS:
        print("\n[exit 2] error(s) above — reconciliation incomplete; "
              "/goodbye should fall back and tell the founder.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
