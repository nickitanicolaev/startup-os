# Scheduled task: dev-commit-digest

**Default:** daily, 17:38. **Needs:** this repository and the dev repo, both attached. **Writes:** nothing.

It tells a founder who doesn't read code what the developers did today. Use it only when `dev_repo` is set. Read only in both repositories: no file, commit, pull request or task, and no `/hello`.

## Step 0: Find the checkouts or stop

You are in the folder that holds `.claude/state/scripts/dev_repo.py`. If not, find it. If there is none, reply only "dev-commit-digest: attach the workspace repository to this scheduled task in claude.ai" and stop.

## Step 1: Read the commits

One call, because variables don't survive between calls:

```bash
TZ_NAME=$(python3 .claude/state/scripts/os_config.py timezone)
python3 .claude/state/scripts/os_config.py dev_repo
DEV="$(python3 .claude/state/scripts/dev_repo.py --fetch --path)" || { echo "DEV MISSING"; exit 0; }
git -C "$DEV" fetch --quiet origin '+refs/heads/*:refs/remotes/origin/*'
START=$(TZ="$TZ_NAME" date -d 'today 08:00' --iso-8601=seconds)
echo "DEV=$DEV START=$START"
git -C "$DEV" log --remotes --since="$START" --format='%h|%an|%ae|%cI|%s'
```

- `dev_repo` is `null`: reply only "dev-commit-digest: no dev repo in the config, turn this task off" and stop.
- "DEV MISSING": reply only "DEVELOPERS: repository not attached to this task" and stop.
- In the dev repo run only `fetch`, `log`, `show`, `diff`, `branch` and `ls-tree`.

## Step 2: Work it out

Print none of this:
- **Whose commits**: when `dev_repo.authors` has names, keep commits whose author name or email contains one of them, in any case. Otherwise keep all, without bots.
- **Group** by the ticket in the subject or branch name, else by topic.
- **Shipped** means that the commit is on the configured branch: `git -C <DEV> branch -r --contains <sha>` lists it. Everything else is in progress.
- **Read a diff** only when the subject doesn't say what changes for users. Tests, refactoring, logs and tooling count, but aren't listed.
- **Planned or not**: compare with `wiki/states/current-sprint.md` and the titles in `work/product/scopes/` and `work/product/specs/`. Claim a match only when the document clearly describes the change. Work that nothing covers is off-plan.

## Step 3: The notification

At most 9 lines of at most 50 characters. No ticket numbers. Leave out an empty line.

```text
DEVELOPERS TODAY: <N> shipped, <M> in progress
In the sprint: <a> · Off-plan: <b>
• up to 4 changes, those customers notice first
• "Working on:" and "Off-plan:" mark the others
ASK THEM
1. up to 2 questions on something unclear or risky
Next /hello: <one thing, such as a finished scope>
```

No commits: "DEVELOPERS TODAY: no new commits". Use only facts from commits, diffs and documents. Never guess an intent.
