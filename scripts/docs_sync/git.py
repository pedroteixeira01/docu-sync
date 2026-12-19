"""Chamadas ao git sempre em lista de argumentos (nunca shell)."""
import subprocess


def run(root, *args):
    try:
        p = subprocess.run(["git", "-C", root] + list(args), capture_output=True)
    except OSError:  # git ausente
        return 1, ""
    return p.returncode, p.stdout.decode("utf-8", "replace")


def toplevel(cwd):
    rc, out = run(cwd, "rev-parse", "--show-toplevel")
    return out.strip() if rc == 0 and out.strip() else None


def _names(root, *args):
    rc, out = run(root, *args)
    return [n for n in out.split("\0") if n] if rc == 0 else []


def list_files(root, pathspec):
    """Arquivos rastreados ou novos (nao ignorados) que casam com o pathspec do git."""
    return _names(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", pathspec)


def changed_files(root, base, staged, branch=True):
    groups = [("diff", "-z", "--cached", "--name-only")]
    if not staged:
        groups.append(("diff", "-z", "--name-only"))
        groups.append(("ls-files", "-z", "--others", "--exclude-standard"))  # arquivos novos
        for b in (base, "origin/" + base) if branch else ():
            if run(root, "rev-parse", "--verify", "-q", b)[0] == 0:
                groups.insert(0, ("diff", "-z", "--name-only", b + "...HEAD"))
                break
    seen = {}
    for g in groups:
        for n in _names(root, *g):
            seen[n.replace("\\", "/")] = 1
    return list(seen)
