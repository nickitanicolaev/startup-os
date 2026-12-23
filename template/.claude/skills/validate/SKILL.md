---
name: validate
description: Validate a work/ document on the founder's sign-off. Sets its wiki pointer to validated, adds key conclusions, and writes the durable RESIDUE (locked decision to wiki/decisions/, canonical spec to wiki/concepts/ or an overview, who-owes-whom row to wiki/overviews/team-coordination.md). Triggers on /validate, "validate this", "lock this draft", "this is approved", "promote this to the wiki", "sign off on this". Run only on explicit approval.
---

# Validate a work/ document: /validate

This is the highest-stakes step of the document lifecycle: **the moment a draft's conclusions become settled wiki fact.** Until now the wiki only pointed at the document. Run it ONLY on the founder's explicit sign-off. Never validate on your own.

Run every command from the repository root.

---

## Step 0: Find the document and confirm the sign-off

The call names a path, e.g. `/validate work/brand/deliverables/positioning-brief.md`. Find its pointer: `grep -rl "artifact_path: <path>" wiki/pointers/`. No pointer: run `/register` first.

If the founder hasn't clearly signed off ("approved", "lock it", "this is final"), STOP and ask: "Confirm you're validating `<document>`. Its conclusions will enter the wiki as settled fact. Yes?"

---

## Step 1: Read the document and find the residue

Read it end to end. Identify:
- **Key conclusions**: stable findings that are now safe to cite
- **Durable residue**, by type:
  - a **locked decision**: `wiki/decisions/<date>-<slug>.md` with `decision_status: resolved`
  - a **canonical spec or data contract**: `wiki/concepts/product/<slug>.md`, or a section in `wiki/overviews/<domain>.md`
  - a **who-owes-whom commitment**: a row in `wiki/overviews/team-coordination.md`
  - a **signal it surfaced**: `wiki/signals/<date>-<slug>.md`

The residue is the **locked fact, NOT the whole document.** Don't copy the body. Extract what lasts, and cite the path for the rest.

**Scopes and specs:** a scope banks a decision (what is in, deferred and out, and why). A spec banks a canonical spec. A copy of a developers' spec (`source_of_truth: dev-repo`) needs no residue beyond the pointer.

---

## Step 2: Set the pointer to validated

Use the validated form in [`wiki/templates/pointer.md`](../../../wiki/templates/pointer.md):
- `artifact_status: validated`, `validated: <TODAY>`, `last_reviewed: <TODAY>`
- the TL;DR states the conclusion that matters, now citable
- §Key conclusions lists the approved conclusions, each with a link to its residue page
- `sources_wiki:` lists the residue pages

**Substantive claims enter the wiki here, and only here.**

**Checking a validated document again:** if the conclusions still hold, update only `last_reviewed:`. If one changed, update both dates and rewrite the residue it affects.

---

## Step 3: Write the residue

- **Decision**: run the §10.1 cue card ([`INSTRUCTIONS.md`](../../../INSTRUCTIONS.md)) before you write the page, and §10.3 as well for a company-level bet. Keep the founder's wording and option letters.
- **Spec or concept**: write the canonical version.
- **Coordination**: add or update the row.

Each residue page cites the document's path as its origin.

---

## Step 4: Index and log

- `wiki/index.md`: update the pointer's line and add the new pages.
- `wiki/log.md`: `## [<TODAY>] validate | work/<path> → validated; residue: <pages>`.

Show the full diff (pointer and every residue page) before you apply it.

---

## Step 5: Close the task

1. `python3 .claude/state/scripts/tracker.py find --key doc:<slug>` gives the ID. The pointer's `task_id:` holds it too.
2. `python3 .claude/state/scripts/tracker.py update-status <ID> done --note "<what it concluded and where the fact now lives>"`
3. `python3 .claude/state/scripts/tracker.py attach <ID> <work path>` attaches the validated file.
4. `python3 .claude/state/scripts/tracker.py view --write` refreshes the task table.

A step that prints no `TRACKER: ok` did not happen. The validation still stands locally: say which step is open and offer `/task` later. A document registered without a task has nothing to close.

---

## What NOT to do

- **Don't validate without explicit sign-off.**
- **Don't copy the body into the residue.** The reasoning stays in `work/`, cited.
- **Don't skip the cue card** on a decision page.
- **Don't validate a `raw/` source.** That is `/ingest`.

---

## Composition

- `/register` comes before this.
- `/handoff` documents are validated here too.
- `/goodbye` Step 2 asks whether a document was approved this session.
- **When the document is finished**, retire it with a verb. Ask: does a named successor replace it?
  - `/consumed <path>`: it succeeded, no successor
  - `/supersede <old> [<new>]`: a fresh document replaces it
  - `/kill <path>`: it is dead, nothing replaces it
