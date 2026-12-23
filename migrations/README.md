# Migrations

A migration changes what a startup owns: the config, or the format of a seed page. `os_sync.py` updates every OS file by itself, so most releases need none.

**Name:** the release that needs it, `v<major>_<minor>_<patch>.py`, for example `v1_0_0.py`. The file has one function:

```python
def migrate(repo):
    """Change files under repo (a pathlib.Path). Return one line per change, for the founder."""
    return ["renamed the config key a to b"]
```

**Rules**

1. It runs once, for a startup whose version is older than the file's name. Several run in order of version.
2. It runs after the OS files are updated and before new seed files are written.
3. It must be safe on a page the founder has rewritten: when it can't find what it expects, it changes nothing and says so in its lines.
4. It never deletes text a founder wrote, uses the standard library only, and never uses the network.
5. It comes with a test in `tests/test_sync.py` and a line in `CHANGELOG.md`. A release with a migration is a major version.
