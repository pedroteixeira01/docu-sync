"""Glob (`**`, `*`, `?`) -> regex. No fnmatch and no PurePath.full_match (3.13 only)."""
import re
from functools import lru_cache


def norm(path):
    p = path.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


@lru_cache(maxsize=None)
def _rx(pattern):
    p = norm(pattern)
    out = []
    i = 0
    while i < len(p):
        c = p[i]
        if p.startswith("**", i):
            if p.startswith("/", i + 2):  # '**/' = zero or more directories
                out.append("(?:.*/)?")
                i += 3
            else:
                out.append(".*")
                i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("".join(out) + r"\Z", re.DOTALL)


def match(path, pattern):
    return _rx(pattern).match(norm(path)) is not None


def match_any(path, patterns):
    return any(match(path, p) for p in patterns)
