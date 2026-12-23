---
paths:
  - "wiki/synthesis/**/*.md"
---

# wiki/synthesis/ audit procedures

This rule loads when a file under `wiki/synthesis/` is read. The ban itself is rule 12 of the prose floor in `AGENTS.md`, which is always on. This file holds the audits for text that already exists.

It fires on Read, not on Write. On writes, the `prose_check` hook runs `prose_lint.py`, which flags em-dash and semicolon connectors in `wiki/synthesis/`.

## Em-dash audit

- **Detection**: `grep -nE "—" {path}` lists candidates.
- **Classify**: structural (keep) or prose connector (replace). Clause split: period. Intro to example: colon. Aside: comma. Cause and result: conjunction.
- **Allowed**: title separators, contact-line dividers, en-dashes in numeric ranges (`6–10 weeks`).
- **Violation**: any em-dash used as a prose connector.
- **When**: before editing the file, in `/lint` Check 2, and in `/goodbye` Step 3.5 when the session edited a synthesis page.

## Semicolon audit

- **Detection**: `grep -nE ";" {path}` lists candidates.
- **Classify**: joins two independent clauses in body prose (replace), or sits in a table cell or parenthetical list (keep), or in frontmatter or code (skip). Clause split: period. Cause: `, so`. Contrast: `, but`. Continuation: `, and`.
- **Violation**: any semicolon joining two independent clauses in body prose.
- **When**: together with the em-dash audit.

## Parenthetical density and heading depth

- **Violation**: more than 0.5 parentheticals per line, OR a single parenthetical over 12 words, OR a heading deeper than H3.
- **When**: `/lint` Check 6.

## Connections

- **The rule**: `AGENTS.md` prose floor, rule 12
- **The automated check**: the `connector` check in `.claude/state/scripts/prose_lint.py`
