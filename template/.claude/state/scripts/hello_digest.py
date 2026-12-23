#!/usr/bin/env python3
"""hello_digest.py: deterministic pre-compute for the /hello ritual.

Status: ASSISTIVE REPORT, not an oracle. Trust it over hand re-derivation, but treat its
flags as candidates to verify, not verdicts.

Fail-closed contract: any critical input or git failure is printed under ## Warnings, BLOCKS
the cache write, and exits 1 so the /hello skill's fallback fires. Zero counts are never
silently produced from failed inputs.

READ-ONLY on the wiki. Only writes: the JSON cache at .claude/state/last_digest.json (atomic;
skipped on --no-cache, --date, or any critical warning). Only network action: `git fetch` on
the dev repo named in .claude/os.config.json (skip with --no-fetch; `off` when there is none).

Sections: state-page freshness, pending decisions (structured-deadline aging + drift flags),
active signals (FULL list + 7d hot window + >=14d stale), commitments date math (past-due /
<=2d / <=7d / external chase), task ages + staleness, recent ship (fetch verdict + 7-day
log), lint-due (unique added raw/ paths + weekly cadence), session reliability trend,
founder-attention weekly check.

The LLM keeps the judgment surface: narrative rewrites, ranking nuance, contradiction
spotting, "still operationally hot" and "no linked resolving decision" calls.

Deadline semantics: a pending decision is only date-checked when `decision_deadline_date:`
exists (preferred, structured) or `decision_deadline:` LEADS with YYYY-MM-DD. A narrative
deadline with an embedded incidental date is reported as narrative text, never as a past-due
flag.

Usage: python3 .claude/state/scripts/hello_digest.py
       [--json] [--no-fetch] [--no-cache] [--date YYYY-MM-DD]
Runs from any directory (the repo root comes from this file's location).
Tests: tests/test_scripts.py (env OS_REPO overrides the repo root,
OS_DEV_REPO the dev-repo checkout).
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
import dev_repo  # noqa: E402
import os_config  # noqa: E402

SCRIPT_VERSION = "2.0"
REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])
CONFIG, CONFIG_ERROR = os_config.load(REPO)
TZ = os_config.tz(CONFIG)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

STATE_PAGES = [
    "current-sprint.md",
    "pending-decisions.md",
    "active-blockers.md",
    "hot-signals.md",
    "active-tasks.md",
    "commitments.md",
]

WARNINGS = []  # strings; "CRITICAL: ..." entries block cache + force exit 1


def warn(msg, critical=False):
    WARNINGS.append(("CRITICAL: " if critical else "") + msg)


# ---------- helpers ----------

def parse_frontmatter(path):
    """Flat key: value parser for the first --- block. No YAML dependency."""
    fm = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return fm
    if not lines or lines[0].strip() != "---":
        return fm
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            v = m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]  # quoted YAML scalar (titles and values that contain ': ')
            fm[m.group(1)] = v
    return fm


def first_date(text):
    """First YYYY-MM-DD in a string, as date, or None."""
    if not text:
        return None
    m = DATE_RE.search(text)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(0), "%Y-%m-%d").date()
    except ValueError:
        return None


def leading_date(text):
    """Date only when the string LEADS with one (optionally ~/quoted).
    Guards against narrative fields with embedded incidental dates."""
    if not text:
        return None
    m = re.match(r"""^["'\s~]*(\d{4}-\d{2}-\d{2})""", text)
    return first_date(m.group(1)) if m else None


def days_ago(d, today):
    return (today - d).days if d else None


