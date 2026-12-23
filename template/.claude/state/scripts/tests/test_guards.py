"""Tests for the guard hooks: dev repo (bash + file), raw/, subagent write scope, protected people
and work/ placement, and the local-hook dispatcher.

Run:  python3 -m unittest discover -s .claude/state/scripts/tests -v
Every hook runs as a subprocess from cwd /tmp, in a workspace built by os_fixture.
"""
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import os_fixture as F

D, W = "@D@", "@W@"  # the dev repo checkout and the workspace, filled in by GuardCase.fill
DP = 'git -C "$(python3 .claude/state/scripts/dev_repo.py --path)"'

DENY = [
    "git -C acme-app commit -m x", f"git -C {D} commit -m x",
    "cd ../acme-app && git push origin main", f"echo hi > {D}/README.md", f"rm -rf {D}",
    # heredocs: only text bodies are ignored; the opening line and script bodies are checked
    f"cat <<'EOF' > {D}/README.md\nhello\nEOF", f"cat <<'EOF' | tee {D}/n.md\nx\nEOF",
    f"cat <<'EOF' | bash\ncd {D} && git push origin main\nEOF", f"bash <<'EOF'\ncd {D} && git push\nEOF",
    f"cat <<'EOF' | git -C {D} apply\n--- a\nEOF", f"cat <<'EOF'; git -C {D} push --force\nx\nEOF",
    f"bash -c \"$(cat <<'EOF'\ncd {D} && git commit -am wip\nEOF\n)\"",
    f"eval \"$(cat <<'EOF'\ngit -C {D} checkout -- .\nEOF\n)\"",
    # indirect paths: dev_repo.py --path, $OS_DEV_REPO, $DEV, assigned variables
    f"{DP} pull --ff-only origin main", f"{DP} checkout origin/main -- docs/x.md",
    'git -C "$OS_DEV_REPO" reset --hard', 'git -C "$DEV" commit -m x',
    'D=$(python3 .claude/state/scripts/dev_repo.py --path); git -C "$D" checkout -b x',
    f'X={D}\ngit -C "$X" push origin main',
    # plumbing, git-core binaries, long option chains, env-selected repos
    f"git -C {D} read-tree --reset -u HEAD", f"git -C {D} update-ref refs/heads/main HEAD~1",
    f"git -C {D} remote set-url --push origin https://e.invalid/x.git", f"git -C {D} config user.email x",
    f"git -C {D} branch -f main HEAD~3", f"cd {D} && /usr/lib/git-core/git-commit -am x",
    f"git -C {D} -c a.b=c -c user.name=Claude -c user.email=a@example.com commit -am x",
    f"GIT_DIR={D}/.git git commit -m x", f"git --git-dir={D}/.git --work-tree={D} commit -am x",
    # non-git writes
    f"python3 -c \"open('{D}/x.md','w').write('x')\"", f"touch {D}/x", f"perl -pi -e s/a/b/ {D}/README.md",
    f"cd {D} && echo x > README.md", f"cd {D} && sed -i s/a/b/ README.md", f"echo x >| {D}/x",
    f"ln -sf /tmp/x {D}/link", f"find {D} -name '*.pyc' -delete", f"cp /tmp/x {D}/docs/",
    f"mv {D}/README.md /tmp/", f"echo $(git -C {D} commit -m x)",
    f"python3 - <<'EOF'\nfrom pathlib import Path\nPath('{D}/x.md').write_text('x')\nEOF",
]
ALLOW = [
    f"git -C {D} fetch --prune --quiet origin main", f"git -C {D} log origin/main -5",
    "git commit -m \"$(cat <<'EOF'\nfix: read the acme-app/ checkout\nEOF\n)\"",
    "git add -A && git commit -q -F - <<'EOF'\nmsg about acme-app/ and rm -rf\nEOF",
    f"{DP} log -1 --format=%H origin/main -- docs/x.md", f"{DP} ls-files docs/x.md",
    'git commit -m "chore: remove the submodule acme-app"',
    "git add -A && git commit -m 'fix(os): read acme-app' && git push",
    'git commit -m "docs: dev repo now at @D@/"',
    f"cp {D}/docs/status.md /tmp/x/", f'grep -rn "rm -rf" {D}/scripts',
    f"git -C {D} log --oneline -- docs/notes/", f"git -C {D} log --grep=revert --oneline",
    f"git -C {D} log origin/main --oneline --grep='merge: lin/dev-1932'",
    f"git -C {D} stash list", f"git -C {D} tag --list", f"git -C {D} branch -r --contains abc123",
    f"git -C {D} show origin/main:data/ref/x.md", f"git -C {D} config --get remote.origin.url",
    "git -C \"$DEV\" fetch --quiet --shallow-since=\"3 days ago\" origin '+refs/heads/*:refs/remotes/origin/*'",
    f"cd {D} && git log -3 > /tmp/log.txt", f"git -C {D} diff HEAD~1 2>&1 | head",
    "python3 - <<'EOF'\nfrom pathlib import Path\np=Path('AGENTS.md'); s=p.read_text()\n"
    "s=s.replace('acme-app/ (checkout)','x')\np.write_text(s)\nEOF",
]
DENY_WRAPPED = [
    f"if [ -d {D} ]; then git -C {D} pull --ff-only; fi",
    f'for r in @W@ {D}; do git -C "$r" pull --ff-only; done',
    "{ " + f"git -C {D} reset --hard; " + "}", f"! git -C {D} commit -am x", f"if true; then rm -rf {D}/src; fi",
    f"timeout 60 git -C {D} pull --ff-only", f"timeout -k 5 60 git -C {D} reset --hard",
    f"nice -n 10 git -C {D} reset --hard", f"sudo -u root git -C {D} reset --hard",
    'git -C "${OS_DEV_REPO:-@D@}" pull --ff-only',
    'NM="${OS_DEV_REPO:-$HOME/acme-app}" && git -C "$NM" reset --hard origin/main',
    f"cp /tmp/patched.py \\\n  {D}/src/app.py", f"git -C {D} \\\n  pull --ff-only",
    f"bash -lc 'git -C {D} push'", f"cd {D} && python3 - <<'EOF'\nopen('README.md','w').write('x')\nEOF",
    f"printf '%s\\n' {D} | xargs -I% git -C % pull --ff-only", "printf x @D@ | xargs -I{} git -C {} pull", f"git -C {D} fetch origin main:main",
    f"cd {D} && uv sync --extra dev", f"make -C {D} build", f"cd {D} && ./scripts/fix.sh",
    f"bash <<< 'git -C {D} push'", f"env -C {D} git commit -am x", f"git worktree add {D}/wt",
    f"export GIT_DIR={D}/.git; git commit -m x", f"git clone https://x/y.git {D}",
    f"tee >(cat > {D}/x) < /dev/null", f"tar -xzf /tmp/a.tgz -C {D}", f"curl -sSo {D}/x https://e.invalid",
    f"git -C {D} diff --output=patch.txt", f"(cd {D} && git commit -am x)",
]
ALLOW_WRAPPED = [
    "python3 - <<'EOF'\nfrom pathlib import Path\np=Path('AGENTS.md'); s=p.read_text()\n"
    "p.write_text(s.replace('acme-app/ (checkout)', 'acme-app dev repo'))\nEOF",
    "perl -pi -e 's/submodule/acme-app/g' wiki/overviews/design.md",
    f"(cd {D} && git log -1 --format=%h); git add -A && git commit -m 'sync'",
    "git commit -m 'run `git -C @D@ push` never'",
    f"cd {D} && grep -rn TODO src | head", f"cd {D} && ls -la && git status",
    "find @D@ -name '*.md' -exec grep -l invoice {} +",
    f"git -C {D} fetch --quiet --unshallow origin +refs/heads/main:refs/remotes/origin/main",
    f"timeout 60 git -C {D} fetch origin", f"if [ -d {D} ]; then git -C {D} log -1; fi",
    f"git clone {D} /tmp/copy", f"python3 @W@/.claude/state/scripts/dev_repo.py --fetch --path",
]


