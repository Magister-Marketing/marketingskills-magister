"""Tests for resolve-conflicts.py: each case is a real git merge in a temp repo.

    python3 -m unittest discover -s .github/magister -p 'test_*.py'
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RESOLVER = Path(__file__).resolve().parent / "resolve-conflicts.py"
ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
}


def skill(name: str, description: str, version: str, body: str = "Body line.") -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\nmetadata:\n"
        f"  version: {version}\n---\n\n# {name}\n\n{body}\n"
    )


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git", *args], cwd=self.root, env=ENV, text=True,
            capture_output=True, check=check,
        )

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def merge_upstream(self, style: str = "diff3") -> int:
        return self.git(
            "-c", f"merge.conflictStyle={style}", "merge", "--no-edit", "up", check=False
        ).returncode

    def resolve(self, removed: list[str]) -> tuple[list[str], list[str], list[str]]:
        report = self.root.parent / "report"
        report.mkdir(exist_ok=True)
        listed = self.root.parent / "removed"
        listed.write_text("# fork removes\n" + "".join(f"{p}\n" for p in removed), encoding="utf-8")
        subprocess.run(
            [sys.executable, "-I", str(RESOLVER), str(listed), str(report)],
            cwd=self.root, env=ENV, check=True, capture_output=True, text=True,
        )
        unmerged = self.git("diff", "--name-only", "--diff-filter=U").stdout.split()
        kept_desc = (report / "kept-descriptions.txt").read_text().split()
        kept_removed = (report / "kept-removed.txt").read_text().split()
        return unmerged, kept_desc, kept_removed


class ResolveConflictsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.fresh_repo()

    def fresh_repo(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Repo(Path(tmp.name) / "repo")

    def three_way(self, base: dict[str, str | None], ours: dict[str, str | None],
                  theirs: dict[str, str | None]) -> None:
        r = self.repo
        for path, text in base.items():
            if text is not None:
                r.write(path, text)
        r.commit("base")
        r.git("switch", "-q", "-c", "up")
        for path, text in theirs.items():
            if text is None:
                r.git("rm", "-q", path)
            else:
                r.write(path, text)
        r.commit("upstream")
        r.git("switch", "-q", "main")
        for path, text in ours.items():
            if text is None:
                r.git("rm", "-q", path)
            else:
                r.write(path, text)
        r.commit("fork")

    def test_keeps_our_description_and_takes_upstream_version(self) -> None:
        p = "skills/a/SKILL.md"
        self.three_way({p: skill("a", '"base"', "1.0.0")},
                       {p: skill("a", '"ours"', "1.0.0")},
                       {p: skill("a", '"upstream, longer"', "1.1.0")})
        self.assertEqual(self.repo.merge_upstream(), 1)
        unmerged, kept, _ = self.repo.resolve([])
        self.assertEqual((unmerged, kept), ([], ["a"]))
        self.assertEqual((self.repo.root / p).read_text(), skill("a", '"ours"', "1.1.0"))

    def test_leaves_a_file_with_a_body_conflict(self) -> None:
        p = "skills/b/SKILL.md"
        self.three_way({p: skill("b", '"base"', "1.0.0")},
                       {p: skill("b", '"ours"', "1.0.0", "Fork body.")},
                       {p: skill("b", '"upstream"', "1.1.0", "Upstream body.")})
        self.repo.merge_upstream()
        before = (self.repo.root / p).read_text()
        unmerged, kept, _ = self.repo.resolve([])
        self.assertEqual((unmerged, kept), ([p], []))
        self.assertEqual((self.repo.root / p).read_text(), before)

    def test_refuses_an_upstream_description_continued_on_the_next_line(self) -> None:
        p = "skills/c/SKILL.md"
        for continuation in ('"upstream line one\n  continued."', "upstream plain\n  https://example.com/x"):
            with self.subTest(continuation=continuation):
                self.fresh_repo()
                self.three_way({p: skill("c", '"base"', "1.0.0")},
                               {p: skill("c", '"ours"', "1.0.0")},
                               {p: skill("c", continuation, "1.1.0")})
                self.repo.merge_upstream()
                unmerged, kept, _ = self.repo.resolve([])
                self.assertEqual((unmerged, kept), ([p], []))

    def test_refuses_conflicts_without_a_base_section(self) -> None:
        p = "skills/d/SKILL.md"
        self.three_way({p: skill("d", '"base"', "1.0.0")},
                       {p: skill("d", '"ours"', "1.0.0")},
                       {p: skill("d", '"upstream"', "1.1.0")})
        self.repo.merge_upstream(style="merge")
        unmerged, kept, _ = self.repo.resolve([])
        self.assertEqual((unmerged, kept), ([p], []))

    def test_refuses_when_the_fork_changed_more_than_the_description(self) -> None:
        p = "skills/e/SKILL.md"
        base = "---\nname: e\ndescription: \"base\"\nmetadata:\n  version: 1.0.0\n---\n"
        ours = "---\nname: e\ndescription: \"ours\"\nlicense: x\nmetadata:\n  version: 1.0.0\n---\n"
        theirs = "---\nname: e\ndescription: \"upstream\"\nlicense: y\nmetadata:\n  version: 1.0.0\n---\n"
        self.three_way({p: base}, {p: ours}, {p: theirs})
        self.repo.merge_upstream()
        unmerged, kept, _ = self.repo.resolve([])
        self.assertEqual((unmerged, kept), ([p], []))

    def test_keeps_a_listed_file_removed_and_leaves_an_unlisted_one(self) -> None:
        listed, unlisted = "tools/listed.md", "tools/unlisted.md"
        self.three_way({listed: "a\n", unlisted: "a\n"},
                       {listed: None, unlisted: None},
                       {listed: "b\n", unlisted: "b\n"})
        self.repo.merge_upstream()
        unmerged, _, kept_removed = self.repo.resolve([listed])
        self.assertEqual((unmerged, kept_removed), ([unlisted], [listed]))
        self.assertFalse((self.repo.root / listed).exists())

    def test_leaves_a_listed_path_that_is_only_added_upstream(self) -> None:
        # Stage 3 alone ("added by them"), as a rename/rename conflict leaves it.
        r, path = self.repo, "tools/listed.md"
        r.write("other.md", "x\n")
        r.commit("base")
        blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=r.root, env=ENV,
                              input="upstream\n", text=True, capture_output=True,
                              check=True).stdout.strip()
        subprocess.run(["git", "update-index", "--index-info"], cwd=r.root, env=ENV, check=True,
                       input=f"100644 {blob} 3\t{path}\n", text=True)
        unmerged, _, kept_removed = r.resolve([path])
        self.assertEqual((unmerged, kept_removed), ([path], []))


if __name__ == "__main__":
    unittest.main()
