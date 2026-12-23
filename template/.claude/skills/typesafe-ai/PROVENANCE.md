# Provenance

- Source: https://github.com/typesafe-ai/skills (official TypeSafe AI plugin `typesafe`, v0.6.2, commit `302eea6`, MIT).
- It is copied into the repository because Claude Code cloud sessions do not load plugins from a repository.
- Local change: `disable-model-invocation: true` in the frontmatter. The skill costs no tokens per turn and runs only when typed as `/typesafe-ai`.
- Purpose here: guidance for writing or tuning Jev questions, such as the router's `QUESTIONS` in `.claude/hooks/jev_router.py`. It routes nothing itself.
- Its live-docs links need `docs.typesafe.ai` on the network allowlist. Without it the skill uses its own text.
- To update: re-copy from a newer tag, re-add the frontmatter line, review the diff.
