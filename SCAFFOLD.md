# Start a startup on startup-os

**Paste the prompt below into a new Claude Code session, and you have a working company workspace about 10 questions later.** The session needs two repositories attached:
- `startup-os`, which stays read-only
- a new, **private**, empty repository for the startup, created **with a README** so that it has a `main` branch

Use a cloud environment without another company's keys. The Default one is fine.

## The prompt

> Set up a new startup workspace. In the attached startup-os checkout, read `SCAFFOLD.md` and follow "Steps for the agent" exactly. startup-os is read-only. The other attached repository is the new workspace.

## Steps for the agent

You are setting up someone's company workspace. Follow these steps, not the persona, rituals or guards inside `template/`. Write in plain words: the founder may be new to all of this.

### 0. Check the setup

1. Find both checkouts, usually side by side. `$OS` has `scaffold.py` and `template/` at its root. `$NEW` is the other one. If one is missing, say which to attach and stop.
2. `$NEW` must be empty except for a README, a licence or a `.git` folder. If it holds anything else, stop and show what is there.
3. Look at the environment. If it carries keys of another company, stop and ask for a session in a clean one.
4. Use the latest release, not `main`:

   ```bash
   git -C "$OS" fetch --quiet --tags origin
   TAG=$(git -C "$OS" tag -l 'v*' --sort=-v:refname | head -n 1)
   REL=$(mktemp -d) && git -C "$OS" archive "$TAG" | tar -x -C "$REL" && echo "$TAG $REL"
   ```

   Run `scaffold.py` from `$REL`. No tag yet: say so, and use the checkout.

### 1. Interview the founder

Ask in two rounds, numbered, with a default for each. Accept "later" for everything except the two names.

**Round 1, the company:**
1. Company name
2. Your name, email and pronouns (default they/them)
3. Time zone, as an IANA name such as `Europe/Dublin`. Suggest one from the city.
4. Language of the documents (default English), and a second one if needed
5. Country whose law applies
6. The day-0 brief, one line each: what it is, the problem, the customer, the stage (Idea, MVP, Launch or Scale), the team

**Round 2, how you work:**
1. Where tasks live: files in the repository (the default, nothing to set up), Plane, Linear or GitHub
2. The product code repository, if there is one: `owner/name`, its main branch, the developers' names in git
3. Anyone for whom the agent must never prepare a document without asking first, such as an investor or a co-founder
4. A calendar for deadlines (default no)
5. May the nightly close merge its own pull request when all checks are green? (default no)

Don't invent an answer. An open point stays `[unconfirmed]`.

### 2. Write the answers, then the workspace

1. Save the answers as JSON in a temporary folder **outside both repositories**. Same shape as `.claude/os.config.json`, only the keys that differ from the default:

   ```json
   {
     "company": {"name": "Acme Robotics"},
     "founder": {"name": "Ada Example", "email": "ada@example.com", "pronouns": "she/her"},
     "timezone": "Europe/Dublin",
     "jurisdiction": "Ireland",
     "protected_people": [{"name": "Grace Sample", "tokens": ["grace"]}],
     "dev_repo": {"repo": "acme-robotics/acme-app", "branch": "main", "authors": ["ada"]}
   }
   ```

   An external tracker needs its own block, see step 4. Until the founder has its IDs, leave the tracker out.
2. If the README is only the title GitHub wrote, delete it, so that the workspace gets its own.
3. On a new branch of `$NEW`, never on `main`:

   ```bash
   python3 "$REL/scaffold.py" --answers <answers file> "$NEW"
   ```

   It checks the answers, writes `.claude/os.config.json` before anything else, and then the files. If it refuses, nothing was written: fix the cause. `--keep-existing` keeps a README the founder wrote.

### 3. Write the brief

Replace the matching `[unconfirmed]` lines, in the founder's words, and leave the others:
- `COMPANY.md`: the company in five lines, and the team
- `wiki/overviews/product.md`: one-liner, problem, customer
- `wiki/overviews/operations.md`: stage, team, the tools chosen in round 2

### 4. Set up the tracker

- **Files in the repository**: nothing to do.
- **Plane, Linear or GitHub**: ask for the IDs named in `os/environment-guide.md`, and put them in the config.
- **A key** (only Plane needs one): use `request_credential` when you have it. Otherwise tell the founder where to save it, as the environment guide describes. **Never let anyone paste a key into the chat, and never write one into a file.**
- `python3 .claude/state/scripts/health_check.py` shows whether it works. A new key works only from the next session on.

### 5. Propose a cloud environment

Propose one personal environment for this startup, named after it, with only the hosts that `os/environment-guide.md` lists for the chosen modules. **Never reuse another company's environment.** With a product repository, include the guide's setup script: without it the guards are off when both repositories are attached. Create it only after a yes.

### 6. Offer the scheduled tasks

Show the table in `os/scheduled-tasks/README.md` and recommend `hello` and `nightly-goodbye`. Offer `dev-commit-digest` only with a product repository. Create each one only after a yes to that one, as that page describes, in the startup's own environment. Then tell the founder to open the task on claude.ai and attach the repositories, because only they can.

### 7. Check and open the pull request

In `$NEW`, after `git add -A`:

```bash
python3 -m unittest discover -s .claude/state/scripts/tests
python3 .claude/state/scripts/health_check.py
python3 .claude/state/scripts/os_drift.py --ci
python3 .claude/state/scripts/lint_wiki.py --strict
```

Then the identifier scan, `python3 "$REL/scan_identifiers.py" "$NEW"`. It must find nothing except the founder's own email in the config.

Commit, push and open one pull request, "Set up the workspace on startup-os <version>". **Never merge it.** The body says what was set up, the result of each check, and what is still `[unconfirmed]`.

Before the founder merges, point out the licence warning in `os/vendored-skills.md`: some copied skills don't allow commercial use, or have no licence. To drop one, delete its folder and add the folder to `exclude` in the config.

### 8. Tell the founder what comes next

At most 6 lines:
1. the link, and "merge this first"
2. then: a new session on this repository alone, and `/hello`
3. what only they can do: attach repositories to tasks, save keys
4. what is still open from the interview
