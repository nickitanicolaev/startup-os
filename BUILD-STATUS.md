# Build status

| Phase | Scope | Date | Pull request | Checks |
|---|---|---|---|---|
| P1 | Core skeleton, config, scanners, scripts, hooks, in-house tracker | 2026-12-23 | [#1](../../pull/1) | all green |
| P2 | Contract docs, core skills, output style, rules, design notes | 2026-12-23 | [#2](../../pull/2) | all green |
| P3 | Specialists, craft docs, vendored skills, tracker backends, environment guide | 2026-12-23 | [#3](../../pull/3) | all green, two limits below |
| P4 | Sync, migrations, scaffold prompt, scheduled-task templates, v0.1.0 | 2026-12-23 | [#4](../../pull/4) | all green, limits below |

## P1 checks

Run in a throwaway repository built from `tests/fixtures/answers.json`:

| Check | Result |
|---|---|
| Unit tests, startup-os | 26 passed |
| Unit tests, throwaway repository | 187 passed, also on Python 3.9 |
| `hello_digest.py --no-fetch` | exit 0, no CRITICAL line |
| `health_check.py`, network off | `OS: OK`, tracker and dev repo `off` |
| `os_drift.py --ci` | 0 findings |
| `lint_wiki.py --strict` | 0 findings |
| `scan_identifiers.py` | 0 findings, here and in the throwaway repository |
| Placeholders in OS files | 0 |
| Manifest | every `template/` path classified once |
| Guard hooks from `/tmp` | each denies its test case |
| Two branches with new tasks | unique IDs after `tasks.py assign`; CI fails on a duplicate |
| Private denylist scan | 0 hits |

## P2 checks

Run in a throwaway repository built from `tests/fixtures/answers.json`:

| Check | Result |
|---|---|
| Unit tests, startup-os | 37 passed, the throwaway repository's own tests included |
| `hello_digest.py --no-fetch` | exit 0, no CRITICAL line |
| `health_check.py`, network off | `OS: OK` |
| `os_drift.py --ci` | 0 findings, over the contract docs, skills, rules and output style |
| `lint_wiki.py --strict` | 0 findings |
| `register_pointer.py` on a new deliverable | creates the pointer and an in-house task |
| `goodbye_collect.py --dry-run` | lists the fixture branch, merges nothing |
| Fold-in, then `tasks.py assign` | every task numbered, `tasks.py check --final` passes |
| `scan_identifiers.py` | 0 findings, here and in the throwaway repository |
| Private denylist scan | 0 hits |

The skills were checked through the scripts they call. No live Claude session has run `/hello` or `/goodbye` in a scaffolded repository yet.

## P3 checks

Run in a throwaway repository built from `tests/fixtures/answers.json`:

| Check | Result |
|---|---|
| Unit tests, startup-os | 47 passed |
| Unit tests, throwaway repository | 212 passed, also on Python 3.9 |
| Plane backend | passes against a mock HTTP server, no network |
| Linear and GitHub backends | pass against recorded samples, no network. See the first limit. |
| Specialists | 9 briefs, 13 sections each, valid model and effort |
| Skills left out on purpose | absent |
| Copied skills | 57, each with a row in `template/os/vendored-skills.md` |
| Model router off | returns before it reads or sends anything |
| Setup script in the environment guide | installs the hooks above two repositories, and `health_check.py` accepts the copy |
| `hello_digest.py`, `health_check.py`, `os_drift.py --ci`, `lint_wiki.py --strict` | no CRITICAL line, `OS: OK`, 0 findings, 0 findings |
| Manifest | every `template/` path classified once |
| `scan_identifiers.py` | 0 findings, here and in the throwaway repository |
| Private denylist scan | 0 hits |

**Limits**

1. The Linear and GitHub samples in `tests/recorded/` were written by hand from the published tool descriptions, not captured from a live server. No backend has run against its real service yet.
2. The setup script ran only in a test, not in a cloud environment.

## P4 checks

| Check | Result |
|---|---|
| Unit tests, startup-os | 76 passed, `os_sync.py` also on Python 3.9 |
| Unit tests, throwaway repository | 214 passed, on Python 3.9 too |
| Scaffold, then sync to the same tag | no diff |
| Sync from one fixture tag to the next | only the changed file and the lock differ |
| An edited OS file | refused and listed, nothing written |
| `.claude/settings.json` | local `permissions` and `env` keys stay, the release's changes come in |
| `local-` files, `local_*.py` and seeds | untouched |
| A file deleted upstream | deleted, with its empty folder |
| Migration runner | ships empty; test migrations run once and in order |
| `hello_digest.py`, `health_check.py`, `os_drift.py --ci`, `lint_wiki.py --strict` | no CRITICAL line, `OS: OK`, 0 findings, 0 findings |
| `scan_identifiers.py` | 0 findings, here and in the throwaway repository |
| Private denylist scan | 0 hits |

**Limits**

1. No agent has followed `SCAFFOLD.md` or a scheduled-task page from start to end yet. Their scripts and options are tested, the instructions are not.
2. The sha256 values in `.port-state.json` come from prompt text copied out of the task list. If one was copied with an error, the first weekly port reports that task as changed.

## Decided for v0.1.0

- **Licences.** The founder decided on 2026-12-23 to release with all copied skills. 8 are non-commercial (CC BY-NC-SA 4.0) and `marketing-engine` has no licence we could find. `template/os/vendored-skills.md` warns about them, and `SCAFFOLD.md` tells each new founder.

## Open after v0.1.0

- The source workspace has a tenth agent, `orchestrator`, and a recurring growth review. Both are newer than the plan and left out.
- Replace the hand-written Linear and GitHub samples with captured ones, after one real run of each.
- Run `SCAFFOLD.md` once for a real startup and fix what the agent stumbles over.
