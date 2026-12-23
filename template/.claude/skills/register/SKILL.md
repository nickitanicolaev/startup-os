---
name: register
description: Register a work/ document by writing a descriptive POINTER page into the wiki. Triggers on /register, "register this draft", "register the document", "point the wiki at this"; a hook also reminds the agent when it creates a file under work/. Runs register_pointer.py, which writes the pointer wiki/pointers/<slug>-status.md (descriptive, NO claims), an index line, a log entry and the tracker task. For a new deliverable, asks one question (task and deadline, or none).
---

# Register a work/ document: /register

You are creating the wiki's POINTER to a `work/` document. The pointer **describes and links**. It never carries the document's claims.

`/ingest` is for `raw/` sources. `/register` is for what we write. **Never `/ingest` a `work/` file.**

Run every command from the repository root.

---

## Step 0: Identify the document

The call names a path under `work/`, with its kind folder: `/register work/brand/deliverables/positioning-brief.md`. Called bare: run `python3 .claude/state/scripts/lint_wiki.py --json`, list the `unregistered_work_doc` findings, and ask which to register.

Work out:
- **Domain**: the first folder after `work/`. Kind folders, `scopes/` and `specs/` are not domains.
- **Intent**: one sentence from the title and the first paragraph. What it is FOR, not what it concludes.

**Kind: ask before a new document is placed.** If the path doesn't fix it yet, ALWAYS ask "deliverable or reference?" and state your lean with the test:
- it drives one action and is then finished: `work/<domain>/deliverables/<slug>.md`
- it is kept current as living truth: `work/<domain>/reference/<slug>.md`

**In `work/product/` there are four answers:**
- reference: system-level living truth, such as the roadmap
- **scope**: a boundary set by prioritization (what is in, deferred, out): `scopes/`
- **spec**: behavior set by precision (what a thing does): `specs/`
- another deliverable: `deliverables/`

**For a spec**, also ask `spec_domain` (backend, design or fullstack) and `source_of_truth` (`dev-repo` or `workspace`), and add both to the pointer. A copy of a developers' spec (`source_of_truth: dev-repo`) needs:
- `mirror_of: <dev repo path>` and `mirrored_commit: <sha>` on the pointer. Read the commit live, in one call: `D="$(python3 .claude/state/scripts/dev_repo.py --fetch --path)" && git -C "$D" log -1 --format=%H origin/main -- <dev repo path>`. On a shallow clone (`git -C "$D" rev-parse --is-shallow-repository` prints `true`), run `git -C "$D" fetch --quiet --unshallow origin` first, or the commit may be wrong. Use the branch in `dev_repo.branch`.
- a first line in the body: `> SNAPSHOT of <dev repo path> @ <sha>. The dev repo is canonical. Do not edit; copy it again to update.`

**Slug**: the file name without its date. It must be unique across all pointers, because it names the pointer. When `wiki/pointers/<slug>-status.md` already belongs to another document, rename the new document before you register it. The file name is final from birth: no `-draft`, no `-final`, no status field.

**A handoff** (`type: handoff`) also gets `--tags handoff`.

### Registering many at once

For "backfill all pointers", for example after files were moved in bulk (the hook fires on a write, not on a move):
1. List the `unregistered_work_doc` findings.
2. Show the list with a title and intent for each, and flag duplicates. Wait for a yes.
3. Run Step 2 for each file. Every pointer stays `in-progress` until a real `/validate`.

---

## Step 1: Check it is new

`grep -rl "artifact_path: <path>" wiki/pointers/`. If a pointer exists, stop and report it. Editing a document does not register it again.

---

## Step 2: Run the script

```bash
python3 .claude/state/scripts/register_pointer.py <work/...md> \
  --title "<Title>" --intent "<what it is for, no conclusions>" [--kind "<type>"] [--tags a,b]
```

It writes the pointer, a line in `wiki/index.md`, an entry in `wiki/log.md`, and a tracker task with the key `doc:<slug>`, whose ID lands in `task_id:`. Running it twice changes nothing. It refuses `work/research/`. When the tracker can't be reached, the registration still succeeds: say so in one line and create the task later with `/task`. With Linear or GitHub the output holds a `TRACKER: agent-call` line: make the call and confirm it as `/task` describes under "Agent calls", then write the new ID into the pointer's `task_id:`.

Add `--no-task` when the document needs no task of its own, for example a reference page.

**NO claims.** The intent says "draft pilot terms for the first customers", never what the terms are.

Called by the hook's reminder: run it and confirm in one line. Called by hand: run it with `--dry-run` first and show the output.

---

## Step 3: The task gate (one question)

**When:** the path is under `work/<domain>/deliverables/`, not `done/`. Skip it for other kinds and for a backfill.

Ask once and **wait**. Never invent a task or a date:

> Task + deadline for this doc, or none? (e.g. "Send to the accountant, 2030-01-31")

- **None**: done.
- **A task**:
  1. **Tracker first.** When the task is to finish this document, set the date on its own task: `python3 .claude/state/scripts/tracker.py set-due <ID> <YYYY-MM-DD>`. When it is another action (send it, present it), create one: `python3 .claude/state/scripts/tracker.py create --title "<task>" --prefix <PREFIX> --due <YYYY-MM-DD> --link <work path>`.
  2. **A checkbox on the document**, right after the frontmatter: `- [ ] <task>, due YYYY-MM-DD (<ID>)`.
  3. `python3 .claude/state/scripts/tracker.py view --write`
  4. **Calendar, only when `ceremony.calendar` is true** in the config: ask "Add it to the calendar?" On yes, use the connected calendar tool with `ceremony.calendar_id`. Say it was added only when the tool confirmed it.

The three gates of a deliverable: **kind** (at creation), **task and deadline** (here), **done** (`/validate`, then a retire verb).

---

## What NOT to do

- **Don't put claims in the pointer.** "A brand brief exists, intent: lock the direction", never "the direction is X".
- **Don't write knowledge pages** (decisions, signals, concepts, overviews). That is `/validate`.
- **Don't edit the document**, apart from the checkbox line.
- **Don't invent tasks or deadlines**, and don't put a task only on the document.

---

## Composition

- After this, the document changes freely in `work/`.
- `/validate` is the next step, on sign-off.
- The hook `work_register.py` only reminds. It writes nothing.
