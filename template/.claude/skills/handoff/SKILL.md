---
name: handoff
description: Write or audit a handoff, a document the founder gives to someone who will build or act on it. Triggers on /handoff, /handoff <slug> (new), /handoff audit <path> (existing), "draft a handoff", "prep this for the team", "make this handoff-ready", "audit this handoff". Starts from wiki/templates/handoff.md, audits against the prose floor and the no-unconfirmed-numbers rule, and says whether it is ready to send. A handoff is a type, not a folder; it lives in its domain's deliverables/.
---

# Write or audit a handoff: /handoff

You are producing a document that someone outside this workspace will build or act on: an engineer, a designer, an accountant, a partner. They must be able to start without asking a question back.

**A handoff is a `type:`, not a folder.** It is born in the `deliverables/` folder of the domain it is *about* (a product spec in `work/product/deliverables/`, an investment memo in `work/finance/deliverables/`), with `type: handoff` in its frontmatter and a `handoff` tag on its pointer. The file name has no `-handoff` suffix. The body never enters the wiki.

Run every command from the repository root.

---

## Step 0: New or audit?

- `/handoff <slug>`, "draft a handoff for X": Step 1.
- `/handoff audit <path>`, "audit this handoff": Step 3.
- Bare `/handoff`: ask which. For a new one, also ask who it is for and which domain it is about.

If the reader is a person in `protected_people`, write it only when the founder asked for this deliverable in this prompt.

---

## Step 1: Write it from the template

Create `work/<domain>/deliverables/<TODAY>-<slug>.md` from [`wiki/templates/handoff.md`](../../../wiki/templates/handoff.md):
- **Frontmatter** holds the connection to the wiki: `type: handoff`, `audience:`, `wiki_pointer:`, `tags:`. No status field: the lifecycle lives on the pointer.
- **Header line**: for whom, status, owner, due date.
- TL;DR, context, scope (in and out), specification, acceptance criteria, open questions, references.

Take the substance from the wiki, and **state the facts in the body instead of linking wiki pages**. The reader has no wiki access.

Then run `/register <path>` with `--tags handoff`. The task gate applies.

---

## Step 2: Audit your own draft

Run Step 3 on it before you hand it back.

---

## Step 3: Audit

- **Clean body.** Each of these finds zero lines in the body:
  - links to the wiki: `grep -nE "\]\([^)]*wiki/" <file>`
  - links to other `work/` files: `grep -nE "\]\([^)]*(work/|\.\./)" <file>`
  - task IDs: `grep -nE "\b[A-Z]{2,6}-([0-9]+|new-[a-z0-9]{6})\b" <file>` (a standard such as ISO-27001 may match; leave it)

  For each hit, state the fact and remove the link, or move the link to the pointer. References the reader can open stay: design files, vendor docs, paths in the product repo.
- **Prose floor and length budgets**: `python3 .claude/state/scripts/prose_lint.py <file>`.
- **No unconfirmed numbers.** Check every cost, price and metric. One that the founder did not confirm reads `TBD, do not cite`, or goes.
- **Every requirement can be built or done as written.** A vague one becomes an open question.
- **Out of scope is written down.**
- **One owner and one deadline**, with the event that forces it.

Report by severity. Clean: set the header to `ready` and say it can be sent. Gaps: list each with its fix, and don't call it ready.

---

## Step 4: Send and validate

- The founder sends it. The workspace sends nothing.
- When it is final, run `/validate <path>`: the locked spec, the decision and the who-owes-whom row enter the wiki there.
- After sending, correct errors in place. If a locked fact changes, validate again.

---

## What NOT to do

- **Never let an unconfirmed number leave the building.**
- **Don't put the body in `wiki/`.**
- **Don't create a handoff folder.**
- **Don't carry the strategic reasoning into it.** It holds what to build, not why we argued about it.
- **Don't call it ready with an open ambiguity in the spec.**

---

## Composition

- `/register` creates the pointer, `/validate` banks the residue.
- `/goodbye` asks which handoffs went out and updates `wiki/overviews/team-coordination.md`.
- A specialist can write the substance. This skill wraps it for transfer.
