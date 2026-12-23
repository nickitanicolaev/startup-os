"""The contract docs and skills: consistent with each other and with the scripts they call.

Run from the startup-os root: python3 -m unittest discover
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "template"
SCRIPTS = T / ".claude/state/scripts"
SKILLS = {"consumed", "goodbye", "grill-me", "handoff", "hello", "ingest", "kill", "lint", "orchestrate", "pm-gate",
          "query", "register", "supersede", "task", "validate"}
CONTRACT = ["AGENTS.md", "CLAUDE.md", "COMPANY.md", "INSTRUCTIONS.md", "HOW-TO-USE.md", "wiki/AGENTS.md", "wiki/CLAUDE.md"]
# Craft pages the docs already point to. They arrive in phase P3, which empties this set.
PENDING = {f"os/craft/{n}.md" for n in ("pm-craft", "founder-craft", "stage-gates", "prose-discipline")}


def docs():
    out = [T / n for n in CONTRACT]
    for folder in (".claude/skills", ".claude/rules", ".claude/output-styles", "os"):
        out += sorted((T / folder).rglob("*.md"))
    return out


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
            fm = frontmatter(p / "SKILL.md")
            self.assertEqual(p.name, fm.get("name"), p.name)
            self.assertTrue(0 < len(fm.get("description", "")) <= 1024, f"{p.name}: {len(fm.get('description', ''))}")
            self.assertNotIn(": ", fm["description"], f"{p.name}: a colon and space breaks unquoted YAML")

    def test_slash_commands_in_the_docs_exist(self):
        have = {p.name for p in (T / ".claude/skills").iterdir()}
        for d in docs():
            for name in re.findall(r"`/([a-z][a-z-]+)(?=[ `])", d.read_text(encoding="utf-8")):
                self.assertIn(name, have, d.relative_to(T))


class TestCommandsInTheDocs(unittest.TestCase):
    def test_every_script_exists(self):
        for d in docs():
            for name in re.findall(r"\.claude/state/scripts/(\w[\w.]*\.\w+)", d.read_text(encoding="utf-8")):
                self.assertTrue((SCRIPTS / name).exists(), f"{d.relative_to(T)}: {name}")

    def test_every_option_exists(self):
        """An option after a script's name must be in that script's own help text."""
        subs = {"tracker": r"create|get|list-due|list|find|update-status|set-due|link-doc|attach|cancel|view",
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

    def test_only_the_craft_pages_are_pending(self):
        for d in docs():
            for ref in re.findall(r"`(os/[\w/.-]+\.md)`", d.read_text(encoding="utf-8")):
                self.assertTrue((T / ref).exists() or ref in PENDING, f"{d.relative_to(T)}: {ref}")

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
