#!/usr/bin/env bash
# The weekly sync's two "a person reads this first" checks, between two commits.
#
#   sync-gates.sh steering <base> <head>
#       Files that change how git or a coding agent treats this repo, at any
#       depth and in any letter case: .gitattributes, AGENTS.md (and
#       AGENTS.override.md, AGENT.md), CLAUDE.md, CLAUDE.local.md, GEMINI.md,
#       .cursorrules, .windsurfrules, .clinerules, .mcp.json, the .claude/,
#       .agents/, .cursor/, .gemini/, .codex/, .vscode/, .windsurf/,
#       .clinerules/, .roo/ and hooks/ folders, .gitmodules, and a plugin
#       manifest (.claude-plugin/, .codex-plugin/) whose change is more than
#       its version and description lines, which upstream bumps every release.
#   sync-gates.sh mentions <base> <head>
#       Lines added in skills/ or tools/ that name Magister or speak for the
#       upstream maintainer's own tools (Truelist, "maintainer", "maintains
#       this", "Corey Haines", "house tool"), as <file>:<line>: <text>.
#
# Prints nothing when there is nothing to read. Attributes come from the empty
# tree, so an in-tree .gitattributes (-diff, a textconv driver) cannot hide
# added lines. Run from the repo root.
set -euo pipefail
export GIT_ATTR_SOURCE=4b825dc642cb6eb9a060e54bf8d69288fbee4904

case "${1:-}" in
  steering)
    git diff --name-only "$2" "$3" -- \
      ':(glob,icase)**/.gitattributes' ':(glob,icase)**/AGENTS.md' \
      ':(glob,icase)**/AGENTS.override.md' ':(glob,icase)**/AGENT.md' \
      ':(glob,icase)**/CLAUDE.md' ':(glob,icase)**/CLAUDE.local.md' \
      ':(glob,icase)**/GEMINI.md' ':(glob,icase)**/.cursorrules' \
      ':(glob,icase)**/.windsurfrules' ':(glob,icase)**/.clinerules' \
      ':(glob,icase)**/.mcp.json' ':(glob,icase)**/.claude/**' \
      ':(glob,icase)**/.agents/**' ':(glob,icase)**/.cursor/**' \
      ':(glob,icase)**/.gemini/**' ':(glob,icase)**/.codex/**' \
      ':(glob,icase)**/.vscode/**' ':(glob,icase)**/.windsurf/**' \
      ':(glob,icase)**/.clinerules/**' ':(glob,icase)**/.roo/**' \
      ':(glob,icase)**/hooks/**' ':(icase).gitmodules'
    # A plugin manifest declares hooks, MCP servers, commands and agents for
    # anyone who installs this repo as a plugin. Compare it as JSON with every
    # "version" and "description" key dropped (upstream bumps those each
    # release); any other change, a file that does not parse, or a non-JSON
    # file in those folders is listed.
    python3 -I - "$2" "$3" <<'PY'
import json
import os
import subprocess
import sys

LITERAL = {**os.environ, "GIT_LITERAL_PATHSPECS": "1"}

base, head = sys.argv[1:3]
names = subprocess.run(
    ["git", "-c", "core.quotePath=false", "diff", "--name-only", "-z", base, head, "--",
     ":(glob,icase)**/.claude-plugin/**", ":(glob,icase)**/.codex-plugin/**"],
    capture_output=True, check=True,
).stdout.split(b"\0")


def strip(value):
    # Only a plain string under "version" or "description" is dropped, so an
    # object or list hidden under those names is still compared.
    if isinstance(value, dict):
        return {
            k: strip(v) for k, v in value.items()
            if not (k in ("version", "description") and isinstance(v, str))
        }
    if isinstance(value, list):
        return [strip(v) for v in value]
    return value


def load(rev, path):
    listed = subprocess.run(["git", "ls-tree", "-z", rev, "--", path],
                            capture_output=True, check=True, env=LITERAL).stdout
    if not listed:
        return ("absent",)
    mode, kind, sha = listed.split(b"\t", 1)[0].decode().split()
    if kind != "blob" or mode not in ("100644", "100755"):
        return ("not a regular file", rev, mode)  # a symlink, gitlink or tree
    blob = subprocess.run(["git", "cat-file", "blob", sha], capture_output=True, check=True).stdout
    try:
        return strip(json.loads(blob))
    except ValueError:
        return ("unparsable", rev)


for raw in names:
    if not raw:
        continue
    path = raw.decode("utf-8", "surrogateescape")
    if not path.lower().endswith(".json") or load(base, path) != load(head, path):
        print(path)
PY
    ;;
  mentions)
    git diff --text --no-textconv --no-ext-diff --no-color -U0 "$2" "$3" -- skills tools | awk '
      # File headers come between "diff --git" and the first hunk; an added
      # line whose text starts with "++ " is content, not a header.
      /^diff --git / { header = 1; next }
      header && /^\+\+\+ / { file = substr($0, 7); next }   # "+++ b/<path>"
      /^@@/ { header = 0; split($3, a, ","); line = substr(a[1], 2); next }
      header { next }
      /^\+/ {
        l = tolower($0)
        if (l ~ /magister|truelist|maintainer|maintains this|corey haines|house tool/)
          print file ":" line ": " substr($0, 2, 160)
        line++
      }'
    ;;
  *)
    echo "usage: sync-gates.sh steering|mentions <base> <head>" >&2
    exit 2
    ;;
esac