class GuardCase(unittest.TestCase):
    """A workspace next to a dev repo checkout, both under a temp home folder."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        home = Path(cls.tmp.name).resolve()
        cls.ws = F.workspace(home / "acme-os")
        cls.dev = home / F.DEV_NAME
        cls.make_repo(cls.dev, F.DEV_ORIGIN)
        cls.home = home

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def make_repo(path, origin):
        path.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        subprocess.run(["git", "-C", str(path), "remote", "add", "origin", origin], check=True)

    def fill(self, s):
        return s.replace("@D@", str(self.dev)).replace("@W@", str(self.ws))

    def hook(self, name, payload, env=None, ws=None):
        p = F.run_hook(ws or self.ws, name, payload, cwd="/tmp", env={"HOME": str(self.home), **(env or {})})
        self.assertEqual((0, ""), (p.returncode, p.stderr.decode()), payload)
        return p

    def bash(self, cmd, cwd="@W@", env=None, ws=None, name="dev_repo_bash_guard"):
        payload = {"tool_name": "Bash", "tool_input": {"command": self.fill(cmd)}, "cwd": self.fill(cwd)}
        return F.decision(self.hook(name, payload, env, ws))

    def write(self, name, path, tool="Write", ws=None, env=None, **ti):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        return F.decision(self.hook(name, {"tool_name": tool, "tool_input": {key: self.fill(path), **ti}}, env, ws))


class TestDevRepoBashGuard(GuardCase):
    def check(self, want, commands):
        for cmd in commands:
            self.assertEqual(want, self.bash(cmd), cmd)

    def test_writes_are_denied(self):
        self.check("deny", DENY)

    def test_reads_and_text_mentions_are_allowed(self):
        self.check("allow", ALLOW)

    def test_writes_behind_keywords_wrappers_and_builds_are_denied(self):
        self.check("deny", DENY_WRAPPED)

    def test_reads_behind_keywords_and_wrappers_are_allowed(self):
        self.check("allow", ALLOW_WRAPPED)

    def test_working_directory_and_override(self):
        self.assertEqual("deny", self.bash("git commit -am x", cwd="@D@"))
        self.assertEqual("allow", self.bash("git log -3", cwd="@D@"))
        self.assertEqual("allow", self.bash("git commit -am x"))
        self.assertEqual("deny", self.bash("rm ../README.md", cwd="@D@/src"))
        self.assertEqual("deny", self.bash("python3 tool.py", cwd="@D@"))
        self.assertEqual("allow", self.bash("python3 -c 'print(1)'", cwd="@D@"))
        env = {"OS_DEV_REPO": "/tmp/acme-elsewhere"}
        self.assertEqual("deny", self.bash("git -C /tmp/acme-elsewhere push origin main", env=env))
        self.assertEqual("allow", self.bash("git -C /tmp/acme-elsewhere log", env=env))

    def test_checkout_under_another_name_is_known_by_its_origin(self):
        other = self.home / "renamed"
        self.make_repo(other, f"git@example.com:{F.DEV_SLUG}.git")
        self.assertEqual("deny", self.bash(f"git -C {other} commit -am x"))
        self.make_repo(self.home / "unrelated", "https://github.com/acme-robotics/website")
        self.assertEqual("allow", self.bash(f"git -C {self.home}/unrelated commit -am x"))

    def test_malformed_input_is_silent(self):
        for raw in ('{"tool_input":"x"}', "[1,2]", '{"tool_input":{"command":123}}', "not json"):
            self.assertEqual("allow", F.decision(self.hook("dev_repo_bash_guard", raw)))

    def test_off_without_a_dev_repo(self):
        ws = F.workspace(self.home / "no-dev", dev_repo=None)
        self.assertEqual("allow", self.bash("git -C @D@ push", ws=ws))
        self.assertEqual("allow", self.write("dev_repo_file_guard", "@D@/x.md", ws=ws))


class TestDevRepoFileGuard(GuardCase):
    def test_paths(self):
        os.symlink(self.dev, self.home / "devlink")
        for path, want in (("acme-app/src/app.py", "deny"), ("@D@/src/app.py", "deny"),
                           (f"{self.home}/devlink/x.md", "deny"), ("@D@x/README.md", "allow"),
                           ("@W@/wiki/acme-app-notes.md", "allow"), ("work/marketing/deliverables/doc.md", "allow")):
            for tool in ("Write", "Edit", "NotebookEdit"):
                self.assertEqual(want, self.write("dev_repo_file_guard", path, tool), (tool, path))
        env = {"OS_DEV_REPO": "/tmp/acme-elsewhere"}
        self.assertEqual("deny", self.write("dev_repo_file_guard", "/tmp/acme-elsewhere/README.md", env=env))
        self.assertEqual("allow", self.write("dev_repo_file_guard", "/tmp/acme-elsewherex/README.md", env=env))


class TestRawGuard(GuardCase):
    def sentinel(self, target, age=0):
        p = self.ws / ".claude/state/pm_confirmed_raw_write.json"
        p.write_text(json.dumps({"target": target}))
        os.utime(p, (time.time() - age,) * 2)
        self.addCleanup(lambda: p.unlink(missing_ok=True))

    def test_only_this_repos_raw_is_denied(self):
        for path, want in (("raw/meetings/a.md", "deny"), ("@W@/raw/a.pdf", "deny"), ("@W@/wiki/../raw/a.md", "deny"),
                           ("raw/pm-notes/n.md", "deny"), ("raw/README.md", "deny"),
                           ("work/sales/raw/a.md", "allow"), ("/tmp/raw/a.md", "allow"), ("wiki/raw-data.md", "allow")):
            self.assertEqual(want, self.write("raw_immutable_guard", path), path)

    def test_fresh_sentinel_opens_exactly_one_carve_out(self):
        self.sentinel("raw/pm-notes/n.md")
        self.assertEqual("allow", self.write("raw_immutable_guard", "raw/pm-notes/n.md"))
        self.assertEqual("deny", self.write("raw_immutable_guard", "raw/pm-notes/other.md"))

    def test_stale_or_out_of_scope_sentinel_does_not(self):
        self.sentinel("raw/pm-notes/n.md", age=600)
        self.assertEqual("deny", self.write("raw_immutable_guard", "raw/pm-notes/n.md"))
        self.sentinel("raw/meetings/a.md")
        self.assertEqual("deny", self.write("raw_immutable_guard", "raw/meetings/a.md"))


class TestSubagentScopeGuard(GuardCase):
    G = "subagent_scope_guard"

    def active(self, writes, age=0):
        p = self.ws / ".claude/state/subagent_active.json"
        p.write_text(json.dumps({"skill": "hello", "authorized_writes": writes}))
        os.utime(p, (time.time() - age,) * 2)
        self.addCleanup(lambda: p.unlink(missing_ok=True))

    def mcp(self, tool):
        return F.decision(self.hook(self.G, {"tool_name": tool, "tool_input": {"title": "x"}}))

    def test_silent_without_a_running_subagent(self):
        self.assertEqual("allow", self.write(self.G, "AGENTS.md"))
        self.assertEqual("allow", self.bash("git commit -m x", name=self.G))
        self.active(["wiki/states/*.md"], age=3600)  # left behind by a stopped skill
        self.assertEqual("allow", self.write(self.G, "AGENTS.md"))

    def test_only_declared_files(self):
        self.active(["wiki/states/*.md"])
        for path, want in (("wiki/states/a.md", "allow"), ("@W@/wiki/states/a.md", "allow"), ("wiki/index.md", "deny"),
                           ("wiki/states/../index.md", "deny"), ("/tmp/wiki/states/a.md", "deny"),
                           (".claude/state/subagent_active.json", "allow")):
            self.assertEqual(want, self.write(self.G, path), path)

    def test_git_and_tracker_writes(self):
        self.active(["wiki/states/*.md"])
        tracker = "python3 .claude/state/scripts/tracker.py"
        for cmd, want in (("git commit -m x", "deny"), ("git -C . push", "deny"), ("git log -3", "allow"),
                          (f"{tracker} create --title x", "deny"), (f"{tracker} list", "allow"),
                          (f"{tracker} view --write", "deny"), ("rm .claude/state/subagent_active.json", "allow"),
                          ("rm .claude/state/subagent_active.json; git push", "deny")):
            self.assertEqual(want, self.bash(cmd, name=self.G), cmd)
        for tool, want in (("mcp__Plane__create_work_item", "deny"), ("mcp__linear__save_issue", "deny"),
                           ("mcp__my-account__updateTask", "deny"), ("mcp__linear__list_issues", "allow"),
                           ("mcp__Docs__read_doc", "allow")):
            self.assertEqual(want, self.mcp(tool), tool)
        self.active(["tasks/*.md"])
        self.assertEqual("allow", self.bash(f"{tracker} create --title x", name=self.G))
        self.assertEqual("deny", self.mcp("mcp__linear__save_issue"))


class TestWorkGuard(GuardCase):
    G = "work_guard"

    def test_kind_split_placement(self):
        (self.ws / "work/sales").mkdir(parents=True, exist_ok=True)
        (self.ws / "work/sales/old-root.md").write_text("x")
        for tool, path, want in (("Write", "work/sales/new.md", "deny"), ("Write", "@W@/work/sales/new.md", "deny"),
                                 ("Write", "work/sales/README.md", "allow"), ("Write", "work/sales/old-root.md", "allow"),
                                 ("Edit", "work/sales/old-root.md", "allow"), ("Write", "work/research/n.md", "allow"),
                                 ("Write", "work/sales/deliverables/d.md", "allow")):
            self.assertEqual(want, self.write(self.G, path, tool, content="x"), (tool, path))

    def test_protected_person_files_ask(self):
        rel = "work/relations/reference/a.md"
        self.assertEqual("ask", self.write(self.G, "work/product/deliverables/plan-GRACE-v1.md", content="x"))
        self.assertEqual("ask", self.write(self.G, rel, "Edit", new_string="for Grace"))
        self.assertEqual("allow", self.write(self.G, rel, "Edit", new_string="for Lin"))
        self.assertEqual("allow", self.write(self.G, rel, "Edit", new_string="graceful"), "whole words only")
        self.assertEqual("allow", self.write(self.G, "wiki/entities/people/grace-sample.md", content="x"))
        self.assertEqual("ask", self.write(self.G, "out/grace-audit.pdf", content="x"))
        self.assertEqual("allow", self.write(self.G, ".claude/state/build-scripts/make_grace_pdf.py", "Edit", new_string="x"))

    def test_protected_person_commands(self):
        s = ".claude/state/build-scripts/make_grace_audit_pdf.py"
        for cmd in (f"python3 -I {s}", f'python3 "@W@/{s}"', f'python3 "$CLAUDE_PROJECT_DIR"/{s}', f"python3 -W ignore {s}",
                    f"python3.12 {s}", "cd x\n./scripts/grace_pack.sh", "timeout 120 ./scripts/grace.sh",
                    'bash -c "./scripts/grace.sh"', "env A=1 python3 gen_grace.py", "pandoc a.md -o out/grace-audit.pdf",
                    "chromium --print-to-pdf=out/grace.pdf x.html", 'weasyprint in.html "out/Grace audit.pdf"',
                    "cat > work/relations/reference/a.md <<'EOF'\nfor Grace\nEOF",
                    "cp a.md work/relations/deliverables/b-grace.md",
                    "soffice --convert-to pdf --outdir out/grace-pack x.docx"):
            self.assertEqual("ask", self.bash(cmd, name=self.G), cmd)
        for cmd in ("grep -rn grace wiki/ > /tmp/hits.txt", f"cat {s}", f"git add {s}", "python3 -m py_compile x.py",
                    "cat raw/meetings/grace_call.md 2>/dev/null", "head -40 raw/pm-notes/grace-prep.md 2>&1 | cut -c1-200",
                    "wc -l archive/old/grace-plan.md > /tmp/count.txt", "grep -rn grace work/ 2>/dev/null | head",
                    "ls work/relations/deliverables/ 2>/dev/null | grep -i grace", "du -sh x/grace",
                    'git commit -m "python3 gen_grace.py"', "sed -i 's/a/b/' wiki/entities/people/grace-sample.md"):
            self.assertEqual("allow", self.bash(cmd, name=self.G), cmd)
        self.assertEqual("allow", self.bash("sed -i 's/a/b/' entities/people/grace-sample.md", cwd="@W@/wiki", name=self.G))

    def test_reason_names_the_founder(self):
        p = self.hook(self.G, {"tool_name": "Write", "tool_input": {"file_path": "work/sales/deliverables/grace.md"}})
        self.assertIn("Ada, approve only", p.stdout.decode())

    def test_no_people_or_no_config_keeps_the_placement_rule(self):
        for name, over in (("nobody", {"protected_people": []}), ("broken", {"timezone": "Mars/Base"})):
            ws = F.workspace(self.home / name, **over)
            self.assertEqual("allow", self.write(self.G, "work/relations/deliverables/grace.md", ws=ws, content="x"))
            self.assertEqual("deny", self.write(self.G, "work/sales/new.md", ws=ws, content="x"))

    def test_malformed_input_is_silent(self):
        self.assertEqual("allow", F.decision(self.hook(self.G, "{not json")))


class TestLocalHooks(GuardCase):
    def local(self, name, body):
        p = self.ws / f".claude/hooks/local_{name}.py"
        p.write_text(body)
        self.addCleanup(lambda: p.unlink(missing_ok=True))

    def answer(self, d, reason):
        return ("import json\nprint(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', "
                f"'permissionDecision': {d!r}, 'permissionDecisionReason': {reason!r}}}}}))\n")

    def run_local(self, event="PreToolUse", tool="Write"):
        return F.run_hook(self.ws, "local_hooks", {"hook_event_name": event, "tool_name": tool, "tool_input": {}}, cwd="/tmp")

    def test_silent_without_local_hooks(self):
        self.assertEqual(b"", self.run_local().stdout)

    def test_deny_beats_ask_and_header_limits_the_tool(self):
        self.local("a", "# os-hook: PreToolUse Write|Edit\n" + self.answer("ask", "sure?"))
        self.local("b", "# os-hook: PreToolUse Write\n" + self.answer("deny", "never"))
        out = json.loads(self.run_local().stdout)["hookSpecificOutput"]
        self.assertEqual(("deny", "never"), (out["permissionDecision"], out["permissionDecisionReason"]))
        self.assertEqual("ask", F.decision(self.run_local(tool="Edit")))
        self.assertEqual("allow", F.decision(self.run_local(tool="Bash")))
        self.assertEqual("allow", F.decision(self.run_local(event="PostToolUse")))

    def test_exit_2_denies_and_a_crash_is_skipped(self):
        self.local("crash", "raise RuntimeError('x')\n")
        p = self.run_local()
        self.assertEqual((0, b""), (p.returncode, p.stdout))
        self.assertIn(b"local_crash.py skipped", p.stderr)
        self.local("two", "import sys\nprint('blocked here', file=sys.stderr)\nsys.exit(2)\n")
        self.assertIn(b"blocked here", self.run_local().stdout)


class TestHookRegistration(unittest.TestCase):
    def test_every_hook_file_is_registered_by_project_path(self):
        cmds = [h["command"] for groups in json.loads((F.ROOT / ".claude/settings.json").read_text())["hooks"].values()
                for g in groups for h in g["hooks"]]
        for p in F.HOOKS.glob("*.py"):
            if p.name.startswith("local_") and p.name != "local_hooks.py":
                continue
            self.assertTrue(any(f'"$CLAUDE_PROJECT_DIR/.claude/hooks/{p.name}"' in c for c in cmds), p.name)


if __name__ == "__main__":
    unittest.main()
