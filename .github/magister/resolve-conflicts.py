#!/usr/bin/env python3
"""Settle the upstream-sync conflicts the layer rule decides mechanically.

Run from the repo root inside a merge of upstream that stopped on conflicts,
made with merge.conflictStyle=diff3:

    resolve-conflicts.py <removed-upstream-files> <report-dir>

It resolves and stages two kinds of conflict, and leaves every other one
unmerged for a person:

- A file this fork removes on purpose (listed in removed-upstream-files) that
  upstream changed: it stays removed.
- A skills/<name>/SKILL.md whose every conflict sits in the frontmatter and
  comes only from the fork's own description (layer rule 1): the fork's
  description line stays and the rest of upstream's side (its version) is
  taken.

It writes kept-removed.txt and kept-descriptions.txt to <report-dir>, one
path or skill per line. It runs no code from the merge: it reads the index
and the conflicted files. Exit 0 unless it could not run (exit 2).
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SKILL_MD = re.compile(r"^skills/[^/]+/SKILL\.md$")
BLOCK_SCALAR = {">", "|", ">-", "|-", ">+", "|+"}
# The next frontmatter key: at column 0, and a colon followed by a space or
# the end of the line (so neither an indented continuation nor "https://...").
KEY_LINE = re.compile(r"^[A-Za-z_][\w-]*:(\s|$)")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def unmerged() -> dict[str, set[int]]:
    stages: dict[str, set[int]] = {}
    for entry in git("ls-files", "-u", "-z").split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        stages.setdefault(path, set()).add(int(meta.split()[2]))
    return stages


def description_index(lines: list[str]) -> int | None:
    """The one single-line `description:` in a side, or None."""
    found = [i for i, line in enumerate(lines) if line.startswith("description:")]
    if len(found) != 1:
        return None
    i = found[0]
    value = lines[i].split(":", 1)[1].strip()
    if value in BLOCK_SCALAR:
        return None
    # A quoted value must close on its own line.
    for quote in ('"', "'"):
        if value.startswith(quote) and (
            len(value) < 2 or not value.endswith(quote) or value.endswith("\\" + quote)
        ):
            return None
    # Anything but the next key after it inside the hunk is a continuation.
    if i + 1 < len(lines) and not KEY_LINE.match(lines[i + 1]):
        return None
    return i


def resolve_descriptions(text: str) -> str | None:
    """The file with the fork's descriptions kept, or None if any conflict is
    anything other than the fork's own description edit."""
    lines = text.split("\n")
    out: list[str] = []
    fences = 0  # `---` lines seen outside conflicts
    i = 0
    hunks = 0
    while i < len(lines):
        line = lines[i]
        if not line.startswith("<<<<<<< "):
            if line.startswith(("||||||| ", ">>>>>>> ")) or line == "|||||||":
                return None  # a marker outside a hunk: not git's output
            if line == "---":
                fences += 1
            out.append(line)
            i += 1
            continue
        sides: list[list[str]] = [[], [], []]  # ours, base, theirs
        part = 0
        i += 1
        while i < len(lines) and not lines[i].startswith(">>>>>>> "):
            if lines[i].startswith("||||||| ") or lines[i] == "|||||||":
                part = 1
            elif lines[i] == "=======":
                part = 2
            else:
                sides[part].append(lines[i])
            i += 1
        if i == len(lines) or part != 2:
            return None  # no base section (not diff3) or an unclosed hunk
        i += 1
        ours, base, theirs = sides
        if fences != 1 or any("---" in side for side in sides):
            return None  # outside the frontmatter
        di = [description_index(side) for side in sides]
        if None in di:
            return None
        oi, bi, ti = di
        # Ours changed nothing but the description...
        if ours[:oi] + [base[bi]] + ours[oi + 1 :] != base:
            return None
        # ...so take upstream's side with the fork's description line.
        out.extend(theirs[:ti] + [ours[oi]] + theirs[ti + 1 :])
        hunks += 1
    return "\n".join(out) if hunks else None


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    removed = {
        line.strip()
        for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    report = Path(sys.argv[2])
    kept_removed: list[str] = []
    kept_descriptions: list[str] = []
    for path, stages in sorted(unmerged().items()):
        if path in removed and stages == {1, 3}:  # deleted here, modified upstream
            git("rm", "-q", "-f", "--", path)
            kept_removed.append(path)
        elif SKILL_MD.match(path) and stages == {1, 2, 3}:
            file = Path(path)
            resolved = resolve_descriptions(file.read_text(encoding="utf-8"))
            if resolved is not None:
                file.write_text(resolved, encoding="utf-8")
                git("add", "--", path)
                kept_descriptions.append(path.split("/")[1])
    (report / "kept-removed.txt").write_text(
        "".join(f"{p}\n" for p in kept_removed), encoding="utf-8"
    )
    (report / "kept-descriptions.txt").write_text(
        "".join(f"{s}\n" for s in kept_descriptions), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"resolve-conflicts.py: {error}", file=sys.stderr)
        sys.exit(2)
