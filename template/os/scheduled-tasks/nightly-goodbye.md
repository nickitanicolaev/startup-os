# Scheduled task: nightly-goodbye

**Default:** daily, 04:52, after the last chat of the day and before `hello`. **Needs:** this repository. **Writes:** the log, the index, a session log, task numbers and one pull request.

A day that nobody closed leaves its work on separate branches. This run folds them together. It makes no judgment call.

## Step 0: Find the checkout or stop

You are in the folder that holds `.claude/skills/goodbye/SKILL.md`. If not, find it. If there is none, reply only "nightly-goodbye: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Fold in the chats

1. `python3 .claude/state/scripts/goodbye_collect.py --merge`
2. For each skipped branch, `python3 .claude/state/scripts/goodbye_collect.py --resolve <branch>`, and resolve it with the rules of Step 0 in the `/goodbye` skill.
3. Two chats disagree on a fact (price, date, status, owner, outcome of a decision): don't guess. Run `git merge --abort` and list the branch for the founder.
4. Nothing folded in and `git status --porcelain` is empty: reply only "Nothing to close for <yesterday's date>." and stop.

An earlier nightly pull request that is still open folds in like any other branch. Say in the new one that it contains the old one.

## Step 2: Only mechanical edits

- **Task numbers**, when `tracker.backend` is `inhouse`: `python3 .claude/state/scripts/tasks.py assign`, then `python3 .claude/state/scripts/tracker.py view --write`
- **One entry in `wiki/log.md`**, at most 60 words, above the newest one: `## [<today>] goodbye | nightly close: folded <N> chats`, the branches, and a `Touched:` line
- **Index counts and `Touched:` lists** that `python3 .claude/state/scripts/goodbye_reconcile.py` reports
- **A session log**, `.claude/state/sessions/<today>-nightly.yaml`: `hello: null`, `scheduled_run: true`, and a `goodbye:` block with the folded branches

Never create or change a decision, a signal, an overview, a commitment or the content of a task. Never touch `raw/`, `work/` or the dev repo. Ask for no feedback and invent none.

## Step 3: Check

```bash
python3 -m unittest discover -s .claude/state/scripts/tests
python3 .claude/state/scripts/os_drift.py --ci
python3 .claude/state/scripts/tasks.py check --final
python3 .claude/state/scripts/lint_wiki.py --strict
```

When one fails and the fix isn't mechanical: go on to Step 4, don't merge, and name the check.

## Step 4: One pull request

1. Commit, push, and open one pull request: "Nightly close <yesterday's date>: <N> chats". The body lists the folded branches, and each branch left out with the fact to decide.
2. Read the founder's setting: `python3 .claude/state/scripts/os_config.py goodbye.auto_merge`
   - `false` (the default): stop here. The founder merges.
   - `true`: the founder gave a standing yes for this one pull request. This replaces the rule of the `/goodbye` skill that a scheduled run is never merged. Merge only when every check on GitHub is green for exactly the commit you pushed (`git rev-parse HEAD`), and no branch or check was left open. Use a merge commit.
3. `main` moved and the merge is refused: fetch it, merge it into your branch with the same rules, push, and wait for the checks again. Once.

## Step 5: The notification

At most 4 lines:

```text
CLOSED <yesterday's date>: <N> chats in one pull request
• <link>, merged | waiting for your merge | open: <reason>
• Not folded in: <topic>, <the fact to decide>
• Check failed: <one line>
```

Leave out the last two when they don't apply.
