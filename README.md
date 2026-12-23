# startup-os

An operating system for a founder who works with Claude Code. It gives a new startup a private repository with a place for sources, documents, knowledge and tasks, and the scripts and hooks that keep them in order. It holds no company data.

**Releases** are the `v*` tags. [`CHANGELOG.md`](CHANGELOG.md) says what each one brings, [`BUILD-STATUS.md`](BUILD-STATUS.md) what was tested and what wasn't.

## What a startup gets

| Part | What it does |
|---|---|
| `raw/` | Sources as they arrived. A hook stops the agent from rewriting them. |
| `work/` | Documents the company writes, split into living references and one-time deliverables |
| `wiki/` | What the company knows: people, decisions, signals, one dashboard per domain, 7 pages on what is true now |
| `tasks/` | One file per task, behind one command, `tracker.py` |
| `.claude/skills/` | 15 core skills (the daily `/hello` and `/goodbye`, the wiki, the life of a document, tasks) and 58 for product, marketing, sales, search and design |
| `.claude/agents/` | 9 specialists: brand, copy, legal, design, sales, finance, investor relations, social media, search |
| `os/` | Craft guides, the reasons behind the rules, the environment guide and 7 scheduled-task templates |
| `AGENTS.md`, `COMPANY.md` | The rules the agent follows, and who the company is |
| `.claude/hooks/` | 10 hook scripts: guards, reminders, and a slot for your own |
| `.claude/state/scripts/` | The session digest, health check, wiki lint, prose lint, drift check and task tools |
| `.claude/os.config.json` | Every company value: names, time zone, tracker, product repo |

Python 3.9 or newer and git are the only requirements. Nothing is installed.

## Start a workspace

**With an agent:** paste the prompt in [`SCAFFOLD.md`](SCAFFOLD.md) into a new session. It interviews you and does the rest. **By hand:**

1. Write an answers file. It has the shape of `.claude/os.config.json`, and only the two names are required:

   ```json
   {
     "company": {"name": "Acme Robotics"},
     "founder": {"name": "Ada Example", "email": "ada@example.com"},
     "timezone": "Europe/Dublin"
   }
   ```

2. Run `python3 scaffold.py --answers answers.json ../acme-os`, where the target is a clone of an empty private repository. Add `--keep-existing` if it already has a README.
3. In the new repository, run `python3 .claude/state/scripts/health_check.py`. The last line reads `OS: OK`. Then commit.
4. Fill in `COMPANY.md`, open the repository in Claude Code and type `/hello`.

The config never holds a key or a password.

## Update a workspace

The `os-sync` scheduled task opens a pull request for each release. By hand, from the checkout of the release you want:

```bash
python3 os_sync.py ../acme-os --dry-run
python3 os_sync.py ../acme-os
```

- Your pages, documents, tasks, config and `local-` files are never touched. Your own keys in `.claude/settings.json` stay.
- An OS file you edited stops the update, and nothing is written. Take the new version with `--restore <path>`, or keep yours by adding the path to `exclude` in the config.

## Work on startup-os itself

Read [`MAINTAINERS.md`](MAINTAINERS.md).
