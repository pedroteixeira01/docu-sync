# docu-sync

**English** | [Português (Brasil)](README.pt_BR.md)

Claude Code plugin that keeps documentation in sync with code **while spending as few tokens as possible**.
Scripts (zero cost) find which docs are out of date; the model only steps in to edit targeted snippets.
Supported diagrams: **Mermaid** (`.mmd`, `.mermaid`) and **D2** (`.d2`).

In a repository without `.claude/docs-map.json` the plugin is inert: no output, no tokens.

## Requirements

Python 3.9+ on the PATH (standard library only), git and `sh` (on Windows, the Git Bash that Claude Code already uses).

## Installation (from GitHub)

This repository is its own marketplace (`.claude-plugin/marketplace.json`). Each dev runs:

```
claude plugin marketplace add pedroteixeira01/docu-sync
claude plugin install docu-sync@docu-sync
```

For a private fork, use the git URL instead (`git@github.com:<org>/docu-sync.git`); Claude Code uses the dev's
existing git credentials. Update later with `claude plugin marketplace update docu-sync`.

### Windows and `python_command`

Hooks and the skill go through `scripts/launch.sh`, which tries, in this order: the configured `python_command`
(`/plugin` → docu-sync), `python3`, `python` and `py -3`, and uses the first one that is Python 3.9+. You usually
do not need to configure anything. Set `python_command` only if the dev's Python has another name (give only the
executable). `${user_config.python_command}` is **not** used directly in the hook `command`: without prior
configuration Claude Code fails with "option isn't set" and the hook stops protecting. Windows needs Git Bash (`sh`).

## Per-repository configuration

Copy `templates/docs-map.example.json` to `.claude/docs-map.json` at the root and adjust it.

- `mappings[].docs` accepts an anchor: `file.md#Section title`.
- Monorepo: each package can have its own `.claude/docs-map.json`, with paths **relative to the package**
  (`mappings`, `ignore`, `appendOnly`, `reviewRequired`, `generated`, `diagrams`). The root lists where to look in
  `packageConfigs`; only packages with files in the diff are read. Package rules add to the root ones.
- A doc that also changed in the same diff is considered up to date.
- `UNMAPPED` skips files that rarely need docs (dotfiles, lockfiles, `package.json`, `pyproject.toml`,
  configs, `Dockerfile`, markdown, tests). An explicit mapping still triggers for them.
- **Commit the config.** If your `.gitignore` has `.claude/`, the config cannot be committed and package configs
  are not discovered. Replace it with `.claude/*` plus `!.claude/docs-map.json` (the negation does not work with
  `.claude/`, because git skips the whole directory).
- The skill only syncs docs: it never runs formatters, linters, tests or installs, and edits only the docs the
  script lists. If your repo checks doc formatting (e.g. prettier), run it yourself afterwards.

| Field | Effect |
|---|---|
| `baseBranch` | Branch to diff against. Default: the remote's default branch (`origin/HEAD`), then `main`/`master`. Set it if your team works on `dev`/`develop` and that is not the remote default. |
| `claudeCommitMode` | `block` (default), `warn` or `off`: commits made by Claude. |
| `stopHook` | Warning at the end of each response (default `false`). |
| `gitHook` | `{enabled, block}`: manual commits. `block: false` only warns. |
| `appendOnly` | Only append at the end (changelog, ADR). |
| `reviewRequired` | The model proposes and asks for confirmation (business rules). |
| `generated` | Only warns "run the generator". |
| `diagrams.text` | Mermaid/D2: the model edits in targeted spots. |
| `diagrams.manualOnly` | Only listed for human review; the model never opens them. |

## Usage

- `/docu-sync:update` updates the docs that were flagged.
- `python3 scripts/docs_stale.py [--staged] [--json] [--hash]` shows what is out of date.
- Commit made by Claude: blocked with a short message if anything is pending (docs to edit, confirm or
  generate; a manual diagram only informs). To let it through, include `[skip-docs]` in the message. The same
  pending state gets the full warning only once; after that, one line.
  With `git add … && git commit …` or `commit -a`, the hook looks at all changes, not only what is already staged.

