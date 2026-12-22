"""Loads .claude/docs-map.json (repo root) and merges package configs."""
import json
import os
import posixpath

from . import git
from .globs import match_any, norm

REL = ".claude/docs-map.json"
LISTS = ("ignore", "appendOnly", "reviewRequired", "generated")
TEXT_DIAGRAMS = ["**/*.mmd", "**/*.mermaid", "**/*.d2"]
BINARY_DIAGRAMS = ["**/*.drawio", "**/*.png", "**/*.svg", "**/*.jpg", "**/*.jpeg"]


class ConfigError(Exception):
    pass


def _read(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ConfigError("%s is invalid: %s" % (path, e))
    if not isinstance(data, dict):
        raise ConfigError("%s is invalid: expected a JSON object" % path)
    return data


def load(root):
    """Root config, or None if the repo does not use the plugin."""
    path = os.path.join(root, *REL.split("/"))
    if not os.path.isfile(path):
        return None
    raw = _read(path)
    diagrams = raw.get("diagrams") or {}
    cfg = {
        "claudeCommitMode": raw.get("claudeCommitMode", "block"),
        "stopHook": bool(raw.get("stopHook", False)),
        "gitHook": dict({"enabled": True, "block": False}, **(raw.get("gitHook") or {})),
        "baseBranch": raw.get("baseBranch"),  # None = detect the remote default branch
        "maxDocsPerRun": int(raw.get("maxDocsPerRun", 3)),
        "packageConfigs": list(raw.get("packageConfigs") or []),
        "mappings": [dict(m) for m in raw.get("mappings") or []],
        "text": list(diagrams.get("text", TEXT_DIAGRAMS)),
        "manual": list(diagrams.get("manualOnly", BINARY_DIAGRAMS)),
    }
    for k in LISTS:
        cfg[k] = list(raw.get(k) or [])
    return cfg


def _pre(pkg, patterns):
    # normpath resolves "../" (a root doc referenced from a package); the "**" glob is unaffected
    return [posixpath.normpath("%s/%s" % (pkg, norm(p))) for p in patterns]


def add_packages(root, cfg, changed):
    """Merges package configs, only for packages that have files in the diff."""
    if not cfg["packageConfigs"]:
        return
    for rel in git.list_files(root, ":(glob)**/" + REL):
        if rel == REL or not match_any(rel, cfg["packageConfigs"]):
            continue
        pkg = rel[: -len("/" + REL)]
        if not any(f.startswith(pkg + "/") for f in changed):
            continue
        raw = _read(os.path.join(root, *rel.split("/")))
        for m in raw.get("mappings") or []:
            cfg["mappings"].append({"code": _pre(pkg, m.get("code", [])), "docs": _pre(pkg, m.get("docs", []))})
        for k in LISTS:
            cfg[k] += _pre(pkg, raw.get(k) or [])
        d = raw.get("diagrams") or {}
        cfg["text"] += _pre(pkg, d.get("text", []))
        cfg["manual"] += _pre(pkg, d.get("manualOnly", []))
