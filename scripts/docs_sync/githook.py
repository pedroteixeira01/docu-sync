"""Instala/remove o hook de git sem sobrescrever o que o time ja usa."""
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

# Tenta python3, python e py -3 (Git for Windows roda hooks em bash).
RUN = """#!/bin/sh
d="$(cd "$(dirname "$0")" && pwd)"
for py in python3 python "py -3"; do
  if $py -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec $py "$d/git_pre_commit.py" "$@"
  fi
done
echo "docu-sync: Python 3.9+ nao encontrado; hook ignorado." >&2
"""

SNIPPETS = {
    "husky": "Acrescente ao final de .husky/pre-commit:\n  " + SNIP,
    "lefthook": "Acrescente ao lefthook.yml:\n  pre-commit:\n    commands:\n      docu-sync:\n        run: " + SNIP,
    "pre-commit": (
        "Acrescente ao .pre-commit-config.yaml:\n  - repo: local\n    hooks:\n      - id: docu-sync\n"
        "        name: docu-sync\n        language: system\n        pass_filenames: false\n"
        "        always_run: true\n        entry: sh -c '" + SNIP + "'"),
    "outro": "Seu core.hooksPath ja esta em uso. Acrescente ao seu hook pre-commit:\n  " + SNIP,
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
    return "outro" if hp else None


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
    print("Scripts copiados para " + dst + " (rode --install-git-hook de novo apos atualizar o plugin).")
    tool = _detect(root)
    if tool:
        print("Hook de git NAO instalado (detectado: %s). %s" % (tool, SNIPPETS[tool]))
        return 0
    hook = os.path.join(_gitpath(root, "hooks"), "pre-commit")
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    if os.path.exists(hook):
        with open(hook, encoding="utf-8", errors="replace") as f:
            ours = MARK in f.read()
        if not ours:  # encadeia: o hook existente roda primeiro
            os.replace(hook, os.path.join(os.path.dirname(hook), ORIG))
            print("Hook pre-commit existente preservado e encadeado (%s)." % ORIG)
    _write(hook, HOOK)
    print("Hook de git instalado em " + hook)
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
            print("pre-commit existente nao e do docu-sync; mantido. Remova o trecho a mao.")
    shutil.rmtree(_gitpath(root, "docu-sync"), ignore_errors=True)
    print("docu-sync removido do git.")
    return 0
