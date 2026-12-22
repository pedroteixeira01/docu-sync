"""Git calls always use an argument list (never a shell string)."""
import subprocess


def run(root, *args):
    try:
        p = subprocess.run(["git", "-C", root] + list(args), capture_output=True)
    except OSError:  # git not installed
        return 1, ""
    return p.returncode, p.stdout.decode("utf-8", "replace")


def toplevel(cwd):
    rc, out = run(cwd, "rev-parse", "--show-toplevel")
    return out.strip() if rc == 0 and out.strip() else None


def _names(root, *args):
    rc, out = run(root, *args)
    return [n for n in out.split("\0") if n] if rc == 0 else []


def list_files(root, pathspec):
    """Tracked or new (not ignored) files matching the git pathspec."""
    return _names(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", pathspec)


def base_candidates(root, base):
    """Refs to diff against. Explicit baseBranch wins; otherwise the remote default branch (origin/HEAD)."""
    if base:
        return [base, "origin/" + base]
    rc, out = run(root, "symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD")
    default = out.strip() if rc == 0 else ""
    local = default.split("/", 1)[1] if "/" in default else ""
    return [b for b in (default, local, "main", "origin/main", "master", "origin/master") if b]


def changed_files(root, base, staged, branch=True):
    groups = [("diff", "-z", "--cached", "--name-only")]
    if not staged:
        groups.append(("diff", "-z", "--name-only"))
        groups.append(("ls-files", "-z", "--others", "--exclude-standard"))  # new files
        for b in base_candidates(root, base) if branch else ():
            if run(root, "rev-parse", "--verify", "-q", b)[0] == 0:
                groups.insert(0, ("diff", "-z", "--name-only", b + "...HEAD"))
                break
    seen = {}
    for g in groups:
        for n in _names(root, *g):
            seen[n.replace("\\", "/")] = 1
    return list(seen)
