# Scheduled task: os-sync

**Default:** Tuesday, 09:22. **Needs:** this repository and `startup-os`, both attached. **Writes:** OS files, one pull request.

It brings the latest release of the operating system into this workspace. `startup-os` is read-only here. What an update touches:
- **Updated:** OS files, the managed block in `.gitignore` and `.gitattributes`, and the parts of `.claude/settings.json` you didn't change
- **Never touched:** `COMPANY.md`, your pages, documents and tasks, every `local_*.py` and `local-*` file, and everything in `exclude`
- **The config** changes only through a migration, which the release notes name

## Step 0: Find both checkouts or stop

You are in the folder that holds `.claude/os.lock.json`. The other checkout has `os_sync.py` and `template/` at its root, usually next to this one. If either is missing, reply only "os-sync: attach the workspace repository and startup-os to this scheduled task in claude.ai" and stop.

## Step 1: Is there a new release?

In one call, with the path of the startup-os checkout filled in:

```bash
OS="<path of the startup-os checkout>"
git -C "$OS" fetch --quiet --tags origin
TAG=$(git -C "$OS" tag -l 'v*' --sort=-v:refname | head -n 1)
echo "latest: $TAG"
grep -m 1 '"version"' .claude/os.lock.json
```

- The same version: reply "startup-os: up to date at <version>" and stop.
- No tag: reply "startup-os: no release yet" and stop.
- A pull request for this release is already open: reply with its link and stop.

## Step 2: Unpack the release and look

Never run the script from the checkout itself, because `main` can be ahead of the release:

```bash
OS="<path of the startup-os checkout>"; TAG="<the tag>"
REL=$(mktemp -d) && git -C "$OS" archive "$TAG" | tar -x -C "$REL" && echo "$REL"
python3 "$REL/os_sync.py" . --dry-run
```

- **Exit 0**: go on.
- **Exit 1**: someone edited OS files here. Nothing is written. Don't restore and don't exclude anything yourself: that is the founder's choice. Go to Step 5 with the list.
- **Exit 2**: it can't run. Go to Step 5 with the reason.

## Step 3: Update and check

```bash
python3 "<the unpacked release>/os_sync.py" .
python3 -m unittest discover -s .claude/state/scripts/tests
python3 .claude/state/scripts/health_check.py
python3 .claude/state/scripts/os_drift.py --ci
python3 .claude/state/scripts/lint_wiki.py --strict
```

Don't fix a failing OS file here: the next update would refuse it. Report it.

## Step 4: One pull request

Commit everything the update changed, push, and open "startup-os <version>". The body has:
- the entries of the release's `CHANGELOG.md` between the two versions
- the lines `os_sync.py` printed
- the result of each check. When one is red, open it as a draft.

Never merge it.

## Step 5: The notification

At most 5 lines:

```text
startup-os <old> → <new>: ready to merge | refused | failed
• <link>
• what is new, one line
• Edited here: <files>. Keep yours or take the update?
• Check failed: <one line>
```

**When the founder answers** about an edited file:
- keep it: add the path to `exclude` in `.claude/os.config.json`. It gets no updates from then on.
- take the update: `python3 "<the unpacked release>/os_sync.py" . --restore <path>`. The edit is lost, so save it elsewhere first when it is worth keeping.
