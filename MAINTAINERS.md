# Maintaining startup-os

`template/` is the product: exactly what lands in a startup's repository. Everything else in this repository is for maintainers. A session that maintains startup-os does not follow the persona, rituals or guards inside `template/`.

## Rules

1. **No company data.** Every company value is read from `.claude/os.config.json` at runtime. Examples and tests use the company Acme Robotics and the founder Ada Example (`ada@example.com`).
2. **Every file under `template/` is in `os-manifest.json` exactly once.**
   - `os`: synced and overwritten by updates
   - `merge`: `.claude/settings.json`, joined key by key
   - `seed`: created once, then owned by the startup
3. **Placeholders only in seed files.** `scaffold.py` fills three: company, founder and date. An `os` file never holds two opening braces in a row, not even in an f-string or a workflow expression.
4. **The standard library only.** Scripts and hooks run on Python 3.9 without an install.
5. **Hooks find the repository from their own path**, never from the working directory or `CLAUDE_PROJECT_DIR`, and fail open when the config is missing.
6. **OS docs carry no dated history.** They state the rule and its reason.

## Checks

| Command | What it proves |
|---|---|
| `python3 -m unittest discover` | The manifest, the scanner and the scaffold work. It scaffolds a throwaway startup and runs every check inside it, the startup's own tests included. Takes about 2 minutes. It also plays a next release and updates a startup to it. |
| `python3 scan_identifiers.py` | No email outside example.com, UUID, home path, leftover placeholder or binary file |

CI runs both. Never weaken a check, skip a test or mark one as expected to fail.

The identifier scan knows no company names. When you port a change from a company's workspace, also scan contents, paths, commit messages, the branch name and the pull request text against that company's private list of names. The list never enters this repository. Report a hit by file and line, never by its text. This repository is public, and a pushed commit or a draft pull request stays readable: scan before the first push, and push nothing while there is a hit.

## Common changes

- **Add a file to the template:** add it to one class in `os-manifest.json`.
- **Add a hook:** put it in `template/.claude/hooks/`, register it in `template/.claude/settings.json` by its `$CLAUDE_PROJECT_DIR` path, and test it from the working directory `/tmp` in `test_guards.py`.
- **Add or change a skill:** `tests/test_docs.py` checks its name, its links, and that every script and option it cites exists. Skills reach tasks only through `tracker.py`. Never write an example that looks like a real temporary task ID: `tasks.py check --final` would fail on it.
- **Change a contract doc:** keep the section numbers. Scripts, hooks and skills cite them.
- **Add a config key:** add it to `DEFAULTS` in `os_config.py` and to the seed `template/.claude/os.config.json`, and check it in `problems()`.
- **Change a specialist:** `tests/test_docs.py` checks the 13 sections, the frontmatter and the overviews it reads. Company facts never go into a brief. They come from the overviews.
- **Add a copied skill:** read it in full, keep its licence file, and add a row to `template/os/vendored-skills.md`. A test fails without one. Don't add a skill whose licence forbids commercial use, or has none, without the founder's decision.
- **Add a tracker backend:** implement the operations of `tracker.py` in `tracker_remote.py`, with its settings in `TRACKER_BLOCK` and a default status map. Skills and scripts call only `tracker.py`. A backend that works through a connector is a generator that yields `(tool, arguments)`. Its test replays samples from `tests/recorded/`, and no test touches the network.

- **Add a scheduled task:** a page in `template/os/scheduled-tasks/`, with Step 0 "find the checkout or stop", and a row in its `README.md`. Time zone, tracker and merge rights come from the config.
- **Change a seed or the config's format:** old workspaces keep their old file, so write a migration. See [`migrations/README.md`](migrations/README.md).
- **Move, rename or delete an OS file:** change `os-manifest.json`. `os_sync.py` deletes the old path in each startup, unless it was edited there. Never ship a name that starts with `local-` or `local_`: those belong to the startups.

## Release

1. Set `version` in `os-manifest.json` and add the same heading to `CHANGELOG.md`, in words a founder understands. Patch: fixes. Minor: something new. Major: a migration.
2. Merge the pull request when its checks are green.
3. Tag the merge commit and push the tag:

   ```bash
   git fetch origin main
   git tag -a v0.1.0 -m "v0.1.0" origin/main
   git push origin v0.1.0
   ```

Startups install tags, never `main`. A pushed tag is never moved: fix a mistake in the next patch.

## Files

| File | Purpose |
|---|---|
| `scaffold.py` | Writes `template/` into a new repository |
| `os_sync.py` | Updates a startup's workspace to this release |
| `migrations/` | Changes to what startups own, one file per release that needs one. Empty so far. |
| `SCAFFOLD.md` | The prompt that sets up a new startup |
| `.port-state.json` | How far the weekly port from the source workspace has come |
| `scan_identifiers.py` | The identifier scan |
| `os-manifest.json` | File classes, managed blocks, and `source_map`: which path group of the source workspace each part comes from |
| `BUILD-STATUS.md` | What each build phase delivered, with its check results |
| `CHANGELOG.md` | What changed for a startup that uses this |
| `tests/` | Tests of this repository. Tests of the template live in `template/.claude/state/scripts/tests/`. |
