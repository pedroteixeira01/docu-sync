"""Hook de git para commits manuais. Imprime a lista; nunca chama modelo."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docs_sync import config, core, git, out  # noqa: E402


def main():
    out.utf8()
    if os.environ.get("DOCS_SYNC_SKIP") == "1":
        return 0
    root = git.toplevel(os.getcwd())
    cfg = config.load(root) if root else None
    if not cfg or not cfg["gitHook"].get("enabled", True):
        return 0
    res = core.analyze(root, cfg, True)
    if not core.pending(res) and not res["manual"]:
        return 0
    print(core.format_text(res))
    print("Para atualizar: abra o Claude Code e rode /docu-sync:update")
    return 1 if cfg["gitHook"].get("block") and core.pending(res) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print("docu-sync: %s" % e, file=sys.stderr)
        sys.exit(0)
