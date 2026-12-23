# Work-document lifecycle

**One pointer page holds the state of each document we write, from register to validate to retire.** The rules are in [wiki/AGENTS.md §7](../../wiki/AGENTS.md). This page is the detail behind them.

## The model

A document lives in `work/<domain>/<kind>/`. The wiki has one pointer page for it, `wiki/pointers/<slug>-status.md`, and the pointer's `artifact_status: in-progress | validated | archived` is the only lifecycle record. A file is born with its final name. It is never renamed to show a state: no `-draft`, no `-final`. Its conclusions enter the wiki only at `/validate`.

## Kinds

- `reference/`: kept current, never finished
- `deliverables/`: made to drive one action
- `deliverables/done/`: did its job, and its facts are in the wiki
- `archived/`: replaced or dead

Git tracks files, not folders. So each domain has a `README.md` and each empty kind folder a tracked `.gitkeep`. Don't prune them: they are structure, not orphans.

`work/product/` also has `scopes/` and `specs/`. They belong to no other domain. A spec states `spec_domain: backend | design | fullstack` and where the truth is. A copy of a developers' spec carries `mirror_of:`, `mirrored_commit:` and a snapshot banner. It is stale as soon as the original moves on.

## Retiring: does a named successor replace it?

- **`/consumed`**: it succeeded and nothing replaces it. The pointer stays `validated` and gets a `consumed:` date. The skill stops when no wiki page holds the document's facts, so value is never buried.
- **`/supersede`**: a new document replaces it. The old pointer links to the successor. The task is cancelled.
- **`/kill`**: dead, and nothing replaces it. If it had been validated, the founder first decides what happens to the facts it left in the wiki.
- A document kept on purpose as a template or fallback gets `retained: <reason>` by hand.

All three move links to the new path, on every page type, after one approval. They leave `wiki/log.md`, `archive/` and link text alone.

## Moving files safely

1. Record the broken links before you start.
2. Replace full paths, never a bare file name. Two files can share a name.
3. Fix the moved file's own links too, because its depth changed.
4. Afterwards search for the old path. Only the log and `archive/` may still have it.
5. Run `lint_wiki.py --strict`, and check that no link now points to the wrong file.

A bulk move with `mv` doesn't trigger the reminder hook. Run `/register` for each file.

## Two records for one document

A research file in `work/research/` is a source and gets no pointer. When a document has both a source page and a pointer, the source page holds the substance and the pointer holds the status. Neither repeats the other, and they must not disagree.

## The task

`/register` creates one task per document under the key `doc:<slug>`, so running it twice changes nothing. `/validate` closes that task. `/supersede` and `/kill` cancel it. When a cancel can't be confirmed, the pointer gets `task_retire_pending:`, and `/task` tries again later.
