"""The contract docs and skills: consistent with each other and with the scripts they call.

Run from the startup-os root: python3 -m unittest discover
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import scaffold

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "template"
SCRIPTS = T / ".claude/state/scripts"
SKILLS = {"consumed", "goodbye", "grill-me", "handoff", "hello", "ingest", "kill", "lint", "orchestrate", "pm-gate",
          "query", "register", "supersede", "task", "validate"}
CONTRACT = ["AGENTS.md", "CLAUDE.md", "COMPANY.md", "INSTRUCTIONS.md", "HOW-TO-USE.md", "wiki/AGENTS.md", "wiki/CLAUDE.md"]
OWN = SKILLS - {"grill-me"} | {"seo-playbook", "smm-playbook"}  # every other skill is a copy of someone's work
AGENTS = {"brand-specialist", "copy-specialist", "finance-specialist", "ir-specialist", "legal-specialist",
          "product-designer", "sales-specialist", "seo-specialist", "smm-specialist"}
SECTIONS = ["Identity and mandate", "Domain primer", "Company context and launch protocol", "Authoritative sources",
            "Working methodology", "File paths and destinations", "Quality criteria", "Anti-patterns",
            "Risk and escalation", "Skills", "Hard constraints", "Pre-delivery self-audit gate", "Handoff protocol"]
LEFT_OUT = {"brand-guidelines", "gdpr-compliance", "prism", "brand-review",
            "grilling", "plane-sync"}


def docs():
    out = [T / n for n in CONTRACT]
    for folder in (".claude/skills", ".claude/agents", ".claude/rules", ".claude/output-styles", "os"):
        out += sorted((T / folder).rglob("*.md"))
    return out


def own_docs():
    """docs() without the copied skills, which write URL paths such as `/pricing` like commands."""
    skills = T / ".claude/skills"
    return [d for d in docs() if skills not in d.parents or d.relative_to(skills).parts[0] in OWN]


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    return dict(re.findall(r"^([\w-]+):[ \t]*(.*)$", text.split("---", 2)[1], re.M)) if text.startswith("---\n") else {}


def usage(script, *args):
    p = subprocess.run([sys.executable, "-B", str(SCRIPTS / f"{script}.py"), *args, "--help"], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else ""


class TestSkills(unittest.TestCase):
    def test_the_core_set(self):
        self.assertLessEqual(SKILLS, {p.name for p in (T / ".claude/skills").iterdir()})

    def test_name_matches_folder_and_description_fits(self):
        for p in (T / ".claude/skills").iterdir():
            self.assertIn("SKILL.md", {f.name for f in p.iterdir()}, p.name)
            fm = frontmatter(p / "SKILL.md")
            self.assertEqual(p.name, fm.get("name"), p.name)
            self.assertTrue(0 < len(fm.get("description", "")) <= 1024, f"{p.name}: {len(fm.get('description', ''))}")
            self.assertNotIn(": ", fm["description"], f"{p.name}: a colon and space breaks unquoted YAML")

    def test_slash_commands_in_the_docs_exist(self):
        have = {p.name for p in (T / ".claude/skills").iterdir()}
        for d in own_docs():
            for name in re.findall(r"`/([a-z][a-z-]+)(?=[ `])", d.read_text(encoding="utf-8")):
                self.assertIn(name, have, d.relative_to(T))


    def test_left_out_skills_are_absent(self):
        have = {p.name for p in (T / ".claude/skills").iterdir()}
        self.assertFalse(LEFT_OUT & have)
        self.assertFalse([n for n in have if n.endswith("brand-research")])

    def test_every_copied_skill_has_a_source_and_a_licence(self):
        rows = re.findall(r"^\| `([\w-]+)` \|(.*)\|$", (T / "os/vendored-skills.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(len(rows), len({n for n, _ in rows}))
        self.assertEqual({p.name for p in (T / ".claude/skills").iterdir()} - OWN, {n for n, _ in rows})
        for name, rest in rows:
            cells = [c.strip() for c in rest.split("|")]
            self.assertEqual(4, len([c for c in cells if c]), name)

    def test_skill_overrides_name_shipped_skills(self):
        have = {p.name for p in (T / ".claude/skills").iterdir()}
        over = json.loads((T / ".claude/settings.json").read_text(encoding="utf-8"))["skillOverrides"]
        self.assertLessEqual(set(over), have - SKILLS)
        self.assertLessEqual(set(over.values()), {"name-only", "user-invocable-only"})


class TestAgents(unittest.TestCase):
    def test_the_roster(self):
        self.assertEqual(AGENTS, {p.stem for p in (T / ".claude/agents").glob("*.md")})

    def test_frontmatter(self):
        for n in AGENTS:
            fm = frontmatter(T / f".claude/agents/{n}.md")
            self.assertEqual((n, "opus", "acceptEdits"), (fm["name"], fm["model"], fm["permissionMode"]))
            high = n in {"legal-specialist", "finance-specialist", "ir-specialist"}
            self.assertEqual("high" if high else "medium", fm["effort"], n)
            self.assertTrue(0 < len(fm["description"]) <= 1024, n)
            self.assertNotIn(": ", fm["description"], n)

    def test_the_13_sections_in_order(self):
        for n in AGENTS:
            text = re.sub(r"```.*?```", "", (T / f".claude/agents/{n}.md").read_text(encoding="utf-8"), flags=re.S)
            self.assertEqual([f"{i}. {s}" for i, s in enumerate(SECTIONS, 1)], re.findall(r"^## (.*)$", text, re.M), n)

    def test_each_brief_reads_existing_overviews(self):
        for n in AGENTS:
            named = re.findall(r"`(wiki/overviews/[\w-]+\.md)`", (T / f".claude/agents/{n}.md").read_text(encoding="utf-8"))
            self.assertTrue(named, n)
            for path in named:
                self.assertTrue((T / path).exists(), f"{n}: {path}")

    def test_legal_and_finance_ask_for_counsel_in_the_configured_jurisdiction(self):
        legal = (T / ".claude/agents/legal-specialist.md").read_text(encoding="utf-8")
        self.assertIn("counsel licensed in `jurisdiction`", legal)
        self.assertIn("counsel and an accountant", (T / ".claude/agents/finance-specialist.md").read_text(encoding="utf-8").lower())


class TestCommandsInTheDocs(unittest.TestCase):
    def test_every_script_exists(self):
        for d in docs():
            for name in re.findall(r"\.claude/state/scripts/(\w[\w.]*\.\w+)", d.read_text(encoding="utf-8")):
                self.assertTrue((SCRIPTS / name).exists(), f"{d.relative_to(T)}: {name}")

    def test_every_option_exists(self):
        """An option after a script's name must be in that script's own help text."""
        subs = {"tracker": r"create|get|list-due|list|find|update-status|set-due|link-doc|attach|cancel|view|confirm|pending|drop",
                "tasks": r"assign|check"}
        helps = {}
        for d in docs():
            text = d.read_text(encoding="utf-8").replace("\\\n", " ")
            for name, rest in re.findall(r"\b(\w+)\.py\"?((?: [^`|&;\n]*)?)", text):
                if not (SCRIPTS / f"{name}.py").exists():
                    continue
                sub = re.match(rf" ({subs[name]})\b", rest) if name in subs else None
                key = (name, sub.group(1) if sub else None)
                if key not in helps:
                    helps[key] = usage(*[k for k in key if k])
                    self.assertTrue(helps[key], key)
                for opt in re.findall(r"(?<=\s)--[a-z][a-z-]*", re.sub(r'"[^"]*"', "", rest)):
                    self.assertIn(opt, helps[key], f"{d.relative_to(T)}: {name}.py {rest.strip()}")


class TestScheduledTasks(unittest.TestCase):
    PAGES = {"hello", "nightly-goodbye", "weekly-os-health", "monthly-retro", "due-today", "os-sync", "dev-commit-digest"}

    def test_each_page_has_step_0_and_a_row(self):
        folder = T / "os/scheduled-tasks"
        self.assertEqual(self.PAGES | {"README"}, {p.stem for p in folder.glob("*.md")})
        index = (folder / "README.md").read_text(encoding="utf-8")
        for name in self.PAGES:
            text = (folder / f"{name}.md").read_text(encoding="utf-8")
            self.assertIn(f"# Scheduled task: {name}\n", text)
            self.assertRegex(text, r"## Step 0: Find (the|both) checkouts? or stop|## Step 0: Find the checkouts or stop")
            self.assertRegex(text, rf'reply only "{name}: attach the workspace repository')
            time = re.search(r"\*\*Default:\*\* .*?(\d\d:\d\d)", text).group(1)
            self.assertRegex(index, rf"\| \[{name}\]\({name}\.md\) \| [^|]*{time} \|")

    def test_only_the_nightly_close_may_merge(self):
        for name in self.PAGES - {"nightly-goodbye"}:
            self.assertNotIn("auto_merge", (T / f"os/scheduled-tasks/{name}.md").read_text(encoding="utf-8"), name)
        self.assertIn("goodbye.auto_merge", (T / "os/scheduled-tasks/nightly-goodbye.md").read_text(encoding="utf-8"))
        self.assertFalse(json.loads((T / ".claude/os.config.json").read_text(encoding="utf-8"))["goodbye"]["auto_merge"])

    def test_the_port_baseline_names_shipped_pages(self):
        state = json.loads((ROOT / ".port-state.json").read_text(encoding="utf-8"))
        self.assertEqual(self.PAGES - {"os-sync"}, set(state["triggers"]))
        for value in state["triggers"].values():
            self.assertRegex(value, r"^[0-9a-f]{64}$")
        self.assertRegex(state["last_port_sha"], r"^[0-9a-f]{40}$")

    def test_the_example_answers_in_the_scaffold_prompt_work(self):
        text = (ROOT / "SCAFFOLD.md").read_text(encoding="utf-8")
        example = re.search(r"```json\n(.*?)```", text, re.S).group(1)
        self.assertEqual("Acme Robotics PM", scaffold.build_config(json.loads(example))["company"]["persona"])


class TestSetupScript(unittest.TestCase):
    """The environment guide's snippet for sessions with two repositories."""
    def run_it(self, home, name):
        guide = (T / "os/environment-guide.md").read_text(encoding="utf-8")
        script = re.search(r"```bash\n(#!/bin/bash\n.*?)```", guide, re.S).group(1)
        self.assertIn("/home/*/", script)
        script = script.replace("/home/*/", f"{home}/*/").replace("<folder name of this repository>", name)
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=home)

    def test_it_installs_the_hooks_above_the_repositories(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            repo, target = home / "user/acme-os", home / "user/.claude/settings.json"
            (repo / ".claude").mkdir(parents=True)
            target.parent.mkdir()
            target.write_text('{"keep": 1}')
            settings = (T / ".claude/settings.json").read_text(encoding="utf-8")
            (repo / ".claude/settings.json").write_text(settings, encoding="utf-8")
            for _ in range(2):  # a second run changes nothing
                p = self.run_it(home, "acme-os")
                self.assertEqual((0, ""), (p.returncode, p.stderr))
                data = json.loads(target.read_text())
                self.assertEqual(1, data["keep"])
                self.assertNotIn("CLAUDE_PROJECT_DIR", json.dumps(data))
                self.assertEqual(set(json.loads(settings)["hooks"]), set(data["hooks"]))
            check = ("import sys, pathlib; sys.path.insert(0, sys.argv[1]); import health_check as h; "
                     "sys.exit(not h.start_dir_hooks(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])))")
            p = subprocess.run([sys.executable, "-B", "-c", check, str(SCRIPTS), str(repo.parent), str(repo)])
            self.assertEqual(0, p.returncode, "hooks-live does not accept the installed copy")

    def test_a_missing_repository_never_blocks_the_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.run_it(Path(tmp), "nothing-here")
            self.assertEqual(0, p.returncode)
            self.assertIn("not found", p.stdout)


class TestReferences(unittest.TestCase):
    def test_no_example_looks_like_a_temporary_task_id(self):
        """`tasks.py check --final` reads every file, so such an example would fail CI on main."""
        for d in docs():
            self.assertNotRegex(d.read_text(encoding="utf-8"), r"[A-Z]{2,8}-new-[a-z2-7]{6}(?![A-Za-z0-9])", d.name)

    def test_relative_links_resolve(self):
        for d in docs():
            body = re.sub(r"```.*?```|`[^`\n]*`", "", d.read_text(encoding="utf-8"), flags=re.S)
            for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", body):
                if "://" in link or re.search(r"[<>*{]|YYYY", link):
                    continue
                self.assertTrue((d.parent / link).exists(), f"{d.relative_to(T)}: {link}")

    def test_os_pages_exist(self):
        for d in docs():
            for ref in re.findall(r"`(os/[\w/.-]+\.md)`", d.read_text(encoding="utf-8")):
                self.assertTrue((T / ref).exists(), f"{d.relative_to(T)}: {ref}")

    def test_imports_and_output_style(self):
        claude = (T / "CLAUDE.md").read_text(encoding="utf-8").split("\n")
        self.assertLessEqual({"@AGENTS.md", "@COMPANY.md"}, set(claude))
        self.assertIn("\n@.claude/os.config.json\n", (T / "COMPANY.md").read_text(encoding="utf-8"))
        style = json.loads((T / ".claude/settings.json").read_text(encoding="utf-8"))["outputStyle"]
        self.assertIn(style, [frontmatter(p).get("name") for p in (T / ".claude/output-styles").glob("*.md")])

    def test_section_numbers_that_scripts_and_hooks_cite(self):
        for name, heads in {"wiki/AGENTS.md": ("## 4.", "## 5.", "## 7.", "## 9."),
                            "INSTRUCTIONS.md": ("## 10.1 ", "## 10.3 "),
                            "AGENTS.md": ("## Prose floor", "### Length budgets", "## Hard rules")}.items():
            text = "\n" + (T / name).read_text(encoding="utf-8")
            for h in heads:
                self.assertIn("\n" + h, text, name)


if __name__ == "__main__":
    unittest.main()
