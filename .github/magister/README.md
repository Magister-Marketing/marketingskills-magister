# Keeping this fork in sync

This repo is the Magister fork of [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills). It is the source of truth for the marketing skills Magister ships: upstream plus a Magister layer. magister-marketing pins it as the `magister-marketingskills` submodule, and `make skills-publish` there ships the pinned commit to every project machine.

```
coreyhaines31/marketingskills ──weekly sync PR──▶ marketingskills-magister ──make skills-pin + PR──▶ magister-marketing ──make skills-publish──▶ machines
            ▲                                                │
            └────────── "better in general" changes, as reviewed upstream PRs ──┘
```

## What flows where

| Change | Lives in | How it moves |
|---|---|---|
| Anything new upstream | upstream | Weekly sync PR here (`magister-upstream-sync.yml`) |
| Magister-only: `BRAND.md`, the `magister-library` instructions, `magister-*` tool routes and proxy endpoints, "no raw network" rewrites (`execution_unavailable`), short catalog descriptions | this fork | Stays here |
| Better for everyone: a sharper rule, less overlap between skills | this fork first, then upstream | A hand-written PR to upstream in upstream's voice, without the Magister specifics. Once it merges, the next sync replaces the fork's copy with upstream's wording |
| This fork's `main` moved | this fork | A pin-bump PR on magister-marketing, made there with `make skills-pin` (no Actions job can write magister-marketing) |
| Magister-only skills, such as `outbound-prospecting` and the `magister-*` integrations | magister-marketing `skills/` | Not part of this sync |

## Weekly sync (Mondays 16:00 UTC, or Actions → "Magister upstream sync" → Run workflow)

`upstream-sync.sh` merges upstream `main` into the branch `magister/upstream-sync` and opens one PR. It never pushes `main` itself, and it runs no code from upstream or from the sync branch.

- **Upstream's workflow files never come over.** Every sync keeps the fork's own `.github/workflows`, and the PR names the upstream workflow changes that were held back. A workflow on the sync branch runs as soon as the branch is pushed, so upstream's could act before anyone read them. Nothing is copied by hand: the fork simply keeps its own CI.
- **Conflicts the layer rule settles mechanically count as clean** (`resolve-conflicts.py`), and the PR lists them:
  - a skill's frontmatter where the only conflict is the fork's description against upstream's: the fork's description stays and upstream's version is taken (rule 1);
  - an upstream change to a file the fork removes on purpose, listed in `removed-upstream-files`: it stays removed.
