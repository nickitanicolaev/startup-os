# Prose discipline

**Text here is short, clear and easy to scan, without losing a fact.** The floor is 12 rules and a table of length budgets in [AGENTS.md](../../AGENTS.md), loaded in every session. This page is the depth, read while editing. Rule 10 (a cap yields to a fact that matters) makes the other 11 safe.

`prose_lint.py` checks the mechanical parts on every write to `wiki/` or `work/`: budgets, banned words, filler, inline lists, connectors in `wiki/synthesis/`. Rules that need judgment stay with the writer: verdict first, explained jargon, no invented facts, voice.

## Compression techniques

1. **BLUF (bottom line up front).** Lead with the verdict; evidence follows (rule 8).
   - Before: *"Looking at the recent notes, it appears the team has converged on a price floor."*
   - After: *"The team locked a €50 price floor on 2030-01-15."*
2. **Verbs over nominalizations.** *"made a decision regarding the renegotiation"* → *"decided to renegotiate"*.
3. **Active over passive** unless the actor is unknown or irrelevant. *"A renegotiation was triggered by Ada"* → *"Ada triggered a renegotiation"*.
4. **Old information first, new information last.** *"In the January call, Ada proposed a 60/40 split."*
5. **Affirmatives over negatives.** *"not unimportant"* → *"load-bearing"*.
6. **No metadiscourse.** Drop "In what follows", "As mentioned above", "This section will discuss".
7. **Greening pass.** On any page over 150 lines, cut 5–10% on the second pass. If 5% can't go without losing a fact, the page is already tight.

Sources: Williams *Style* (Lessons 4, 8); Pinker *Sense of Style* (ch. 2–5); Orwell, "Politics and the English Language"; McPhee *Draft No. 4*; Minto Pyramid; US Army Regulation 25-50.

## Structure moves

1. **BLUF on every page.** Sentence 1 carries the full takeaway; the skeptical reader can stop there.
2. **Three or more parallel attributes → table; one or two → prose.** (Google developer style.)
3. **Evidence-then-implication arrow.** *"26 commits in two weeks → the team is in execution mode."*
4. **Headings stop at H3.** Needing H4 usually means a new page. Exception: reference tables enumerating rows.
5. **One term per concept.** Pick "superseded", not "deprecated / replaced / obsolete"; kills synonym cycling.
6. **Enumerations break to lines (rule 11), any marker shape.** `(1)/(2)`, `(a)/(b)`, `#1/#2`, `first/second`, semicolon chains. Verbatim quotes keep their exact words and markers; only the line breaks change.
   ```
   #1 Comments — high value.
   #2 Reels as a separate field — trivial filter.
   ```
   Numbered when count or rank matters; bullets when items are co-equal.

## LLM tics

1. **Throat-clearing filler.** "It's important to note", "worth mentioning", "Notably", "Importantly". Delete; let the claim land.
2. **Em-dash as default connector.** Allowed outside `wiki/synthesis/` only as a pivot from claim to consequence; otherwise use comma, period or parenthesis. In `wiki/synthesis/` it is banned as a connector (rule 12).
3. **Bold-colon bullet chains** (`**Thing**: explanation`) where prose would read better. Keep them for 3+ genuinely parallel items where the bold lead is the scan key.
4. **"In conclusion / Overall / Ultimately" closers.** If the BLUF held, end on the last load-bearing point.
5. **Vague attribution.** "Research suggests", "studies show", "experts argue". Name the source or drop the claim (rules 1, 7).
6. **Semicolon as default connector.** Use a period, or comma plus and/but/so/because. Banned as a connector in `wiki/synthesis/` (rule 12).

Sources: [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing); [Bloomberry AI Writing Patterns Database](https://www.bloomberry.ai/research/ai-writing-patterns).

## Caps yield to facts (rule 10)

Every cap is a target. If a required fact, date or citation would drop, stretch the cap 5–10% and keep it; `prose_lint` therefore warns only above 110% of a budget.

- **Fires:** a TL;DR with 3 load-bearing trigger events keeps all 3, in one well-built sentence or two.
- **Does not fire:** a 22-word parenthetical with supporting detail. Split it out or cut the non-load-bearing part.
- **Test:** could a PM reading only this page in 90 days act on it? If not, the cut went too far.

## Watches

Run by `/lint` and the weekly OS health run; mechanical items come from `prose_lint.py`.

| Watch | Threshold | Where it slips most |
|---|---|---|
| Length budgets | over 110% of the AGENTS.md table | TL;DRs, index entries, log entries, state §Current state |
| Rule 1 specificity | vague intensifier where a date or number exists | state-page §Current state |
| Rule 8 BLUF | setup before the verdict | /goodbye openers, new decision/signal pages |
| Rule 9 gloss | company-internal term unglossed on first use | entity and signal TL;DRs |
| Rule 10 inverse | over-compression drops a date or source | check §Sources against §Context claims |
| Rule 11 enumerations | any inline chain of 2+ items | chat summaries, /goodbye bullets |
| Rule 12 synthesis | any em-dash or semicolon connector in `wiki/synthesis/` | external-audience pages; procedure: [`wiki-synthesis-audits.md`](../../.claude/rules/wiki-synthesis-audits.md) |
| Parentheticals | >0.5 per line, or one >12 words | index.md, state pages |
| LLM tics | the 6 patterns above | non-synthesis surfaces |

**Why the hook exists.** A rule on a depth page doesn't load by itself, so it doesn't bind. A rule in the always-on floor still slips when nobody checks the text before it ships. The check after each write catches that.

## Tensions

- **Rule 10 can excuse any length.** The discipline is that the kept fact must be load-bearing, not merely wanted.
- **Tables vs the decision template.** Decision pages mix reference, explanation and narrative by design; tables are used inside sections, not instead of them.
- **Em-dash pivot vs connector** is a judgment call outside synthesis pages; `prose_lint` checks it only in `wiki/synthesis/`.

## Sources

- Orwell, [Politics and the English Language](https://www.orwellfoundation.com/the-orwell-foundation/orwell/essays-and-other-works/politics-and-the-english-language/); Williams, *Style*; Pinker, *The Sense of Style*; McPhee, *Draft No. 4*; Minto, *The Pyramid Principle*
- US Army Regulation 25-50 (verdict first); [Nielsen Norman Group on the inverted pyramid](https://www.nngroup.com/articles/inverted-pyramid/); [Diátaxis](https://diataxis.fr/); [Google developer style on tables](https://developers.google.com/style/tables)
