---
name: lint
description: Run a health check across the wiki. Triggers on /lint, "lint the wiki", "wiki health check", "find contradictions", "find orphan pages", "lint pass". Runs the scripts, then 8 checks (contradictions, stale claims, orphans, missing concepts, missing cross-references, data gaps, pointer coverage, pointer health), reports findings, and applies only the fixes the founder approves. Weekly or after every 5 raw additions, whichever comes first.
---

# Wiki health check: /lint

**Report findings. Do NOT apply a fix without the founder's approval.** Cadence: weekly or after every 5 raw additions, whichever comes first.

Run every command from the repository root.

---

## Step 0: Scope

Default: all of `wiki/`, without the navigation files (`AGENTS.md`, `CLAUDE.md`, `README.md`, `index.md`, `log.md`) and `wiki/templates/`.

**Checks 1-4 skip `wiki/states/`.** State pages are a cache and may lag. They still take part in link checks. Checks 7 and 8 also reach into `work/`.

Variants:
- `/lint subgraph wiki/concepts/legal/`: one part of the wiki
- `/lint pre-share`: before the content leaves the company. Adds: personal or private content, half-finished pages, dead external links, citations of raw sources the reader won't have.
- `/lint diff <old-sha>..HEAD`: what changed between two commits

---

## Step 1: Scripts first

```bash
python3 .claude/state/scripts/lint_wiki.py --json
python3 .claude/state/scripts/os_drift.py
```

Their findings are part of the report:
- `lint_wiki.py`: index catalog, orphans, frontmatter, pointer coverage, pointer path and status. CI fails on a HIGH finding.
- `os_drift.py`: counts, dead paths and retired terms in the docs that instruct agents.

Then read `wiki/AGENTS.md`, `wiki/index.md` and the last lint and ingest entries of `wiki/log.md`. The checks below cover what the scripts can't.

---

## Step 2: The 8 checks

Give every finding a number, a severity (high, medium or low), the page, a quote and a recommendation.

### Check 1: Contradictions

Page A claims X about something, page B claims not X, and neither mentions the other.
- For each entity and concept, compare what the pages that link to it say about status, ownership, dates, amounts and outcomes.
- **Numbers across work docs**: compare prices, fees and dates in `work/*/reference/` with newer scopes and deliverables. Report both values with their dates. Never edit either document to "fix" it.

Not a contradiction: two framings of one fact, the same quote in two languages, the options of a pending decision.

### Check 2: Stale claims

A newer source has overtaken a claim. For pages older than 7 days, look at the ingests since then that touched the same subject. Typical:
- a pending decision that was made in the meantime
- an active signal that a resolved decision absorbed
- a person or company whose status changed

### Check 3: Orphan pages

Take the `orphan_page` findings of the script. For each, name the page that should link to it, or propose to retire it. A page less than a day old gets one pass.

### Check 4: Missing concept pages

A named concept appears on 3 or more pages and has no page in `wiki/concepts/`. Propose the subdomain and the slug.

### Check 5: Missing cross-references

A page discusses an entity or concept at length and does not link to it. Skip passing mentions.

### Check 6: Data gaps

The wiki raises a question and doesn't answer it:
- claims marked `[unverified]`, `[unconfirmed]` or `[provenance: inferred]`
- the Blocking section of pending decisions
- decision pages with an empty `sources_raw:`

Say which source or conversation would close it. In `wiki/synthesis/`, also run the audits in `.claude/rules/wiki-synthesis-audits.md`.

### Check 7: Pointer coverage

Take the `unregistered_work_doc` findings of the script: a `work/` document without a pointer. Usually it was moved, and the register hook fires only on a write. Fix: `/register <path>`.

### Check 8: Pointer health

The pointer is the only place that holds a document's state, so it must be right.
- **Path and status**: from the script. Don't check by hand.
- **Archived pointers** have exactly one of these fields:
  - `superseded_by:`, leading to a real pointer or to a path in the dev repo
  - `dead: true`
  - `retained: <reason>`

  None is ambiguous, more than one is contradictory. A validated pointer with `consumed:` is not archived; skip it.
- **Freshness**: the document changed after `validated:` or `last_reviewed:`, whichever is later. `git log --follow --diff-filter=M -1 --format=%cs -- <artifact_path>` ignores moves. Two blind spots: an edit on the same day, and uncommitted edits (check `git status --porcelain -- <path>`).
- **Claims too early**: an in-progress pointer that has lost its "Not yet validated" line, or that states a conclusion ("the price is", "we decided"). The founder judges.
- **State in the wrong place**: a `status:` or `artifact_status:` field in the frontmatter of a `work/` file, or `-draft` in its name. Exempt: files whose pointer says `source_of_truth: dev-repo`.
- **Kind folders**: `find work -mindepth 2 -maxdepth 2 -name '*.md' -not -name README.md -not -path 'work/research/*'` prints nothing. `scopes/` and `specs/` exist only under `work/product/`.
- **Specs**: a pointer to `work/product/specs/` has both `spec_domain:` and `source_of_truth:`.
- **Copies of developers' specs**, when `dev_repo` is set: for each pointer with `source_of_truth: dev-repo`, compare `mirrored_commit:` with the latest commit of the original, in one call: `D="$(python3 .claude/state/scripts/dev_repo.py --fetch --path)" && git -C "$D" log -1 --format=%H origin/main -- <mirror_of>`. Different: the copy is stale. Empty: the path is wrong. When the checkout is missing or shallow, say "drift undetermined".
- **Unfinished cancels**: `task_retire_pending:` on a pointer. `/task` retries it. Don't strip the field.
- **Orphaned facts**: `source_killed:` on a wiki page. Its document was killed and its claims are under review.

---

## Step 3: Report

```markdown
# /lint, <YYYY-MM-DD>

**Scope**: <full | subgraph | pre-share | diff>
**Pages**: N · **Last lint**: <date or never> · **Raw additions since**: N

| Check | Findings | High |
|---|---|---|

## Findings
<high first, then medium, then low>

Approve by number, by check or by severity. I apply only what you approve.
```

When a check gives more than 50 low findings, report the number and 5 examples. The rule is probably too loose.

---

## Step 4: Apply what was approved

Show each diff, then apply it. A new page follows its template. **Then run both scripts again on the whole tree**, not only on the files you edited, and report what is left.

---

## Step 5: Log it

```markdown
## [<TODAY>] lint | found N issues, fixed M

Scope: <scope>. By check: <counts>.
Deferred: <count and one line>
```

Write it even when nothing was fixed: `/hello` counts from the last lint entry.

---

## What NOT to do

- **Don't apply fixes on your own.**
- **Don't edit `raw/`.**
- **Don't lint again within 7 days** unless asked.
- **Don't run while `.claude/state/subagent_active.json` exists.**
