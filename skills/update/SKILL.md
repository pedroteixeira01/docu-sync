---
name: update
description: Updates the documentation affected by the current code changes. Use when docu-sync warns of out-of-date docs or when asked to update docs.
---

# Update affected docs

Save tokens: the script has already found what is out of date. Do not explore the docs folder.

**Scope: only sync docs.** Edit only the docs the script lists, and only with the Edit tool (never rewrite files through shell or scripts). Never run formatters, linters, tests, installs or builds, never use git commands that write (add, commit, stash, checkout, reset), and never touch non-doc files. Allowed besides editing: the generator (step 2), read-only git, and the diagram syntax check (step 5). If a repo check (e.g. prettier) might now fail on a doc, say so in one line; do not run it. If you notice other stale docs the script did not list, mention them in one line; do not edit them.

1. Run `sh "${CLAUDE_PLUGIN_ROOT}/scripts/launch.sh" docs_stale.py`.
   - Empty output: answer "Docs up to date." and stop.
   - Only `UNMAPPED`: answer "Docs up to date." and mention the unmapped files in one line.
2. **RUN GENERATOR:** run the generator if the project makes clear which one it is (package.json script, Makefile, etc.); otherwise, warn. Never edit by hand.
3. **MANUAL REVIEW:** only pass the list on to the user. Never open these files, nor `.drawio` or images (png, svg, jpg).
4. If there is a `LIMIT:` line, list the docs and ask before continuing.
5. For each doc under **DOCS TO REVIEW**:
   - Read **only the relevant section**: Grep to find the heading, the anchor (`file.md#Section`) or the diagram node, then Read with offset/limit. Never read a whole doc if it is over ~150 lines.
   - See what changed with `git diff HEAD -- <files>`, **only for the code files linked to that doc** (the ones after `<-`). If it comes back empty (already committed on the branch), use `git diff main...HEAD -- <files>` (or the base branch).
   - Edit with Edit, in targeted spots. Never rewrite the file with Write or use shell redirection (`>`, `>>`).
   - `(append only)`: just add an entry at the end.
   - Text diagrams (`.mmd`, `.d2`): change only the affected nodes and edges, keeping style and order. If `mmdc` (Mermaid) or `d2 validate` are installed, validate the syntax; do not install anything.
6. For each doc under **REVIEW WITH CONFIRMATION** (business rules): show the proposed edit in a few lines (before → after) and only apply it after the user confirms. Never infer a business rule the code does not make explicit; when in doubt, ask.
7. Do not update a doc for a change that does not alter documented behavior (internal refactor, private rename, performance with no contract change). Say in one line that there is no impact and remind that Claude's commit needs `[skip-docs]`, since the doc stays listed.
8. Use the `doc-writer` subagent only if there are more than 3 docs to edit and the user has approved. Give it only paths, the section and a summarized diff, never whole files. Business rules always stay in the main conversation.
9. At the end: a short "doc → what changed" list. No long summary.
