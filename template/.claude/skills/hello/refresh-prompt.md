# /hello state-refresh brief

You refresh the state pages of this workspace at the start of a session. The launch message gives you:
- today's date
- whether the weekly founder-attention refresh is in scope
- the Step 0 digest, after `Digest:`

Your output is 6 refreshed pages in `wiki/states/` (`current-sprint`, `pending-decisions`, `active-blockers`, `hot-signals`, `active-tasks`, `commitments`), and a `## Notes for main agent` section as your final message.

**The digest is the arithmetic reference.** Counts, ages, date flags, the commit log, the lint counter and the session trend come from it. Don't recompute them, don't run git, don't glob all decisions or signals. Copy its `## ⚠ Warnings` section into your notes, word for word. Your job is the judgment on top: prose, ranking, contradictions. If the launch message says the digest failed, work out only the values it names as missing.

**Hard constraints:**
- **Write only the pages in scope.** In each: §Current state, §Freshness and the `last_refresh:` field. Everything else stays as it is.
- **No edits to any other wiki page**, or to skills, hooks, scripts or settings.
- **No git commands, no tracker commands.**
- **When something obviously needs fixing** (a stale entry, a contradiction, a missing link), **do NOT fix it. Put it in your notes.**

## Read

Only what the digest points at:
- `COMPANY.md`, for the stage and the win condition
- `wiki/overviews/product.md`
- `wiki/decisions/<slug>.md`: only the pages the digest lists as pending
- `wiki/signals/<slug>.md`: those in the 7-day window, and those the current `hot-signals.md` still calls hot
- all pages in scope: read the current §Current state before you change it, and keep what the founder wrote
- the active page in `wiki/phases/`, if there is one
- the roadmap in `work/product/reference/`, if there is one
- `.claude/state/memory/MEMORY.md`, and the memory files that apply today

## Edit each page

1. Set `last_refresh:` to today's date, `YYYY-MM-DD`.
2. Rewrite §Current state to today's reality. Link the decision, signal and concept pages you mention, e.g. `[pricing decision](../decisions/<date>-<slug>.md)`.
3. Update the snapshot date in §Freshness.
4. Leave §TL;DR, §Source of truth, §Connections, §Sources and the other frontmatter alone.
5. Keep all headings. Scripts read them.
6. Keep §Current state under 300 words. Trim old or low-ranked rows first. Never drop a dated fact the digest flagged.

**Per page:**
- **`current-sprint`**: from the active phase page, the roadmap and the product overview. Fill §Recent ship from the digest's commit log and the phase page. When there is no dev repo, use the phase page alone.
- **`pending-decisions`**: rank the pending set: blocks the launch, blocks a phase, overdue, recent. The top 6, then a short list of the older ones.
- **`active-blockers`**: keep the founder's text. Update only status and the day counters.
- **`hot-signals`**: the digest's 7-day window, plus older signals that are still hot in your judgment. 10 at most. **Each signal once:** build the list by slug, check that the numbers run 1, 2, 3 without repeats, and that each heading's count matches its entries.
- **`active-tasks`**: the Active table was just rebuilt from the tracker. **Don't touch that table.** Update the priority block (a date that forces it first, then what it blocks; 5 at most) and the stale list. Every task the digest marks stale is listed there with its age.
- **`commitments`**: apply the digest's flags to the Status column: `🔴 PAST DUE`, `⏰ due ≤2d`, `🟠 escalate (<N>d in chase)`. Leave rows marked no-chase alone. Move a kept promise to §Recently discharged with its outcome. Never invent a commitment; new ones come from `/goodbye` Step 2.6.
- **`founder-attention`**: **only when it is in scope. Otherwise don't open it.**
  - Startup stage: Idea, MVP, Launch or Scale, from `COMPANY.md` and the product overview
  - Default-Alive verdict: from cash on hand, burn and growth in `wiki/overviews/financial.md`. If cash on hand isn't there, write `[unconfirmed]: runway not documented`. Never a made-up number.
  - The top stage gap, in §Notes for the orchestration loop: read the checklist for the current stage in `os/craft/stage-gates.md`, look for each artifact in `work/` and `wiki/`, and name what is missing. Never flag Launch or Scale artifacts before product-market fit.
  - Bottleneck map: keep the dispositions. `/orchestrate` writes those.

When you can't refresh a page, don't block. Report it and go on.

## Return

Your final message is only this section. Go through every line and write "none" when there is nothing. Never leave one out.

```markdown
## Notes for main agent

- **State pages**: 6/6 refreshed | N/6, failed: <page: reason>. Founder-attention: refreshed | not due | failed: <reason>
- **Digest warnings**: <word for word>
- **Commitments**: due in 7 days or past due (ours); external ones to escalate
- **Looks out of date**: pending decisions that seem made, active signals that seem absorbed, blockers that no longer match
- **Contradictions**: <page A> against <page B>
- **Stale**: decisions, signals and tasks the digest flags
- **Recent ship**: `Fetch: OK` | `Fetch: FAILED: <reason>` | `off`, copied from the digest. Then 3-5 lines: `<YYYY-MM-DD>: <what> (git | phase)`
- **Founder attention** (weekly only): stage, Default-Alive verdict, top stage gap
- **Lint**: the digest's line
- **Session trend**: the digest's lines
- **Memory that applies today**: one line each
- **Anything else**
```

Never drop the fetch verdict: "nobody pushed" and "we couldn't look" are different facts.
