# startup-os

An operating system for a founder who works with Claude Code. It gives a new startup a private repository with a place for sources, documents, knowledge and tasks, and the scripts and hooks that keep them in order. It holds no company data.

**Status:** in development, no release yet. [`BUILD-STATUS.md`](BUILD-STATUS.md) lists what is built.

## What a startup gets

| Part | What it does |
|---|---|
| `raw/` | Sources as they arrived. A hook stops the agent from rewriting them. |
| `work/` | Documents the company writes, split into living references and one-time deliverables |
| `wiki/` | What the company knows: people, decisions, signals, one dashboard per domain, 7 pages on what is true now |
| `tasks/` | One file per task, behind one command, `tracker.py` |
| `.claude/skills/` | 15 skills: the daily `/hello` and `/goodbye`, the wiki, the life of a document, tasks |
| `AGENTS.md`, `COMPANY.md` | The rules the agent follows, and who the company is |
| `.claude/hooks/` | 10 hook scripts: guards, reminders, and a slot for your own |
| `.claude/state/scripts/` | The session digest, health check, wiki lint, prose lint, drift check and task tools |
| `.claude/os.config.json` | Every company value: names, time zone, tracker, product repo |

Python 3.9 or newer and git are the only requirements. Nothing is installed.

## Start a workspace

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

## Work on startup-os itself

Read [`MAINTAINERS.md`](MAINTAINERS.md).
