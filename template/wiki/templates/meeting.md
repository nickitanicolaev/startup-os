# Template: type: meeting

**Folder**: `wiki/meetings/<YYYY-MM-DD>-<slug>.md`
**Path depth**: 2 levels (raw refs use `../../raw/...`)

## Authoring discipline (synthesis versus quote)

1. **Quote voices word for word** in §Key findings when the wording matters, in the original language.
2. **Mark synthesis**: "the team agreed X", extracted from a discussion, starts with "(synthesized from ..." or names the speaker.
3. **Link, do not duplicate.** A finding with its own signal page gets a link from §Signals captured. The meeting page is the view of the meeting; the signal page is the view of the signal.

## Frontmatter

- `meeting_date: <YYYY-MM-DD>`: required
- `participants: [<names or person-page slugs>]`
- `format: sync | async | mixed`
- `language: <language of the conversation>`

## Template

```markdown
---
title: <Meeting name>
type: meeting
created: <YYYY-MM-DD>
meeting_date: <YYYY-MM-DD>
participants: [<names or slugs>]
format: sync
language: <language>
sources_raw: [<raw transcript path>]
tags: [<domain>, <other tags>]
---

# <Meeting name>

## TL;DR
<What happened, who said what mattered, what came out of it (≤40 words; AGENTS.md Length budgets)>

## Context
<Date, format, participants, language, agenda or trigger>

## Key findings
<Numbered findings, with quotes where the wording matters>

## Decisions raised
<Links to the decision pages, or `[unwritten: name]`>

## Signals captured
<Links to the signal pages, or `[unwritten: name]`>

## Action items
<Who committed to what, by when. Link task IDs.>

## Connections
- Related entities: [Person](../entities/people/x.md)
- Related decisions: [Decision](../decisions/YYYY-MM-DD-slug.md)
- Related signals: [Signal](../signals/YYYY-MM-DD-slug.md)
- Adjacent meetings: previous, next

## Sources

- [<filename>](../../raw/...): <the transcript>
```
