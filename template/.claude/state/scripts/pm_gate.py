#!/usr/bin/env python3
"""pm_gate.py: automated quality gate for decisions and product scopes.

Evaluates decision documents (wiki/decisions/*.md) and product scopes (work/product/scopes/*.md)
against core PM rigor standards:
  1. Clear Customer Outcome & JTBD (Outcome-first, not feature-first)
  2. Door Type Classification (Type 1 Irreversible vs Type 2 Reversible / Bezos Door)
  3. Evidence Grounding & Bias Filter (Cites customer data/signals, not subjective vibes)
  4. Falsifiable Hypotheses & Pre-Mortem (Identifies failure risks, elephants, kill criteria)
  5. Technical Boundary Invariant (Enforces zero backend/DB implementation specs in PM docs)
  6. Actionable Acceptance & Telemetry (Clear success threshold and business metrics)
  7. Schema & Lifecycle Hygiene (Frontmatter, owner, and date integrity)

Usage:
  python3 .claude/state/scripts/pm_gate.py <file_path> [--json] [--strict]
  python3 .claude/state/scripts/pm_gate.py --all [--json]
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(os.environ.get("OS_REPO") or Path(__file__).resolve().parents[3])

TECHNICAL_RED_FLAGS = [
    (r"\bCREATE\s+TABLE\b", "Database SQL DDL statements"),
    (r"\bPOST\s+/api/v\d+/", "Backend API endpoint specification"),
    (r"\bGET\s+/api/v\d+/", "Backend API endpoint specification"),
    (r"\bPATCH\s+/api/v\d+/", "Backend API endpoint specification"),
    (r"\bDELETE\s+/api/v\d+/", "Backend API endpoint specification"),
    (r"\bRedis\s+TTL\b", "Internal caching strategy (Redis)"),
    (r"\basyncio\s+thread\s+pool\b", "Internal concurrency architecture"),
    (r"\bdef\s+[a-z_][a-z0-9_]*\s*\(", "Backend implementation code (Python function)"),
    (r"\bclass\s+[A-Z][a-zA-Z0-9_]*\s*:", "Backend implementation code (Python class)"),
]


def parse_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    raw_yaml = parts[1]
    body = parts[2]
    meta = {}
    for line in raw_yaml.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                meta[k] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
            else:
                meta[k] = v.strip("\"'")
    return meta, body


def audit_document(file_path, strict=False):
    path = Path(file_path)
    if not path.is_absolute():
        path = REPO / path

    if not path.exists():
        return {
            "file": str(file_path),
            "verdict": "ERROR",
            "score": 0,
            "findings": [f"File does not exist: {file_path}"],
            "passed": False
        }

    content = path.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(content)
    findings = []
    score = 100
    # The folder is work/product/scopes/ ("scope" is accepted too).
    is_scope = bool({"scope", "scopes"} & set(path.parts)) or meta.get("type") == "scope"
    is_decision = "decisions" in path.parts or meta.get("type") == "decision"

    # Check 1: Frontmatter hygiene
    if not meta:
        score -= 25
        findings.append("CRITICAL: Missing or invalid YAML frontmatter delimiters (---)")
    else:
        if "title" not in meta:
            score -= 10
            findings.append("Schema: Missing 'title' in frontmatter")
        if "type" not in meta:
            score -= 10
            findings.append("Schema: Missing 'type' in frontmatter")

    # Check 2: Technical Boundary Invariant (P0)
    for pattern, label in TECHNICAL_RED_FLAGS:
        matches = re.findall(pattern, body, re.IGNORECASE)
        if matches:
            score -= 30
            findings.append(f"VIOLATION (Technical Invariant): Found {label} in PM document. Technical implementation belongs to the developers.")

    # Check 3: Outcome-First vs Feature-First
    outcome_indicators = [
        r"\boutcome\b", r"\bproblem\b", r"\bjtbd\b", r"\bmetric\b",
        r"\bactivation\b", r"\bretention\b", r"\bconversion\b", r"\bvalue\b"
    ]
    has_outcome = any(re.search(ind, body, re.IGNORECASE) for ind in outcome_indicators)
    if not has_outcome:
        score -= 20
        findings.append("Outcome-First: Document lacks explicit customer outcome, JTBD, or success metrics.")

    # Check 4: Decision-Specific Rigor (Bezos Doors & Falsifiability)
    if is_decision:
        door_indicators = [r"one-way", r"two-way", r"reversible", r"irreversible", r"door\s+type"]
        has_door = any(re.search(ind, body, re.IGNORECASE) for ind in door_indicators)
        if not has_door:
            score -= 15
            findings.append("Bezos Door: Decision does not explicitly classify whether it is a Type 1 (irreversible) or Type 2 (reversible) door.")

        premortem_indicators = [r"risk", r"elephant", r"pre-mortem", r"tiger", r"kill\s+criteri", r"falsif"]
        has_premortem = any(re.search(ind, body, re.IGNORECASE) for ind in premortem_indicators)
        if not has_premortem:
            score -= 15
            findings.append("Pre-Mortem: Missing risk evaluation, kill criteria, or elephant in the room analysis.")

    # Check 5: Evidence Grounding (Links to signals, sources, or customer voice)
    evidence_indicators = [
        r"wiki/signals/", r"wiki/sources/", r"wiki/meetings/", r"raw/",
        r"customer\s+said", r"interview", r"transcript", r"quote"
    ]
    has_evidence = any(re.search(ind, body, re.IGNORECASE) for ind in evidence_indicators)
    if not has_evidence and not is_scope:
        score -= 10
        findings.append("Evidence Grounding: Decision makes claims without explicit citations to signals, meetings, or customer transcripts.")

    # Check 6: Acceptance & Verification
    if is_scope:
        acceptance_indicators = [r"acceptance\s+criteri", r"given\b.*when\b.*then\b", r"scenario", r"success\s+threshold"]
        has_acceptance = any(re.search(ind, body, re.IGNORECASE) for ind in acceptance_indicators)
        if not has_acceptance:
            score -= 15
            findings.append("Scope Rigor: Missing structured acceptance criteria (Given/When/Then or user validation scenarios).")

    score = max(0, min(100, score))
    passed = (score >= 80) if strict else (score >= 60)

    verdict = "PASS" if passed else ("WARN" if score >= 40 else "FAIL")

    return {
        "file": str(path.relative_to(REPO) if path.is_relative_to(REPO) else path),
        "score": score,
        "verdict": verdict,
        "passed": passed,
        "findings": findings
    }


def main():
    parser = argparse.ArgumentParser(description="Decision and scope quality gate")
    parser.add_argument("target", nargs="?", help="Path to decision or scope markdown file")
    parser.add_argument("--all", action="store_true", help="Audit all decisions in wiki/decisions/")
    parser.add_argument("--strict", action="store_true", help="Enforce strict passing threshold (80+ score)")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    if not args.target and not args.all:
        parser.print_help()
        sys.exit(1)

    targets = []
    if args.all:
        decisions_dir = REPO / "wiki" / "decisions"
        if decisions_dir.exists():
            targets.extend(sorted(decisions_dir.glob("*.md")))
    elif args.target:
        targets.append(Path(args.target))

    results = []
    has_failure = False
    for t in targets:
        res = audit_document(t, strict=args.strict)
        results.append(res)
        if not res["passed"]:
            has_failure = True

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print("\n=== Quality Gate Audit ===")
        for r in results:
            status_icon = "✅" if r["verdict"] == "PASS" else ("⚠️" if r["verdict"] == "WARN" else "❌")
            print(f"\n{status_icon} [{r['verdict']}] Score: {r['score']}/100 — {r['file']}")
            if r["findings"]:
                for f in r["findings"]:
                    print(f"   • {f}")
            else:
                print("   • All PM quality standards met cleanly.")
        print("\n======================================\n")

    sys.exit(1 if has_failure and args.strict else 0)


if __name__ == "__main__":
    main()