## Git hook (manual commits)

```
python3 <plugin>/scripts/docs_stale.py --install-git-hook      # remove: --uninstall-git-hook
```

- Copies `scripts/` to `.git/docu-sync/`; the hook does not depend on the plugin path. **Run the installer again
  after updating the plugin** to refresh the copy.
- It overwrites nothing: an existing `pre-commit` is preserved and chained; with husky, lefthook, `pre-commit`
  (the framework) or your own `core.hooksPath`, nothing is installed and the config snippet is printed.
- It only prints the list in the terminal; it never calls a model. With `gitHook.block: true`, it exits 1 if
  anything is pending.
- Escape: `DOCS_SYNC_SKIP=1 git commit …` (or `--no-verify`). `[skip-docs]` does not apply here, because the
  message does not exist yet in `pre-commit`.

## Measuring cost

Measured on 2026-12-23 with Claude Sonnet, in `claude -p`, comparing `/docu-sync:update` against a plain prompt
("update the docs for my uncommitted changes, minimal edits, no formatters"). Each task is a real commit from three
private projects (3 to 15 changed code files, 17 to 149 doc files): the repo is reset to the parent commit, the code
changes are applied uncommitted and the docs stay stale. Cost is USD per task, mean of 3 runs.

| Task (real commit) | With plugin | Without | Delta |
|---|---|---|---|
| Terraform change, 2 docs to update | 0.198 | 0.248 | -20% |
| SSO flow change, 3 docs to update | 0.167 | 0.186 | -10% |
| SAP integration + env var, 3 docs | 0.114 | 0.128 | -11% |
| Permission rules, 1 doc | 0.100 | 0.095 | +5% |
| Web profile screen, 1 doc | 0.147 | 0.130 | +13% |
| **Mean, docs stale** | **0.145** | **0.157** | **-8%** |
| **Mean, docs already up to date** (2 tasks, 2 runs each) | **0.071** | **0.116** | **-39%** |

What the data says:

- **When docs are stale the saving is small (about 8%) and within noise.** Both approaches read the same diff and edit
  the same docs. Do not expect the plugin to make a real doc update much cheaper.
- **When nothing needs updating it is clearly cheaper, and safer.** Without the plugin the model edited docs that were
  already correct in 4 of 4 runs; with it, 0 of 4. The commit hook itself costs no tokens in that case.
- **Same coverage.** Both arms edited the docs the human edited in the real commit, with equivalent content, except
  that 1 of 3 plugin runs on the permissions task proposed the business-rule edit and waited for confirmation
  (by design) instead of applying it. Without the plugin the model also edited docs outside the human's set
  (e.g. an unrelated spec in 3 of 3 Terraform runs). The script lists some docs a human did not touch, which the
  model then correctly leaves alone.
- **Scope.** In 14 of 19 baseline runs the model tried to rewrite docs through `python3` heredocs (blocked by
  permissions, costing extra turns); the plugin never did. Neither arm ran a formatter or tests.
- **Overhead of installing it:** about 120 cached tokens per session (the skill listing); a measured cost difference of
  less than US$0.001 on an idle prompt. The script itself runs in milliseconds (83 ms on a 2,500-file repo).

The scripts and the published run data are in [`bench/`](bench/) so you can repeat this on your own repos.

Caveats: one model, small n (15 stale runs per arm), small diffs, and the mappings were written by us after seeing
the commit. Real savings depend on `ignore`, `mappings` and `maxDocsPerRun`; tune them on false positives before
publishing to the team. When reproducing with `claude -p`, do not put `Read`, `Grep` or `Glob` in `--allowedTools`:
it makes shell `grep` with `\|` silently return nothing, which looks like "no impact" and skews both arms.

## Development

```
python -m unittest discover -s tests -v
claude plugin validate .
```
