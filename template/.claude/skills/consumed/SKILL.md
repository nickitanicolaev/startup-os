---
name: consumed
description: Retire a SUCCEEDED one-time deliverable that has no successor. Moves its body to work/<domain>/deliverables/done/, keeps the pointer validated and adds consumed:<date>; the task stays done. Triggers on /consumed <path>, "this is consumed", "mark consumed", "this deliverable is done and banked", "retire this finished doc". Use ONLY for a validated deliverable whose value is already in a wiki page. NOT for a replaced doc (/supersede), an abandoned draft (/kill), or a living reference doc.
---

# Retire a consumed deliverable: /consumed

You are retiring a **finished one-time deliverable**: it succeeded, its lasting value is in the wiki (the residue), and it has **no successor**. The body moves to `work/<domain>/deliverables/done/`, out of the way but still linked. One of the three retire verbs in `wiki/AGENTS.md` §7.

**The data model:** consumed is `artifact_status: validated` plus `consumed: <date>`, NOT a fourth status. The task stays **done**, because the deliverable succeeded.

Run every command from the repository root.

---

## Step 0: Find the pointer and check the entry rules

The call names a path, e.g. `/consumed work/product/deliverables/fix-list.md`. Find its pointer: `grep -rl "artifact_path: <path>" wiki/pointers/`.

**Refuse, and tell the founder why, when:**
0. **No pointer.** Refuse before reading any frontmatter: the document is either pointer-exempt (`work/research/`) or was never registered. Register and validate it first. (`/kill` and `/supersede` refuse on this too.)
1. **Not validated.** "This doc is `<status>`. Only a validated deliverable can be consumed. Run `/validate` first, or `/kill` if it is abandoned."
2. **Already consumed.** The pointer has `consumed:`, or the path already contains `/deliverables/done/`. Nothing to do.
3. **Wrong kind.**
   - `reference/`: a living document is maintained, never consumed. Offer `/kill` or `/supersede`.
   - `work/product/scopes/` or `work/product/specs/`: a scope or spec retires when a newer one replaces it (`/supersede`) or when it is abandoned (`/kill`).
   - anywhere else outside `deliverables/`: place it in `deliverables/` first.
4. **It has a successor.** The pointer has `superseded_by:`. Use `/supersede`.

## Step 1: Check the residue exists (the load-bearing check)

**Never assume "validated" means "banked". Verify it.** Look for a page in `wiki/concepts/`, `wiki/decisions/`, `wiki/sources/` or `wiki/overviews/` that names this document as its origin. Search for the path and for the pointer's slug, and leave out the pointer, `wiki/index.md` and `wiki/log.md`.

A hit in `wiki/overviews/` counts only when it is structured: a who-owes-whom row in `team-coordination.md`, or a line that names this document as the source of a fact. A passing mention does not count.

- **Found**: note it. Its link moves in Step 4.
- **None**: STOP. "This validated doc has no residue page. Its facts would be buried in `deliverables/done/`. Write the residue through `/validate` first, or confirm that you want to consume it without." Continue only on an explicit yes.

## Step 2: List what points at it (read-only)

- **Links**: search `wiki/` and `work/` for the full old path and for its relative forms.
- **Section links** into the body: both `<path>#section` and the form where the section stands in the link text. They follow the move too; list them separately, because a renamed section breaks them later.
- The residue's origin link.

Show **one batch**: "N links will follow the move to `done/`: {list}. Reply go, or name any to leave." Never ask link by link.

## Step 3: Move links safely

This is a **move** (same file, new path), so every link follows it on every page type, including `sources_wiki:` and `sources_raw:` paths. **Never touch:**
- `wiki/log.md`
- anything under `archive/`
- the frontmatter keys `old_path:` and `derived_from:`
- link text, unless the text is the old path itself
- a dated or quoted block

**Match the full old path, never the file name alone**: names repeat across folders. Recompute each link relative to the page it is on.

## Step 4: Execute, irreversible steps last

1. `mkdir -p work/<domain>/deliverables/done/`
2. `git mv` the body to `work/<domain>/deliverables/done/<file>.md`. Read the current path from the pointer; don't assume it.
3. Pointer: `artifact_path:` to the new path, add `consumed: <TODAY>`, keep `artifact_status: validated`, add the earlier path to `old_path:`. The TL;DR and Location say "consumed <date>, moved to deliverables/done/".
4. Move the approved links, the residue's origin link included.
5. **Check the diff.** Read `git diff` for every changed link line. Each one may change only full old path to full new path. Stop and show any line that points to a different file, sits on a never-touch surface, or still names the old path.
6. **Task**: no change, it has been done since `/validate`. Verify before you say so: `python3 .claude/state/scripts/tracker.py find --key doc:<slug>`. When it is not `done`, say it and offer to set it.
7. `wiki/log.md`: `## [<TODAY>] consumed | work/<old> → deliverables/done/; residue: <page>`.

## Step 5: Verify

- `artifact_path:` resolves, `consumed:` is set, the status is still `validated`.
- `grep -rn '<old full path>' wiki work` hits only `wiki/log.md`, `old_path:` lines and links the founder chose to leave.
- `python3 .claude/state/scripts/lint_wiki.py --strict` passes.

## What NOT to do

- Don't set `artifact_status: archived` or add `superseded_by:`.
- Don't bury a body without residue (Step 1).
- Don't edit the never-touch surfaces (Step 3).

## Composition

- `/validate` comes before this.
- `/goodbye` Step 2 routes a finished document with no successor here.
- `/supersede` and `/kill` set `archived` and cancel the task. This one keeps both as they are.
