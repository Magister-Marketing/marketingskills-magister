#!/usr/bin/env bash
# The weekly sync's two "a person reads this first" checks, between two commits.
#
#   sync-gates.sh steering <base> <head>
#       Files that change how git or a coding agent treats this repo, at any
#       depth and in any letter case: .gitattributes, AGENTS.md (and
#       AGENTS.override.md, AGENT.md), CLAUDE.md, CLAUDE.local.md, GEMINI.md,
#       .cursorrules, .windsurfrules, .clinerules, .mcp.json, the .claude/,
#       .agents/, .cursor/, .gemini/, .codex/ and .vscode/ folders, a plugin's
#       hooks/hooks.json, and .gitmodules.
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
      ':(glob,icase)**/.vscode/**' ':(glob,icase)hooks/hooks.json' \
      ':(icase).gitmodules'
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
