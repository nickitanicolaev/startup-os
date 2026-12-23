# Build status

| Phase | Scope | Date | Pull request | Checks |
|---|---|---|---|---|
| P1 | Core skeleton, config, scanners, scripts, hooks, in-house tracker | 2026-12-23 | [#1](../../pull/1) | all green |
| P2 | Contract docs, core skills, output style, rules, design notes | 2026-12-23 | [#2](../../pull/2) | all green |
| P3 | Specialists, craft docs, vendored skills, tracker backends, environment guide | | | |
| P4 | Sync, migrations, scaffold prompt, scheduled-task templates, v0.1.0 | | | |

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

## Open for P3

- The docs already point to four craft pages that P3 adds: `pm-craft`, `founder-craft`, `stage-gates` and `prose-discipline` in `os/craft/`. `PENDING` in `tests/test_docs.py` lists them. Empty it when they exist.
- `os_drift.py` does not check paths that start with `os/`. Add `os/` to `TOP_DIRS` in P3, together with the craft pages.
- No specialist exists yet. The docs refer to `.claude/agents/*.md` without a count.
