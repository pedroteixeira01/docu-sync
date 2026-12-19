"""Installs/removes the git hook without overwriting what the team already uses."""
import os
import shutil

from . import git

MARK = "# docu-sync:managed"
ORIG = "pre-commit.docu-sync-orig"
SNIP = 'g="$(git rev-parse --git-path docu-sync)"; if [ -f "$g/run.sh" ]; then sh "$g/run.sh"; fi'

HOOK = """#!/bin/sh
%s
d="$(dirname "$0")"
if [ -x "$d/%s" ]; then "$d/%s" "$@" || exit $?; fi
g="$(git rev-parse --git-path docu-sync)"
if [ -f "$g/run.sh" ]; then sh "$g/run.sh"; fi
""" % (MARK, ORIG, ORIG)

# Tries python3, python and py -3 (Git for Windows runs hooks in bash).
RUN = """#!/bin/sh
d="$(cd "$(dirname "$0")" && pwd)"
for py in python3 python "py -3"; do
  if $py -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec $py "$d/git_pre_commit.py" "$@"
  fi
done
echo "docu-sync: Python 3.9+ not found; hook skipped." >&2
"""

SNIPPETS = {
    "husky": "Add to the end of .husky/pre-commit:\n  " + SNIP,
    "lefthook": "Add to lefthook.yml:\n  pre-commit:\n    commands:\n      docu-sync:\n        run: " + SNIP,
    "pre-commit": (
        "Add to .pre-commit-config.yaml:\n  - repo: local\n    hooks:\n      - id: docu-sync\n"
        "        name: docu-sync\n        language: system\n        pass_filenames: false\n"
        "        always_run: true\n        entry: sh -c '" + SNIP + "'"),
    "other": "Your core.hooksPath is already in use. Add to your pre-commit hook:\n  " + SNIP,
}


def _detect(root):
    def has(*names):
        return any(os.path.exists(os.path.join(root, n)) for n in names)
    hp = git.run(root, "config", "--get", "core.hooksPath")[1].strip()
    if has(".husky") or "husky" in hp:
        return "husky"
    if has("lefthook.yml", "lefthook.yaml", ".lefthook.yml", ".lefthook.yaml", "lefthook.json",
           ".lefthook.json", "lefthook.toml", ".lefthook.toml"):
        return "lefthook"
    if has(".pre-commit-config.yaml"):
        return "pre-commit"
    return "other" if hp else None


def _gitpath(root, name):
    return os.path.join(root, git.run(root, "rev-parse", "--git-path", name)[1].strip())


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.chmod(path, 0o755)


def _copy_scripts(root):
    src = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dst = _gitpath(root, "docu-sync")
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    shutil.copytree(os.path.join(src, "docs_sync"), os.path.join(dst, "docs_sync"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(src, "git_pre_commit.py"), dst)
    _write(os.path.join(dst, "run.sh"), RUN)
    return dst


def install(root):
    dst = _copy_scripts(root)
    print("Scripts copied to " + dst + " (run --install-git-hook again after updating the plugin).")
    tool = _detect(root)
    if tool:
        print("Git hook NOT installed (detected: %s). %s" % (tool, SNIPPETS[tool]))
        return 0
    hook = os.path.join(_gitpath(root, "hooks"), "pre-commit")
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    if os.path.exists(hook):
        with open(hook, encoding="utf-8", errors="replace") as f:
            ours = MARK in f.read()
        if not ours:  # chain: the existing hook runs first
            os.replace(hook, os.path.join(os.path.dirname(hook), ORIG))
            print("Existing pre-commit hook preserved and chained (%s)." % ORIG)
    _write(hook, HOOK)
    print("Git hook installed at " + hook)
    return 0


def uninstall(root):
    hook = os.path.join(_gitpath(root, "hooks"), "pre-commit")
    if os.path.exists(hook):
        with open(hook, encoding="utf-8", errors="replace") as f:
            ours = MARK in f.read()
        if ours:
            orig = os.path.join(os.path.dirname(hook), ORIG)
            os.remove(hook)
            if os.path.exists(orig):
                os.replace(orig, hook)
        else:
            print("Existing pre-commit is not from docu-sync; kept. Remove the snippet by hand.")
    shutil.rmtree(_gitpath(root, "docu-sync"), ignore_errors=True)
    print("docu-sync removed from git.")
    return 0
