# Environment guide

**The core needs nothing: no key, no connector, no extra host.** Tasks are files in this repository, the router is off, and the calendar is off. Each module below is optional. Turn one on in `.claude/os.config.json`, set up what it needs, then run `python3 .claude/state/scripts/health_check.py`.

| Module | Turn it on with | Host | Key or connector |
|---|---|---|---|
| Plane tasks | `tracker.backend: "plane"` | `api.plane.so`, plus the storage host for attachments | key `PLANE_API_KEY`, header `X-API-Key` |
| Linear tasks | `tracker.backend: "linear"` | none | the Linear connector |
| GitHub tasks | `tracker.backend: "github"` | none | a GitHub connector or MCP server with issue tools |
| Model router | `router.enabled: true` | `api.typesafe.ai` | key `TYPESAFE_API_KEY`, header `Authorization: Bearer` |
| Calendar | `ceremony.calendar: true` | none | a calendar connector |
| Product code | `dev_repo` | your git host | access to that repository |

## Keys

**A key never goes into this repository, the config or a chat.** `os_config.py` rejects a config field that looks like one.

- **Cloud sessions**: open the environment's settings at claude.ai/code and save the key under **Network secrets** for its host, with the header from the table. The proxy adds it to each request. The session never sees it, and the scripts send a placeholder that gets replaced.
- **Where network secrets are not offered**: use an environment variable with the name from the table. Everyone who uses that environment can read it.
- **On your computer**: export the variable in your shell.

**Hosts.** A host with a network secret is reachable without another step. Any other host goes under **Network access**, in the list of allowed domains. Connectors need no host, because their traffic doesn't go through the session.

The current steps are in the [cloud environment documentation](https://code.claude.com/docs/en/cloud-environments).

## Trackers

Pick one. Moving existing tasks to another tracker is manual work, so choose early.

**Plane**

```json
"tracker": {"backend": "plane", "plane": {"workspace": "<slug>", "project_id": "<project UUID>"}}
```

- The slug and the project's UUID are both in the project's web address.
- Self-hosted: add `"api": "https://<your host>/api/v1"` to the `plane` block, and use that host for the key.
- Attachments go to a storage host that Plane names in its answer. If one fails with a network error, allow the host in the message.

**Linear**

```json
"tracker": {"backend": "linear", "linear": {"team": "<team name or key>"}}
```

**GitHub**

```json
"tracker": {"backend": "github", "github": {"repo": "<owner/name>"}}
```

- Issues of a public repository are public. Use a private one.

With Linear and GitHub, a script can't call the connector. It prints the call, the agent makes it and hands the result back: see "Agent calls" in the `/task` skill. A session without the connector can't read or change tasks, and says so.

**Status map.** The OS has its own statuses, and each tracker starts with a default map. If your board uses other names, add them:

```json
"status_map": {"in-progress": "Doing"}
```

`prefixes` and `status_map` stay in the `tracker` block next to the backend's own block.

## Model router

The router asks an outside service which model and effort fit each specialist launch. It sends the agent type, the description and the `ROUTING:` line, with the names it knows from the wiki removed. It sends no prompt and no document.

While `router.enabled` is false, the hook returns before it reads or sends anything. To pause it for a while, create the file `.claude/state/jev_router_off`.

## Calendar

Set `ceremony.calendar` to `true` and `ceremony.calendar_id` to the calendar's ID. `/register` then offers to add a deliverable's deadline.

## Product code: two repositories in one session

Set `dev_repo` to `{"repo": "<owner/name>", "branch": "main", "authors": []}` and attach both repositories to the session. The guards keep the product code read-only.

**Hooks don't load there on their own.** A cloud session with several repositories starts in the folder above them and doesn't read the hooks of any. The guards are then off, and nothing says so except the health check (`hooks-live`). Paste this into the environment's **Setup script** and set the first line:

```bash
#!/bin/bash
NAME="<folder name of this repository>"
REPO=$(ls -d /home/*/"$NAME" 2>/dev/null | head -n 1)
if [ -f "$REPO/.claude/settings.json" ]; then
  python3 - "$REPO" <<'PY' || true
import json, pathlib, sys
repo = pathlib.Path(sys.argv[1])
hooks = json.loads((repo / ".claude/settings.json").read_text())["hooks"]
target = repo.parent / ".claude/settings.json"
target.parent.mkdir(exist_ok=True)
data = json.loads(target.read_text()) if target.exists() else {}
data["hooks"] = json.loads(json.dumps(hooks).replace("$CLAUDE_PROJECT_DIR", str(repo)))
target.write_text(json.dumps(data, indent=2) + "\n")
PY
else
  echo "startup-os: $NAME not found, hooks not installed"
fi
exit 0
```

Then:

1. Start a **new** session. A running one doesn't pick up the script.
2. Run the health check. `hooks-live` must be `ok`.
3. If it isn't, work in a session with this repository alone.

- The script always ends with success, because a failing setup script can stop the session from starting.
- The result is cached for about two days. After an update that adds or removes a hook, save the environment's setup script again with a small change, so that it runs again.
- **Threads of a project** on claude.ai also skip repository hooks, even with one repository. Check `hooks-live` there too.

## Updates: startup-os next to this repository

The `os-sync` [scheduled task](scheduled-tasks/os-sync.md) needs read access to `startup-os` and both repositories attached. No key and no extra host. Hooks don't load in that session (see above), which is fine: the task writes only what `os_sync.py` tells it to.

## What the health check says

| Line | Fix |
|---|---|
| `tracker` fail, key missing | Save the key for the host (see Keys) |
| `tracker` fail, wrong block | Correct the `tracker` block in the config |
| `hooks-live` fail | The setup script above |
| `dev-repo` fail | Attach the repository to the session, or set `OS_DEV_REPO` to a local checkout |
| `router` warn | The service answers with errors. Launches still run on their default models. |
| `ceremony` fail | Set `ceremony.calendar_id` |
