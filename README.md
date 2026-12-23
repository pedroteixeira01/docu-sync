# docu-sync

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

Run equivalent tasks with and without the plugin and compare `/cost` at the end of each session. Tune `ignore`,
`mappings` and `maxDocsPerRun` based on false positives before publishing to the team.

## Development

```
python -m unittest discover -s tests -v
claude plugin validate .
```
