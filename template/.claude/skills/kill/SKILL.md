---
name: kill
description: Retire an ABANDONED or DEAD work/ doc. Moves its body to work/<domain>/archived/, sets the pointer to archived with a dead marker, cancels the task. Triggers on /kill <path>, "kill this doc", "this is dead", "abandon this", "we're not doing this anymore", "scrap this". Use for a draft that was never finished OR a doc whose work is dead with NOTHING replacing it. NOT for a doc replaced by a fresh version (/supersede) or a succeeded deliverable (/consumed).
---

# Kill a dead or abandoned doc: /kill

You are retiring a document whose work is **dead with no successor**. The body moves to `work/<domain>/archived/`. One of the three retire verbs in `wiki/AGENTS.md` §7. Nothing replaces it, unlike `/supersede`; it did not succeed, unlike `/consumed`.

There are two flows, because a validated document has **banked facts** that would be orphaned.

Run every command from the repository root.

---

## Step 0: Find the pointer and check the entry rules

Find the pointer: `grep -rl "artifact_path: <path>" wiki/pointers/`. Read `artifact_status:`.

**Refuse, and tell the founder why, when:**
1. **No pointer**: it is pointer-exempt or was never registered. Say so and ask.
2. **Already archived**: nothing to do.
3. **A successor exists or is planned**: ask "does anything replace this?" If yes, use `/supersede`, so the chain stays traceable.
4. **It succeeded**: that is `/consumed`.

A reference document can be killed when its subject is dead.

Then branch:
- `in-progress`: **Flow A**
- `validated`, consumed or not: **Flow B**

---

## Flow A: kill a draft that was never validated

No facts were banked, so there is nothing to reconcile.
1. List the links to it, section links included. Show one batch (see Safe link moves).
2. `mkdir -p work/<domain>/archived/`, then `git mv` the body there.
3. Pointer: `artifact_status: archived`, `dead: true`, a `dead` tag, no `superseded_by:`, the earlier path in `old_path:`. TL;DR: "KILLED <date>: abandoned draft, never validated. No successor."
4. Move the approved links.
5. Cancel the task (see Task).
6. `wiki/log.md`: `## [<TODAY>] kill | work/<path> → archived (dead, never validated); no successor`.

---

## Flow B: kill a validated doc (reconcile its facts FIRST)

Its facts are in wiki pages. If the document dies while those pages still state the facts as true, the wiki contradicts itself. So this flow **waits for the founder's decision on each page**. A note in chat is not enough, because the next session cannot see it.

1. **List all dependents:** links, section links, and **residue pages** (search `wiki/concepts/`, `wiki/decisions/`, `wiki/sources/` and `wiki/overviews/` for the path and the slug). For each residue page, quote the claims that lose their support.
2. **Get a decision per residue page:**
   - **keep**: the fact stands on its own. Add `source_killed: <date>` to that page's frontmatter, so `/lint` and later sessions see it.
   - **revise**: the founder gives the new fact. Edit, then continue.
   - **retire it too**: the fact is wrong. Mark the page superseded, or remove the claim. Don't delete the page.
3. `mkdir -p work/<domain>/archived/`, then `git mv` **from the pointer's current `artifact_path:`**. A consumed document sits in `deliverables/done/`; remove its `consumed:` field in the same step.
4. Pointer: `artifact_status: archived`, `dead: true`, a `dead` tag, no `superseded_by:`, the earlier path in `old_path:`. Keep `validated:` as a record. TL;DR: "KILLED <date>: abandoned. Residue: <what was decided>. No successor."
5. Move the approved links.
6. Cancel the task.
7. `wiki/log.md`: `## [<TODAY>] kill | work/<path> → archived (dead, was validated); residue: <decision per page>; no successor`.

---

## Safe link moves (both flows)

- Links follow the moved file on every page type, including `sources_wiki:` and `sources_raw:` paths.
- **Never touch**: `wiki/log.md`; anything under `archive/`; `old_path:` and `derived_from:`; link text, unless it is the old path itself; dated or quoted blocks.
- Match the full old path, never the file name alone. Recompute each link relative to its page.
- One approval per retire: "N links will follow the move: {list}. Reply go, or name any to leave."
- Then read `git diff`: each changed link goes from the full old path to the full new path, nothing else. Stop on anything different.
- Finally `grep -rn '<old full path>' wiki work` hits only `wiki/log.md` and `old_path:` lines, and `python3 .claude/state/scripts/lint_wiki.py --strict` passes.

## Task

`python3 .claude/state/scripts/tracker.py find --key doc:<slug>` gives the ID. Then `python3 .claude/state/scripts/tracker.py cancel <ID> --reason "<why>"`. It reads the task back and exits 1 when the change did not stick.

On a failure, write `task_retire_pending: <ID> cancelled <date>` to the pointer. The next `/task` or `/goodbye` retries it. Never write "cancelled" in the log unless the command said `TRACKER: ok`.

## What NOT to do

- Don't kill a document that has a successor, or one that succeeded.
- Don't leave a residue page stating dead facts without `source_killed:`.
- Don't edit the never-touch surfaces.

## Composition

- `/goodbye` Step 2 routes an abandoned document here.
- `/lint` Check 8 accepts an `archived` pointer with `dead: true` without a successor. It reads the field, not the prose.
