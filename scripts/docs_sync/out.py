import json
import sys


def utf8():
    """Console do Windows pode nao estar em UTF-8 e os nomes de docs tem acento."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")


def read_stdin_json():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.write("\n")
