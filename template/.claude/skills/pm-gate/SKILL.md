---
name: pm-gate
description: Audit the quality of a decision page (wiki/decisions/*.md) or a product scope (work/product/scopes/*.md). Checks outcome, door type, evidence, pre-mortem, acceptance criteria, and that a scope holds no technical implementation. Triggers on /pm-gate, /pm-gate <path>, "audit this decision", "audit this scope", "run pm gate", "check pm quality".
---

# Decision and scope quality gate: /pm-gate

The script `.claude/state/scripts/pm_gate.py` scores a decision or a scope. You read the result with judgment: it looks for words, so a good document can score low and a hollow one can score high.

---

## Step 0: Which file?

- `/pm-gate wiki/decisions/<date>-<slug>.md`
- `/pm-gate work/product/scopes/<slug>.md`
- `/pm-gate --all`: every decision

With no argument, take the decision or scope that was just written, from the conversation or `git status`.

---

## Step 1: Run it

```bash
python3 .claude/state/scripts/pm_gate.py <path>
```

Add `--strict` for a stage-gate sign-off: at least 80 points and no technical leak.

---

## Step 2: What it looks for

1. **Customer outcome.** Who has the problem, and why does solving it matter to them? Value to the customer, not the mechanics of a feature.
2. **Door type.** Type 1 (one-way) or Type 2 (two-way). A one-way door needs the founder's confirmation and a pre-mortem.
3. **Evidence.** Customer quotes, transcripts or numbers behind the claims.
4. **Pre-mortem.** "If this fails, how will it fail?" What would make us stop?
5. **Technical boundary (hard rule).** No table definitions, API endpoints, caching settings or code in a scope. Move them to the engineers' specification. Why: `.claude/rules/pm-scopes.md`.
6. **Acceptance.** Given / When / Then, or a measurable threshold.
7. **Frontmatter.** Complete for the type.

---

## Step 3: Report

- **PASS (80-100)**: ready for `/validate` or a handoff.
- **WARN (60-79)**: usable but thin. Name the additions that would matter.
- **FAIL (under 60, or a technical leak)**: revise it before anyone cites or builds it. Give the exact edits.

Then add what the script can't see: run the [§10.1 cue card](../../../INSTRUCTIONS.md) on a decision, and §10.3 on a company-level bet.