def md_table(text, section_heading, required, label):
    """Header-aware table parse: rows as dicts keyed by lowercased column
    name. A header with no rows is an empty table, not a problem. Emits
    warnings on a missing section, table or column, and on unparseable rows."""
    lines, in_section, table = text.splitlines(), False, []
    for line in lines:
        if section_heading in line:
            in_section = True
            continue
        if in_section and line.strip().startswith("#"):
            break
        if in_section and line.strip().startswith("|"):
            table.append([c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
        elif in_section and table:
            break
    if not in_section:
        warn(f"{label}: section '{section_heading}' not found", critical=True)
        return []
    if len(table) < 2:  # header + separator
        warn(f"{label}: table under '{section_heading}' missing", critical=True)
        return []
    header = [h.lower() for h in table[0]]
    missing = [c for c in required if c.lower() not in header]
    if missing:
        warn(f"{label}: required column(s) {missing} not in header {header}",
             critical=True)
        return []
    idx = {h: i for i, h in enumerate(header)}
    rows = []
    for cells in table[2:]:
        if len(cells) < len(header):
            continue
        rows.append({h: cells[i] for h, i in idx.items()})
    if table[2:] and not rows:
        warn(f"{label}: table present but zero rows parsed", critical=True)
    return rows


def run(cmd, cwd=None, timeout=60):
    try:
        p = subprocess.run(cmd, cwd=str(cwd or REPO), capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr.strip()
    except (subprocess.TimeoutExpired, OSError) as e:
        return -1, "", str(e)


_real_run = run


def parse_porcelain_z(raw):
    """git status --porcelain=v1 -z entries -> [{x, y, path, old_path}]."""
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


# ---------- sections ----------

def state_freshness(today):
    out = []
    for name in STATE_PAGES + ["founder-attention.md"]:
        p = REPO / "wiki/states" / name
        if not p.exists():
            out.append({"page": name, "error": "missing"})
            warn(f"state page missing: wiki/states/{name}", critical=True)
            continue
        fm = parse_frontmatter(p)
        d = first_date(fm.get("last_refresh", ""))
        if d is None:
            warn(f"state page {name}: last_refresh unparseable")
        out.append({"page": name,
                    "last_refresh": d.isoformat() if d else None,
                    "age_days": days_ago(d, today)})
    return out


def decisions(today):
    ddir = REPO / "wiki/decisions"
    if not ddir.is_dir():
        warn("wiki/decisions/ missing", critical=True)
        return {"counts_by_status": {}, "pending": []}
    pending, counts = [], {}
    for p in sorted(ddir.glob("*.md")):
        fm = parse_frontmatter(p)
        status = fm.get("decision_status", "(none)")
        counts[status] = counts.get(status, 0) + 1
        if status != "pending":
            continue
        raised = first_date(fm.get("raised") or fm.get("created", ""))
        deadline_raw = fm.get("decision_deadline", "")
        structured = fm.get("decision_deadline_date", "")
        deadline, kind = None, None
        if structured:
            deadline, kind = leading_date(structured), "structured"
            if not deadline:
                warn(f"decisions: {p.stem} decision_deadline_date "
                     f"'{structured}' has no leading YYYY-MM-DD")
        elif deadline_raw:
            deadline = leading_date(deadline_raw)
            kind = "leading-date" if deadline else "narrative"
        blocks = fm.get("blocks", "").strip("[]").strip()
        default = fm.get("default_if_no_decision", "").strip()
        flags = []
        if deadline and deadline < today:
            if default:
                flags.append(f"deadline PAST ({deadline.isoformat()}) -> default applies: {default[:80]}; confirm")
            else:
                flags.append(f"deadline PAST ({deadline.isoformat()}, {kind}); no default set")
        if not deadline:
            flags.append("undated (narrative deadline)" if deadline_raw else "undated")
        if not deadline_raw and not structured and not blocks:
            flags.append("drift-risk: no deadline, no blocks")
        # Every pending decision needs a default, dated or not (wiki/AGENTS.md §5).
        if not default and not (deadline and deadline < today):
            flags.append("no default_if_no_decision")
        pending.append({
            "slug": p.stem,
            "title": fm.get("title", p.stem),
            "pending_days": days_ago(raised, today),
            "deadline_date": deadline.isoformat() if deadline else None,
            "deadline_kind": kind,
            "deadline_raw": deadline_raw or None,
            "blocks": blocks or None,
            "default_if_no_decision": default or None,
            "flags": flags,
        })
    pending.sort(key=lambda d: -(d["pending_days"] or 0))
    return {"counts_by_status": counts, "pending": pending}


def signals(today):
    sdir = REPO / "wiki/signals"
    if not sdir.is_dir():
        warn("wiki/signals/ missing", critical=True)
        return {"active_total": 0, "by_severity": {}, "hot_7d": [],
                "stale_14d_count": 0, "ttl_expired_count": 0, "all_active": []}
    active, tiers = [], {}
    # Default TTL in days by severity if not explicitly specified in frontmatter
    default_ttl_by_sev = {
        "critical": 90,
        "high": 45,
        "medium": 30,
        "low": 21,
    }
    for p in sorted(sdir.glob("*.md")):
        fm = parse_frontmatter(p)
        if fm.get("signal_status") != "active":
            continue
        surfaced = first_date(fm.get("surfaced") or fm.get("created", ""))
        # `reviewed:` restarts the TTL clock when the founder keeps a signal active.
        reviewed = first_date(fm.get("reviewed", ""))
        clock = max(d for d in (surfaced, reviewed) if d) if (surfaced or reviewed) else None
        age = days_ago(surfaced, today)
        ttl_age = days_ago(clock, today)
        if age is None:
            warn(f"signals: {p.stem} has no parseable surfaced/created date")
        sev = fm.get("severity", "(none)")
        tiers[sev] = tiers.get(sev, 0) + 1

        # Explicit ttl_days or fallback to severity baseline
        ttl_raw = fm.get("ttl_days")
        try:
            ttl_days = int(ttl_raw) if ttl_raw else default_ttl_by_sev.get(sev.lower(), 45)
        except ValueError:
            ttl_days = default_ttl_by_sev.get(sev.lower(), 45)

        ttl_expired = ttl_age is not None and ttl_age > ttl_days

        # Recency tiering
        if age is None:
            tier = "unknown"
        elif age <= 7:
            tier = "hot"
        elif age <= 30:
            tier = "recent"
        elif age <= 60:
            tier = "aging"
        else:
            tier = "dormant"

        active.append({
            "slug": p.stem,
            "severity": sev,
            "surfaced": surfaced.isoformat() if surfaced else None,
            "age_days": age,
            "tier": tier,
            "ttl_days": ttl_days,
            "reviewed": reviewed.isoformat() if reviewed else None,
            "ttl_expired": ttl_expired,
            "hot_window_7d": age is not None and age <= 7,
            "stale_14d": age is not None and age >= 14,
        })
    active.sort(key=lambda s: (s["age_days"] if s["age_days"] is not None else 999))
    return {
        "active_total": len(active),
        "by_severity": tiers,
        "hot_7d": [s for s in active if s["hot_window_7d"]],
        "stale_14d_count": sum(1 for s in active if s["stale_14d"]),
        "ttl_expired_count": sum(1 for s in active if s["ttl_expired"]),
        "all_active": active,
    }


def commitments(today):
    p = REPO / "wiki/states/commitments.md"
    if not p.exists():
        warn("wiki/states/commitments.md missing", critical=True)
        return {"open": [], "flagged": [], "undated": []}
    rows = md_table(p.read_text(encoding="utf-8"), "### Open commitments",
                    ["commitment", "owner", "made", "due", "status"],
                    "commitments")
    out, undated = [], []
    for r in rows:
        made, due = first_date(r["made"]), first_date(r["due"])
        owner, status, due_s = r["owner"], r["status"], r["due"]
        external = "(external)" in owner.lower()
        no_chase = ("no-chase" in status.lower()
                    or "passive-wait" in status.lower()
                    or "passive-wait" in due_s.lower())
        flags = []
        if due and due < today:
            flags.append(f"PAST DUE ({due.isoformat()})")
        elif due and (due - today).days <= 2:
            flags.append(f"due <=2d ({due.isoformat()})")
        elif due and (due - today).days <= 7:
            flags.append(f"due <=7d ({due.isoformat()}, {(due - today).days}d)")
        if (external and not due and not no_chase and made
                and days_ago(made, today) > 3):
            flags.append(f"external chase {days_ago(made, today)}d -> escalate?")
        if not due and due_s and not re.search(r"none|conditional|n/?a",
                                               due_s, re.I):
            undated.append({"commitment": r["commitment"][:60],
                            "due_raw": due_s})
        out.append({
            "commitment": r["commitment"][:90],
            "owner": owner,
            "made": made.isoformat() if made else None,
            "made_age_days": days_ago(made, today),
            "due": due.isoformat() if due else None,
            "due_raw": due_s or None,
            "flags": flags,
        })
    if undated:
        warn(f"commitments: {len(undated)} open row(s) with non-date Due "
             f"values (no date math applied) — e.g. "
             f"'{undated[0]['due_raw']}'")
    return {"open": out, "flagged": [c for c in out if c["flags"]],
            "undated": undated}


def tasks_view(today):
    p = REPO / "wiki/states/active-tasks.md"
    if not p.exists():
        warn("wiki/states/active-tasks.md missing", critical=True)
        return {"active": [], "stale": []}
    rows = md_table(p.read_text(encoding="utf-8"), "### Active",
                    ["id", "status", "opened"], "tasks")
    out = []
    for r in rows:
        opened = first_date(r["opened"])
        age = days_ago(opened, today)
        stale = (age is not None and age >= 7
                 and re.match(r"todo|in[ -]progress|blocked", r["status"], re.I) is not None)
        out.append({"id": re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", r["id"]), "title": r.get("title", ""),
                    "status": r["status"], "age_days": age, "stale_7d": stale})
    return {"active": out, "stale": [t for t in out if t["stale_7d"]]}


def _dev_run(cmd, timeout=60):
    # Late-bound so tests can stub the module-level run(). Fetches go through
    # dev_repo.default_run, which stops git with SIGTERM on timeout (no stale locks).
    if run is _real_run and "fetch" in cmd:
        rc, out, err = dev_repo.default_run(cmd, timeout=timeout)
        return rc, out, err
    return run(cmd, timeout=timeout)


def recent_ship(do_fetch):
    """Last 7 days of the dev repo's branch."""
    if not dev_repo.DEV:
        return {"off": True, "path": None, "fetch_verdict": "OFF (no dev repo configured)",
                "cache_timestamp": "n/a", "commits_7d": 0, "log": []}
    sub = dev_repo.find(REPO, run=_dev_run)
    if sub is None:
        warn(f"{dev_repo.NAME} checkout not found — Recent ship unavailable "
             f"({dev_repo.MISSING_HINT})")
        return {"error": "dev repo checkout not found", "path": None,
                "fetch_verdict": "N/A (no checkout)",
                "cache_timestamp": "n/a", "commits_7d": 0, "log": []}
    verdict = "SKIPPED (--no-fetch)"
    if do_fetch:
        ok, verdict = dev_repo.fetch_main(sub, run=_dev_run)
        if not ok:
            warn(f"dev repo fetch {verdict} — Recent ship may be stale "
                 f"(see cache timestamp)")
    rc, log, err = run(["git", "-C", str(sub), "log", f"origin/{dev_repo.BRANCH}",
                        "--since=7 days ago",
                        "--format=%h %ad %s (%an)", "--date=short"])
    if rc != 0:
        warn(f"dev repo git log failed: {err or rc}", critical=True)
        return {"error": f"git log failed: {err}", "path": str(sub),
                "fetch_verdict": verdict,
                "cache_timestamp": "n/a", "commits_7d": 0, "log": []}
    fh = dev_repo.fetch_head(sub, run=_dev_run)
    ts = (datetime.fromtimestamp(fh.stat().st_mtime, TZ)
          .strftime("%Y-%m-%d %H:%M") if fh and fh.exists() else "unknown")
    commits = [c for c in log.splitlines() if c.strip()]
    return {"path": str(sub), "fetch_verdict": verdict, "cache_timestamp": ts,
            "commits_7d": len(commits), "log": commits[:40]}


def lint_due(today):
    # wiki/log.md + its archived parts; take the most recent lint date.
    last = None
    for logp in [REPO / "wiki/log.md"] + sorted((REPO / "archive").glob("wiki-log-*.md")):
        if logp.exists():
            for m in re.finditer(r"^## \[(\d{4}-\d{2}-\d{2})\] lint",
                                 logp.read_text(encoding="utf-8"), re.M):
                last = max(last or m.group(1), m.group(1))
    if not last:
        warn("lint-due: no lint entry found in wiki/log.md")
        return {"last_lint": None, "raw_paths_added_since": None,
                "days_since_lint": None, "recommend_lint": None,
                "reason": "no lint entry found"}
    # Shallow clone (every cloud session): the boundary commit has no parent, so git reports
    # every file in it as "added". Exclude boundary commits; if history starts after the last
    # lint, the count is only a lower bound.
    shallow, boundary_after_lint = [], False
    rc_s, out_s, _ = run(["git", "rev-parse", "--is-shallow-repository"])
    if rc_s == 0 and out_s.strip() == "true":
        rc_p, out_p, _ = run(["git", "rev-parse", "--git-path", "shallow"])
        sp = Path(out_p.strip()) if rc_p == 0 else None
        if sp is not None and not sp.is_absolute():
            sp = REPO / sp
        if sp is not None and sp.exists():
            shallow = [l.strip() for l in sp.read_text().splitlines() if l.strip()]
        for sha in shallow:
            rc_d, out_d, _ = run(["git", "log", "-1", "--format=%cs", sha])
            if rc_d == 0 and out_d.strip() and out_d.strip() >= last:
                boundary_after_lint = True
    rc, out, err = run(["git", "log", f"--since={last} 00:00",
                        "--diff-filter=A", "--name-only", "--format=", "HEAD"]
                       + [f"^{sha}" for sha in shallow] + ["--", "raw/"])
    if rc != 0:
        warn(f"lint-due: git log failed: {err or rc}", critical=True)
        return {"last_lint": last, "raw_paths_added_since": None,
                "days_since_lint": None, "recommend_lint": None,
                "reason": f"git log failed: {err}"}
    paths = sorted({p for p in out.splitlines() if p.strip()})
    days = days_ago(first_date(last), today)
    reasons = []
    if len(paths) >= 5:
        reasons.append(f"{len(paths)} raw files added >= 5")
    if days is not None and days >= 7:
        reasons.append(f"{days}d since last lint >= 7 (weekly cadence)")
    return {"last_lint": last, "raw_paths_added_since": len(paths),
            "raw_paths": paths[:20], "days_since_lint": days,
            "recommend_lint": bool(reasons),
            "shallow_lower_bound": boundary_after_lint,
            "reason": "; ".join(reasons) or "ok"}


H4_BAND = (180_000, 230_000)


def session_trend():
    sdir = REPO / ".claude/state/sessions"
    if not sdir.is_dir():
        warn(".claude/state/sessions/ missing")
        return {"sessions": [], "h2_soft_cap_exceedances": None,
                "h4_in_band": None, "h5_goodbye_rate": None,
                "note": "sessions dir missing"}
    files = sorted(sdir.glob("*.yaml"), reverse=True)[:5]
    sessions = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        tok = re.search(r"subagent_tokens:\s*(\d+)", text)
        cap = re.search(r"soft_cap_exceeded:\s*(true|false)", text)
        goodbye = bool(re.search(r"^goodbye:", text, re.M))
        sessions.append({
            "session": f.stem,
            "subagent_tokens": int(tok.group(1)) if tok else None,
            "soft_cap_exceeded": (cap.group(1) == "true") if cap else None,
            "goodbye_written": goodbye,
        })
    n = len(sessions)
    with_tok = [s for s in sessions if s["subagent_tokens"] is not None]
    in_band = sum(1 for s in with_tok
                  if H4_BAND[0] <= s["subagent_tokens"] <= H4_BAND[1])
    return {
        "sessions": sessions,
        "h2_soft_cap_exceedances":
            sum(1 for s in sessions if s["soft_cap_exceeded"]),
        "h4_in_band": f"{in_band}/{len(with_tok)} (of sessions with token data)",
        "h5_goodbye_rate":
            f"{sum(s['goodbye_written'] for s in sessions)}/{n}" if n else "0/0",
        "note": None if n >= 5 else f"only {n} session logs found",
    }


def founder_attention(today):
    p = REPO / "wiki/states/founder-attention.md"
    if not p.exists():
        warn("wiki/states/founder-attention.md missing", critical=True)
        return {"last_refresh": None, "age_days": None,
                "weekly_refresh_due": True}
    fm = parse_frontmatter(p)
    d = first_date(fm.get("last_refresh", ""))
    age = days_ago(d, today)
    return {"last_refresh": d.isoformat() if d else None, "age_days": age,
            "weekly_refresh_due": age is None or age >= 7}


def wiki_dirty_now():
    """Paths under wiki/ currently dirty — /goodbye's session baseline."""
    rc, out, err = run(["git", "status", "--porcelain=v1", "-z",
                        "--", "wiki/"])
    if rc != 0:
        warn(f"baseline git status failed: {err or rc}", critical=True)
        return None
    entries = parse_porcelain_z(out)
    paths = set()
    for e in entries:
        paths.add(e["path"])
        if e["old_path"]:
            paths.add(e["old_path"])
    return sorted(paths)


# ---------- output ----------

# A sales MOVE is contact with an outsider, not doc admin (pricing edits, registering a sales doc).
# An entry counts when:
#   op is `sales` (the /goodbye op for a real move) | a work/relations/deliverables/ doc is
#   `consumed` (the message went out) | an ingest of a prospect/demo/pilot meeting | a title that
#   names an outcome (sent, held, signed, paid, booked, replied, called) of sales work.
SALES_WORDS = re.compile(r"\b(sales|demo|pilot|customer|client|outreach|prospect|leads?|deal|partner)\b", re.I)
MEETING_WORDS = re.compile(r"\b(demo|pilot|customer|client|outreach|prospect|leads?|deal|partner)\b", re.I)
# No bare "call" / "onboarding": "call prep" and "onboarding guide" are doc work.
SALES_OUTCOME = re.compile(r"\b(sent|held|signed|paid|booked|replied|called)\b", re.I)
DOC_ADMIN_OPS = {"kill", "supersede", "archive", "lint", "register", "validate", "task", "research",
                 "template", "update", "build"}


def sales_move(op, desc):
    """Why a log entry counts as a sales move ('op' | 'sent' | 'meeting' | 'outcome'), else None."""
    op_l = op.strip().lower()
    toks = {t for t in re.split(r"[\s+&,/]+", op_l) if t}
    if op_l == "sales":
        return "op"
    if "consumed" in toks and re.search(r"work/relations/deliverables/", desc):  # outbound messages live here
        return "sent"
    if any("ingest" in t for t in toks) and MEETING_WORDS.search(desc):
        return "meeting"
    if not toks <= DOC_ADMIN_OPS and SALES_OUTCOME.search(desc) and SALES_WORDS.search(desc):
        return "outcome"
    return None


def business(today):
    """Days since the newest sales-move log entry (line 1 of the /hello status)."""
    newest, title, kind = None, None, None
    for logp in [REPO / "wiki/log.md"] + sorted((REPO / "archive").glob("wiki-log-*.md")):
        if not logp.exists():
            continue
        for m in re.finditer(r"^## \[(\d{4}-\d{2}-\d{2})\] ([^|\n]*)\|([^\n]*)$",
                             logp.read_text(encoding="utf-8"), re.M):
            k = sales_move(m.group(2), m.group(3))
            if k and (newest is None or m.group(1) > newest):
                newest, title, kind = m.group(1), m.group(3).strip()[:90], k
    return {"last_sales_entry": newest, "days_since_sales_entry": days_ago(first_date(newest or ""), today),
            "last_sales_title": title, "last_sales_kind": kind}


def render_md(d):
    L = [f"# /hello digest — {d['date']} (script v{SCRIPT_VERSION}, "
         f"assistive report — verify flags before surfacing as verdicts)", ""]

    if d["warnings"]:
        L.append(f"## ⚠ Warnings ({len(d['warnings'])})")
        for w in d["warnings"]:
            L.append(f"- {w}")
        L.append("")

    biz = d.get("business") or {}
    if biz.get("last_sales_entry"):
        L.append(f"## Business — last sales move in the log {biz['last_sales_entry']}"
                 f" ({biz.get('days_since_sales_entry', '?')}d ago, {biz.get('last_sales_kind') or '-'}): "
                 f"{biz.get('last_sales_title') or '-'}")
    else:
        L.append("## Business — no sales move in the log yet")
    L.append("")

    L.append("## State-page freshness")
    for s in d["state_freshness"]:
        if s.get("error"):
            L.append(f"- {s['page']}: ⚠ {s['error']}")
        else:
            L.append(f"- {s['page']}: last_refresh {s['last_refresh']} "
                     f"({s['age_days']}d)")

    dec = d["decisions"]
    L += ["", f"## Decisions — {len(dec['pending'])} pending "
              f"(all statuses: {dec['counts_by_status']})"]
    for x in dec["pending"]:
        flags = f"  ⚠ {'; '.join(x['flags'])}" if x["flags"] else ""
        if x["deadline_kind"] in ("structured", "leading-date"):
            dl = x["deadline_date"]
        elif x["deadline_raw"]:
            dl = f"narrative: \"{x['deadline_raw'][:70]}\""
        else:
            dl = "none"
        L.append(f"- {x['slug']} — pending {x['pending_days']}d, "
                 f"deadline: {dl}{flags}")

    sig = d["signals"]
    ttl_exp = sig.get("ttl_expired_count", 0)
    ttl_info = f"; TTL-expired: {ttl_exp}" if ttl_exp else ""
    L += ["", f"## Signals — {sig['active_total']} active "
              f"({sig['by_severity']}); hot 7d window: {len(sig['hot_7d'])}; "
              f"stale >=14d: {sig['stale_14d_count']}{ttl_info} — FULL list "
              f"(newest first):"]
    for x in sig["all_active"]:
        marks = []
        if x.get("hot_window_7d"):
            marks.append("HOT<=7d")
        if x.get("stale_14d"):
            marks.append("stale>=14d")
        if x.get("ttl_expired"):
            marks.append(f"TTL-EXPIRED>{x.get('ttl_days')}d")
        tier_str = f", tier: {x['tier']}" if x.get("tier") else ""
        L.append(f"- {x['slug']} ({x['severity']}, surfaced {x['surfaced']}, "
                 f"{x['age_days']}d{tier_str}{', ' + '+'.join(marks) if marks else ''})")

    com = d["commitments"]
    L += ["", f"## Commitments — {len(com.get('open', []))} open, "
              f"{len(com.get('flagged', []))} flagged "
              f"(past-due / <=2d / <=7d / escalate)"]
    for x in com.get("flagged", []):
        L.append(f"- ⚠ [{x['owner']}] {x['commitment']} — "
                 f"{'; '.join(x['flags'])}")
    for u in com.get("undated", []):
        L.append(f"- (undated Due, no date math: \"{u['due_raw']}\" — "
                 f"{u['commitment']})")

    nl = d["tasks"]
    L += ["", f"## Tasks — {len(nl.get('active', []))} open, "
              f"{len(nl.get('stale', []))} stale (>=7d)"]
    for x in nl.get("active", []):
        mark = " ⚠ stale" if x["stale_7d"] else ""
        L.append(f"- {x['id']} [{x['status']}] age {x['age_days']}d{mark}")

    ship = d["recent_ship"]
    if ship.get("off"):
        L += ["", "## Recent ship — off (no dev repo configured)"]
    else:
        L += ["", f"## Recent ship — Fetch: {ship.get('fetch_verdict')} "
                  f"(cache {ship.get('cache_timestamp')}); "
                  f"{ship.get('commits_7d', '?')} commits in 7d"]
    if ship.get("path"):
        L.append(f"- dev repo: {ship['path']} (origin/{dev_repo.BRANCH})")
    if ship.get("error"):
        L.append(f"- ⚠ {ship['error']}")
    L += [f"- {c}" for c in ship.get("log", [])[:10]]
    if ship.get("commits_7d", 0) > 10:
        L.append(f"- … {ship['commits_7d'] - 10} more")

    lint = d["lint_due"]
    verdict = (f"RECOMMEND LINT ({lint['reason']})"
               if lint.get("recommend_lint") else lint.get("reason", "?"))
    days = lint.get("days_since_lint")
    since_lint = "never linted" if days is None else f"{days}d since lint"
    L += ["", f"## Lint-due — last lint {lint.get('last_lint')}; "
              f"{'≥' if lint.get('shallow_lower_bound') else ''}"
              f"{lint.get('raw_paths_added_since', '?')} raw file(s) added "
              f"since; {since_lint} → "
              f"{verdict}"]

    tr = d["session_trend"]
    L += ["", f"## Session reliability trend (last "
              f"{len(tr['sessions'])} sessions)"]
    L.append(f"- H2 soft-cap exceedances: {tr['h2_soft_cap_exceedances']} "
             f"of last {len(tr['sessions'])}")
    L.append(f"- H4 subagent token band [180K, 230K]: {tr['h4_in_band']}")
    L.append(f"- H5 /goodbye completion rate: {tr['h5_goodbye_rate']}")
    for s in tr["sessions"]:
        L.append(f"  - {s['session']}: tokens={s['subagent_tokens']}, "
                 f"soft_cap={s['soft_cap_exceeded']}, "
                 f"goodbye={'yes' if s['goodbye_written'] else 'NO'}")
    if tr.get("note"):
        L.append(f"- note: {tr['note']}")

    fa = d["founder_attention"]
    L += ["", f"## Founder-attention — last refresh {fa['last_refresh']} "
              f"({fa['age_days']}d) → weekly refresh "
              f"{'DUE' if fa['weekly_refresh_due'] else 'not due'}"]
    return "\n".join(L)


def write_cache(digest):
    """Atomic best-effort cache write."""
    cache = REPO / ".claude/state/last_digest.json"
    tmp = cache.with_suffix(".json.tmp")
    try:
        tmp.write_text(json.dumps(digest, indent=2), encoding="utf-8")
        os.replace(tmp, cache)
        return True
    except OSError as e:
        print(f"[warn] could not write last_digest.json cache: {e}",
              file=sys.stderr)
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-fetch", action="store_true",
                    help="skip git fetch on the dev repo")
    ap.add_argument("--no-cache", action="store_true",
                    help="skip writing .claude/state/last_digest.json")
    ap.add_argument("--date", help="override today (YYYY-MM-DD, testing "
                    "only — implies --no-cache)")
    args = ap.parse_args(argv)
    WARNINGS.clear()
    if CONFIG_ERROR:
        warn(f"config: {CONFIG_ERROR}; using defaults (UTC, no dev repo)", critical=True)
    now = datetime.now(TZ)
    today = (datetime.strptime(args.date, "%Y-%m-%d").date()
             if args.date else now.date())

    rc, head, _ = run(["git", "rev-parse", "HEAD"])
    digest = {
        "date": today.isoformat(),
        "generated_at": now.isoformat(timespec="seconds"),
        "script_version": SCRIPT_VERSION,
        "repo_head": head.strip() if rc == 0 else None,
        "business": business(today),
        "state_freshness": state_freshness(today),
        "decisions": decisions(today),
        "signals": signals(today),
        "commitments": commitments(today),
        "tasks": tasks_view(today),
        "recent_ship": recent_ship(not args.no_fetch),
        "lint_due": lint_due(today),
        "session_trend": session_trend(),
        "founder_attention": founder_attention(today),
        "wiki_dirty_at_start": wiki_dirty_now(),
    }
    digest["warnings"] = list(WARNINGS)
    critical = any(w.startswith("CRITICAL") for w in WARNINGS)

    cached = False
    if not critical and not args.no_cache and not args.date:
        cached = write_cache(digest)
    digest["cache_written"] = cached

    print(json.dumps(digest, indent=2) if args.json else render_md(digest))
    if critical:
        print("\n[exit 1] critical warning(s) above — cache NOT written; "
              "/hello should fall back and tell the founder.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