- **Clean merge, scan passed, nothing under `.github` changed, no change to `.gitattributes` or agent instructions and settings (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `.claude/`, `.codex/` and the rest that `sync-gates.sh steering` lists, at any depth and in any letter case), no new line in `skills/` or `tools/` naming Magister or the upstream maintainer's own tools (`sync-gates.sh mentions`), nobody pushed to the PR:** the PR waits for the checks that run on it, then merges itself with a merge commit and comments with the next step. If a check fails, it goes back to draft with a comment, and the run fails so it shows in Actions.
- **Otherwise the PR waits for a person:** a draft when the network-surface scan (the `make skills-publish` gate) lists surfaces to Magisterify or could not run, when anything under `.github` changed (upstream's scripts and templates, or a push), when upstream changed `.gitattributes` or an agent-instruction file, or when upstream added a line naming Magister or a house tool (rule 3).
- **Upstream's `.gitattributes` never applies to the sync.** It merges and diffs with attributes read from the empty tree (`GIT_ATTR_SOURCE`, git 2.41 or newer), so a `merge=union` or `-diff` rule cannot merge a conflict silently or hide added lines from the Magister check.
- **Conflicts:** a draft PR whose head is upstream's tip plus the fork's workflows, listing the conflicting files and the commands to resolve them.
- **A sync PR a person pushed to** is built on, so their work is kept. If merging into it conflicts, the run leaves the branch alone and comments once with the commands. A branch with only the bot's commits is rebuilt from `main`. One with a person's commits and no open PR stops the run.
- Merging into the fork's `main` ships nothing. The pin-bump PR on magister-marketing is where the Magister layer is checked on a lane, and `make skills-publish` is what reaches machines.

### Resolving: the layer rule

Take upstream's content and keep the Magister layer.

1. Frontmatter: keep this fork's description and take upstream's `version`. The sync does this itself when it is a file's only conflict.
2. Where upstream adds `.agents/brand.md`, keep the fork's `BRAND.md` block.
3. Where upstream adds `curl`, `npx`, `fetch(`, `git clone` or a loopback call, keep or write the hosted form: a typed `magister-*` tool, or `execution_unavailable` with a user-side step. Where upstream names Magister as a tool to reach for (its maintainer's house tool), point the line at the native `magister-*` skill for the job: on Magister the agent is Magister. A file the fork drops for good goes in `removed-upstream-files`, and the sync keeps it removed.
4. Where the fork's text is just an older upstream copy (check with `git log`), take upstream's.
5. Keep the fork's `.github/workflows` (`git checkout origin/main -- .github/workflows` after removing upstream's), as the script does. A workflow the fork adds must not use `environment:` or `secrets.`, or ask for write `permissions:`: once it is on `main` it could name the `magister-sync` environment and read the token. `release.yml` and `sync-skills.yml` keep their `if: github.repository == 'coreyhaines31/marketingskills'` guard.
6. Check that every network surface is resolved. The script only reads the monorepo checkout:
   ```bash
   bash .github/magister/network-scan.sh <path to a magister-marketing checkout>
   ```
7. Run `./validate-skills.sh`, `node scripts/check-versions.mjs --base origin/main` and `bash tests/run-regression.sh`. A change to the sync itself also runs `python3 -m unittest discover -s .github/magister -p 'test_*.py'` (the "Magister sync tests" workflow).
8. Merge the PR with a merge commit, never a squash, so the next sync starts from this merge.

## Pin bump

After the fork's `main` moves (a sync merged itself, or a person merged a PR), bump the pin from magister-marketing, with its own code:

```bash
make skills-pin                      # fetches this fork, checks out its main tip, stages the gitlink
ALLOW_SUBMODULE=1 git commit -m "Bump marketing skills to <sha>"
```

Then the dev cycle there (`AGENTS.md`): a lane test of the changed skills, `make agent-network-inventory-check` and `make agent-skill-selection-check` (the catalog must stay `tier=full`), a PR with the evidence, the merge train, then `make skills-publish`. A removed or renamed skill needs gateway slug aliases and a `focus_skills` migration first.

Nothing in this repo opens that PR. A token that could open it from Actions could also push to magister-marketing's `main`, which every deploy reads; and a script from this public repo, run on a laptop signed in to magister-marketing, would be code from here running next to that login.

## One-time setup, in this order

Actions already runs on this fork (it checks every PR), so finish steps 1 to 4 before merging this automation. A workflow that names an environment that does not exist yet makes GitHub create it with no branch rule.

1. **Sync token.** Create a fine-grained token owned by Magister-Marketing with repository access to **`marketingskills-magister` only**, and **Contents**, **Pull requests** and **Workflows** set to read and write. Workflows is needed because the commits a sync pushes include upstream's workflow edits, even though the fork keeps its own files. A fine-grained token has one permission set for every repo it covers, so never add magister-marketing to this token.
2. **Scan token.** Create a second fine-grained token with access to **`magister-marketing` only** and **Contents: read**, nothing else. The sync uses it to read the network-surface scanner from the private monorepo.
3. **Environment.** Settings → Environments: create `magister-sync`, allow only `main` under deployment branches, and confirm nothing else is allowed. Add the tokens as the environment secrets `MAGISTER_SYNC_TOKEN` and `MAGISTER_SCAN_TOKEN`. Never add them as repository secrets: a workflow on a PR branch, including one a sync brings in, could read them.
4. **Actions and rules.**
   - Settings → Actions → General: Workflow permissions stay at **Read repository contents**, and "Allow GitHub Actions to create and approve pull requests" stays off (both already set). Check that no organization secret is shared with this repo. The fork's workflows run upstream's scripts (validators, tests) on the sync PR with this repo's `GITHUB_TOKEN`, so it must stay read-only.
   - Settings → Rules: the "Protect main" ruleset blocks deletion and force pushes. Add "Require a pull request before merging" (0 approvals). The environment rule is only as strong as who can push `main`.
5. **Merge** the first catch-up sync (which adds the guard on `release.yml` and `sync-skills.yml`, rule 5), then this automation. The first run is the next Monday at 16:00 UTC, or Actions → "Magister upstream sync" → Run workflow.
