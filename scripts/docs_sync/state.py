"""Last warned hash per repo/kind, stored in ${CLAUDE_PLUGIN_DATA}."""
import json
import os
import tempfile


def _path():
    d = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(tempfile.gettempdir(), "docu-sync")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "warned.json")


def _load():
    try:
        with open(_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get(root, kind):
    return _load().get(root + "|" + kind)


def put(root, kind, value):
    data = _load()
    data[root + "|" + kind] = value
    try:
        with open(_path(), "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass
