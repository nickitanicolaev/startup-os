---
name: ingest
description: Ingest a raw source from raw/ into the wiki. Triggers on /ingest, "ingest this", "ingest the new source", "process this raw file", "add this to the wiki", "fold this into the wiki". Default is supervised, one source at a time; reads it, discusses 3-5 takeaways, waits for the founder's emphasis, then writes the pages, index and log. Use whenever new material lands in raw/ (transcript, founder's note, customer call, chat export, article).
---

# Ingest a raw source: /ingest

**Discuss before writing. Show diffs before applying.** Supervised, one source at a time. Batch mode is at the end.

Run every command from the repository root.

---

## Step 0: Identify the source

The call names a path, e.g. `/ingest raw/meetings/2030-01-15-advisor-call.md`.

- **No path**: list the 5 most recently added files in `raw/` and ask which one.
- **Several paths or a glob**: batch mode.
- **A path under `work/`: STOP.** That is our own output, and ingesting it is circular. Use `/register`, then `/validate`.

---

## Step 1: Read the source completely

Read it end to end. **Do not skim.** For more than 2,000 lines, summarize per section as you go.

Also read:
- `wiki/AGENTS.md`, the schema
- `wiki/index.md`, so you update pages instead of duplicating them

---

## Step 2: Discuss 3-5 takeaways BEFORE writing

This is the load-bearing step. **Do not skip it.** Tell the founder:
- what the source is and when it was captured
- 3-5 takeaways, numbered, 1-2 sentences each
- which ones matter for the wiki and which are noise
- contradictions with existing pages
- new pages it would need

Then ask:
1. Which takeaways should I emphasize?
2. Is any page I propose wrong, or already covered?
3. What did I miss?

**Wait for the answer.** Without this step, the summary smooths over what is new in the source.

---

## Step 3: Plan the writes

```markdown
**Ingest plan for <raw path>**

New pages:
- wiki/sources/<date>-<slug>.md (or wiki/meetings/<date>-<slug>-synthesis.md for a meeting)
- wiki/decisions/<date>-<slug>.md: "<title>" (pending, raised <date>). §10.1: <result>
- wiki/signals/<date>-<slug>.md: "<title>" (active, <severity>, <source type>)
- wiki/concepts/<subdomain>/<slug>.md (only with 3 or more mentions)
- wiki/entities/<type>/<slug>.md (only if it is not in the wiki)

Pages to update:
- <path>: <what changes>

Tasks to create: <title, prefix>

Contradictions:
- <page> says X, this source implies not X. Recommendation: <update, mark superseded, or your call>

Confirm, or name what to add or drop.
```

Wait for the yes before any write.

### Step 3.2: The cue card on a new decision page

If the plan has a new decision page, run the [§10.1 cue card](../../../INSTRUCTIONS.md) on it **before** you write it, plus §10.3 for a company-level bet. Show the result with the plan: `PASS`, `FAIL-FIXED: <summary>` or `FAIL-SURFACED: <findings>`. On FAIL-SURFACED, ask whether to write it anyway, with a task for the findings, or to change the emphasis. A decision page is cheapest to fix when it is born.

Don't run it on other page types.

---

## Step 4: Write

For each approved item, show the diff or the new page, then apply it. Use the type's template in `wiki/templates/`.
- **Decisions**: keep the founder's reasoning word for word. Mark your own synthesis. Keep option letters.
- **Signals**: quote the customer word for word, in the original language.
- **Concepts**: cite the source. Mark `[unverified]` claims.
- **Sources**: key claims, key quotes, contradictions, connections.

Check the frontmatter against `wiki/AGENTS.md` §5. Create tasks with `/task`, tracker first.

---

## Step 5: Update `wiki/index.md`

One line per new page, 25 words at most, and the count in the section heading.

---

## Step 6: Add the log entry

At the top of the entries in `wiki/log.md`:

```markdown
## [<TODAY>] ingest | <source, short title>

<2-4 lines: what it was, what it added, contradictions.>

Touched: <pages>
Source: <raw path>
```

Every ingest gets one.

---

## Step 7: Say what's next

One or two lines: pages written and updated, follow-ups, contradictions to look at. After 5 raw additions since the last lint, suggest `/lint`.

---

## Batch mode

For several similar sources (5 articles from one publication, a month of weekly calls):
1. Take them in date order.
2. Skip the per-source discussion. Plan everything first.
3. Show one plan and one diff for all. Wait for the yes.
4. Write one log entry: `## [<TODAY>] ingest | batch, N sources`, with a line per source.

When more than 2 sources contradict the wiki or leave the emphasis unclear, stop and go back to one at a time.

---

## What NOT to do

- **Don't write before discussing.**
- **Don't set severity or status without the founder.** That is judgment, not extraction.
- **Don't paraphrase a customer.** Quote.
- **Don't invent citations.** Use `[unverified]` or `[provenance: inferred]`.
- **Don't smooth over contradictions.** Name them on the page that introduces them.
- **Don't edit `raw/`.** Note a typo on the wiki page: `[source typo: "X" should be "Y"]`.
- **Don't write `wiki/states/` pages.** `/hello` derives them. Edit the page they come from.
- **Don't run while `.claude/state/subagent_active.json` exists.** The guard would block you.

---

## Composition

- `/lint` after 5 ingests. `/query` for "what does this add to what we know about X?"
- `/goodbye` logs the other wiki edits of the day.
- A source that sits in `raw/` for 14 days without an ingest is a gap. `/hello` counts what was added since the last lint.
