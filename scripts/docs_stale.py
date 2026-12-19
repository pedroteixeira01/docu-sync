"""Core: says which docs need review. Never calls a model."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docs_sync import config, core, git, githook, out  # noqa: E402


def main(argv=None):
    out.utf8()
    ap = argparse.ArgumentParser(description="Lists out-of-date docs (no model involved).")
    ap.add_argument("--staged", action="store_true", help="consider only what is staged")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--hash", action="store_true")
    ap.add_argument("--install-git-hook", action="store_true")
    ap.add_argument("--uninstall-git-hook", action="store_true")
    args = ap.parse_args(argv)

    root = git.toplevel(os.getcwd())
    if not root:
        return 0
    if args.install_git_hook:
        return githook.install(root)
    if args.uninstall_git_hook:
        return githook.uninstall(root)
    try:
        cfg = config.load(root)
        if cfg is None:
            return 0
        res = core.analyze(root, cfg, args.staged)
    except config.ConfigError as e:
        print("docu-sync: %s" % e, file=sys.stderr)
        return 0
    if not core.has_output(res):
        return 0
    if args.hash:
        print(res["hash"])
    elif args.json:
        out.emit(res)
    else:
        print(core.format_text(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
