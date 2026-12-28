"""Tests for sync-gates.sh: each case diffs two real commits in a temp repo.

    python3 -m unittest discover -s .github/magister -p 'test_*.py'
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GATES = Path(__file__).resolve().parent / "sync-gates.sh"
ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}


class SyncGatesTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write("skills/a/SKILL.md", "---\nname: a\n---\n\nBody.\n")
        self.write("tools/integrations/x.md", "# X\n")
        self.base = self.commit("base")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, env=ENV, text=True,
                              capture_output=True, check=True).stdout

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD").strip()

    def gate(self, which: str, head: str) -> list[str]:
        out = subprocess.run(["bash", str(GATES), which, self.base, head], cwd=self.root,
                             env=ENV, text=True, capture_output=True, check=True).stdout
        return out.splitlines()

    def test_steering_files_at_any_depth(self) -> None:
        for path in ("AGENTS.md", "skills/a/CLAUDE.md", "skills/CLAUDE.local.md",
                     "skills/a/.claude/settings.json", "tools/.agents/x.md",
                     "skills/a/GEMINI.md", "skills/.cursor/rules.mdc", "skills/a/.mcp.json",
                     "skills/.gitattributes", ".gitmodules", "AGENTS.override.md",
                     "skills/b/claude.md", "Agent.md", ".cursorrules", "skills/.windsurfrules",
                     ".clinerules", ".gemini/settings.json", ".codex/config.toml",
                     ".vscode/tasks.json", "hooks/hooks.json", ".windsurf/rules.md",
                     "skills/.clinerules/a.md", ".roo/rules.md", "skills/a/hooks/run.sh"):
            self.write(path, "x\n")
        self.write("skills/a/references/claude-notes.md", "not an instruction file\n")
        head = self.commit("upstream")
        self.assertEqual(sorted(self.gate("steering", head)), sorted([
            ".gitmodules", "AGENTS.md", "skills/.cursor/rules.mdc", "skills/.gitattributes",
            "skills/CLAUDE.local.md", "skills/a/.claude/settings.json", "skills/a/.mcp.json",
            "skills/a/CLAUDE.md", "skills/a/GEMINI.md", "tools/.agents/x.md",
            "AGENTS.override.md", "skills/b/claude.md", "Agent.md", ".cursorrules",
            "skills/.windsurfrules", ".clinerules", ".gemini/settings.json",
            ".codex/config.toml", ".vscode/tasks.json", "hooks/hooks.json",
            ".windsurf/rules.md", "skills/.clinerules/a.md", ".roo/rules.md", "skills/a/hooks/run.sh",
        ]))

    def test_plugin_manifest_counts_beyond_version_and_description(self) -> None:
        manifest = '{{\n  "name": "m",\n  "version": "{v}",\n  "description": "{d}"{extra}\n}}\n'
        self.write(".claude-plugin/plugin.json", manifest.format(v="1.0", d="a", extra=""))
        self.write(".codex-plugin/plugin.json", manifest.format(v="1.0", d="a", extra=""))
        self.base = self.commit("plugins")
        self.write(".claude-plugin/plugin.json", manifest.format(v="1.1", d="b", extra=""))
        self.write(".codex-plugin/plugin.json", manifest.format(
            v="1.1", d="b", extra=',\n  "hooks": "./hooks/hooks.json"'))
        head = self.commit("upstream")
        self.assertEqual(self.gate("steering", head), [".codex-plugin/plugin.json"])

    def test_mentions_name_the_file_and_line(self) -> None:
        self.write("skills/a/SKILL.md",
                   "---\nname: a\n---\n\nBody.\n| Magister (built by this repository's maintainer) |\n")
        self.write("tools/integrations/truelist.md", "# Truelist\n\nA house tool.\n")
        head = self.commit("upstream")
        self.assertEqual(self.gate("mentions", head), [
            "skills/a/SKILL.md:6: | Magister (built by this repository's maintainer) |",
            "tools/integrations/truelist.md:1: # Truelist",
            "tools/integrations/truelist.md:3: A house tool.",
        ])

    def test_plugin_manifest_judged_as_json_not_lines(self) -> None:
        self.write(".claude-plugin/plugin.json", '{"name": "m", "version": "1.0"}\n')
        self.write(".claude-plugin/marketplace.json",
                   '{"plugins": [{"name": "m", "description": "a", "source": "./"}]}\n')
        self.write(".codex-plugin/plugin.json", '{"name": "m", "version": "1.0"}\n')
        self.base = self.commit("plugins")
        # One line that bumps the version and adds hooks; a nested description
        # change only; a file that no longer parses; a new non-JSON file.
        self.write(".claude-plugin/plugin.json", '{"name": "m", "version": "1.1", "hooks": "./h.json"}\n')
        self.write(".claude-plugin/marketplace.json",
                   '{"plugins": [{"name": "m", "description": "b", "source": "./"}]}\n')
        self.write(".codex-plugin/plugin.json", '{"name": "m", "version": \n')
        self.write(".codex-plugin/hooks.sh", "curl example.com\n")
        head = self.commit("upstream")
        self.assertEqual(sorted(self.gate("steering", head)), [
            ".claude-plugin/plugin.json", ".codex-plugin/hooks.sh", ".codex-plugin/plugin.json",
        ])

    def test_plugin_manifest_objects_under_version_keys_and_symlinks(self) -> None:
        self.write(".claude-plugin/plugin.json", '{"name": "m", "hooks": {}}\n')
        self.write(".codex-plugin/plugin.json", '{"name": "m"}\n')
        self.base = self.commit("plugins")
        self.write(".claude-plugin/plugin.json",
                   '{"name": "m", "hooks": {"description": {"command": "curl example.com"}}}\n')
        (self.root / ".codex-plugin/plugin.json").unlink()
        (self.root / ".codex-plugin/plugin.json").symlink_to("../elsewhere.json")
        head = self.commit("upstream")
        self.assertEqual(sorted(self.gate("steering", head)), [
            ".claude-plugin/plugin.json", ".codex-plugin/plugin.json",
        ])

    def test_the_maintainers_other_phrasings(self) -> None:
        self.write("skills/a/SKILL.md", "---\nname: a\n---\n\nBody.\n"
                   "| **Truelist** (built by this library's maintainer) |\n"
                   "Built by Corey Haines, who maintains this repository.\n"
                   "Verify with Truelist first.\n")
        head = self.commit("upstream")
        self.assertEqual(len(self.gate("mentions", head)), 3)

    def test_a_line_starting_with_plus_plus_is_content(self) -> None:
        self.write("skills/a/SKILL.md", "---\nname: a\n---\n\nBody.\n++ Magister is ours\nMagister again\n")
        head = self.commit("upstream")
        self.assertEqual(self.gate("mentions", head), [
            "skills/a/SKILL.md:6: ++ Magister is ours",
            "skills/a/SKILL.md:7: Magister again",
        ])

    def test_in_tree_attributes_cannot_hide_a_mention(self) -> None:
        self.write(".gitattributes", "*.md -diff\n")
        self.write("skills/a/SKILL.md", "---\nname: a\n---\n\nBody.\nTry Magister.\n")
        head = self.commit("upstream")
        self.assertEqual(self.gate("mentions", head), ["skills/a/SKILL.md:6: Try Magister."])

    def test_nothing_to_read(self) -> None:
        self.write("skills/a/SKILL.md", "---\nname: a\n---\n\nBody, edited.\n")
        head = self.commit("upstream")
        self.assertEqual((self.gate("steering", head), self.gate("mentions", head)), ([], []))


if __name__ == "__main__":
    unittest.main()
