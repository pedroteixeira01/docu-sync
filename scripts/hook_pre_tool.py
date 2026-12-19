"""PreToolUse (Bash): blocks/warns when Claude is about to commit with pending docs."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docs_sync import config, core, git, out, state  # noqa: E402

_GIT = r"\bgit(?:\s+-[Cc]\s+\S+|\s+-\S+)*\s+"
COMMIT = re.compile(_GIT + r"commit\b")
ADD = re.compile(_GIT + r"add\b")
ALL = re.compile(r"\s(?:-[A-Za-z]*a[A-Za-z]*|--all)(?=\s|$)")  # -a, -am, --all
ESCAPE = "Run /docu-sync:update or, if the change does not affect documented behavior, include [skip-docs] in the commit message."


def main():
    out.utf8()
    data = out.read_stdin_json()
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if not COMMIT.search(cmd) or "[skip-docs]" in cmd or "DOCS_SYNC_SKIP=1" in cmd:
        return 0
    root = git.toplevel(data.get("cwd") or os.getcwd())
    cfg = config.load(root) if root else None
    mode = cfg and cfg["claudeCommitMode"]
    if mode not in ("block", "warn"):
        return 0
    # `git add ... && git commit` or `commit -a`: at PreToolUse time nothing is staged yet.
    staged_only = not (ADD.search(cmd) or ALL.search(cmd))
    res = core.analyze(root, cfg, staged_only, branch=False)
    docs = core.pending(res)
    if not docs:
        return 0
    seen = state.get(root, "commit") == res["hash"]
    state.put(root, "commit", res["hash"])
    if mode == "block":
        reason = ("Docs still pending (same state). Run /docu-sync:update or include [skip-docs] in the commit message."
                  if seen else "Docs possibly out of date: %s. %s" % (core.docs_msg(docs), ESCAPE))
        out.emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                         "permissionDecisionReason": reason}})
    elif not seen:
        out.emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext":
                  "Docs possibly out of date: %s. Run /docu-sync:update if the change affects documented behavior."
                  % core.docs_msg(docs)}})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # a hook must never break the session
        print("docu-sync: %s" % e, file=sys.stderr)
        sys.exit(0)
