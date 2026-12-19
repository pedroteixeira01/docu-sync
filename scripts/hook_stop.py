"""Stop (opcional, `stopHook: true`): avisa uma vez por estado de docs pendentes."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docs_sync import config, core, git, out, state  # noqa: E402


def main():
    out.utf8()
    data = out.read_stdin_json()
    if data.get("stop_hook_active"):  # evita loop
        return 0
    root = git.toplevel(data.get("cwd") or os.getcwd())
    cfg = config.load(root) if root else None
    if not cfg or not cfg["stopHook"]:
        return 0
    res = core.analyze(root, cfg, False, branch=False)
    docs = core.pending(res)
    if not docs or state.get(root, "stop") == res["hash"]:
        return 0
    state.put(root, "stop", res["hash"])
    out.emit({"decision": "block", "reason":
              "Docs possivelmente defasados: %s. Rode /docu-sync:update ou, se a mudança não afeta comportamento documentado, apenas encerre."
              % core.docs_msg(docs)})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print("docu-sync: %s" % e, file=sys.stderr)
        sys.exit(0)
