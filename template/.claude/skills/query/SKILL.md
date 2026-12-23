---
name: query
description: Query the wiki and synthesize an answer with inline citations. Triggers on /query, "query the wiki", "ask the wiki", "what does the wiki say about", "synthesize across", "compare X and Y from the wiki", "find the through-line", "probe for gaps". Reads wiki/index.md, drills into pages, answers with citations, and offers to file a lasting answer in wiki/synthesis/. Don't use for a question the wiki can't answer.
---

# Query the wiki: /query

**Read `wiki/index.md` first. Cite every claim. Offer to file the answer when it will be useful again.**

---

## Step 0: What kind of question is it?

- **Direct**: `/query What is the status of the advisor agreement?` One area, a short answer.
- **Comparison**: `/query Compare the two pricing options on margin and risk.` A table.
- **Synthesis**: `/query What connects the last three customer calls?` Several pages, usually worth filing.
- **Format request**: `/query Build a table of all vendors with their cost.` The founder sets the format.
- **Probe for gaps**: `/query What should this wiki know about our market but doesn't?` Shows what to find out next. Never filed.

When unclear, treat it as direct and say so.

---

## Step 1: Find candidate pages

Read `wiki/index.md` end to end. Look for matching people, companies, vendors, concepts, decisions, signals, overviews, phases and earlier synthesis pages. For a broad question, look at `wiki/states/` too. Tell the founder in one line which pages you are reading.

---

## Step 2: Read them

Read each candidate, or the sections that matter. Follow a link only when the answer depends on it. When the wiki doesn't cover the topic, say so. Don't guess.

---

## Step 3: Write the answer

- **Direct**: the verdict in sentence 1, then the shortest answer that carries the evidence. Every fact has a link to its wiki page.
- **Comparison**: a table with the dimensions as columns. Then one short note: where one is clearly stronger, and where they are closer than the table suggests.
- **Synthesis**: take a position and cite it. When the material is too thin, **say so** and name what to ingest.
- **Format request**: the format asked for, with the same citations.
- **Probe for gaps**: concepts without a page, claims marked `[unverified]` or `[provenance: inferred]`, areas where you'd expect disagreement and find none, recent events that are missing. Propose specific sources to get.

---

## Step 4: Deliver it and offer to file it

**Fewer than 3 pages cited:** the answer, then one line `Confidence: high | medium | low`. Offer to file it only when it is worth keeping.

**3 or more pages cited:**

```markdown
# Query: <the question, word for word>

**Pages read**: N
**Confidence**: <high | medium | low, by source support>

<the answer, with inline citations>

**Gaps**:
- <what the wiki doesn't support>
- <unverified claims this relies on>

**File it?** As `wiki/synthesis/<slug>.md`, because <why it will be useful again>.
```

Wait for the founder's choice.

---

## Step 5: File it, or don't

**Yes:**
1. Write `wiki/synthesis/<slug>.md` from [`wiki/templates/synthesis.md`](../../../wiki/templates/synthesis.md). Show it first.
2. Add it to `wiki/index.md` under Synthesis.
3. Log it: `## [<TODAY>] query | <question>`, with the page and the pages cited.

**No:** log one line: `## [<TODAY>] query | <question>: answered, not filed`.

---

## What NOT to do

- **Don't skip `wiki/index.md`.** You would miss related pages.
- **Don't invent citations.** "The wiki doesn't support this. Ingest <source>?"
- **Don't read the whole wiki.** Stay on the question.
- **Don't file on your own.** Otherwise every small question becomes a page.
- **Don't answer from chat memory as if it were cited.** A fact that is only in the conversation is a gap in the wiki.
- **Don't add new facts here.** That is `/ingest`.

---

## Composition

- A gap leads to `/ingest`, when the source is in `raw/`. Otherwise the founder captures it in `raw/pm-notes/` first.
- A contradiction between pages is a `/lint` finding.
