import json
import os
import shutil
import subprocess
import unittest

from helpers import CFG, Repo

HAS_SH = shutil.which("sh") is not None


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def hookfile(r, name="pre-commit"):
    return os.path.join(r.root, ".git", "hooks", name)


class Install(unittest.TestCase):
    def mk(self, cfg=CFG):
        r = Repo(cfg)
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.commit()
        return r

    def run_hook(self, r, env=None):
        e = {k: v for k, v in os.environ.items() if k != "DOCS_SYNC_SKIP"}
        e.update(env or {})
        p = subprocess.run(["sh", hookfile(r)], cwd=r.root, capture_output=True, env=e)
        return p.returncode, p.stdout.decode("utf-8")

    def test_clean_repo(self):
        r = self.mk()
        self.assertEqual(r.stale("--install-git-hook")[0], 0)
        self.assertIn("docu-sync:managed", read(hookfile(r)))
        self.assertTrue(os.path.isfile(os.path.join(r.root, ".git", "docu-sync", "git_pre_commit.py")))
        self.assertTrue(os.path.isfile(os.path.join(r.root, ".git", "docu-sync", "docs_sync", "core.py")))
        r.stale("--install-git-hook")  # idempotent
        self.assertFalse(os.path.exists(hookfile(r, "pre-commit.docu-sync-orig")))

    @unittest.skipUnless(HAS_SH, "no sh")
    def test_runs_and_warns_without_blocking(self):
        r = self.mk()
        r.stale("--install-git-hook")
        self.assertEqual(self.run_hook(r), (0, ""))  # nothing staged
        r.write("infra/vpc.tf", "2")
        r.stage()
        rc, out = self.run_hook(r)
        self.assertEqual(rc, 0)
        self.assertIn("docs/kb/infra.md", out)
        self.assertTrue(out.rstrip().endswith("To update: open Claude Code and run /docu-sync:update"))

    @unittest.skipUnless(HAS_SH, "no sh")
    def test_block_and_escape(self):
        r = self.mk(dict(CFG, gitHook={"enabled": True, "block": True}))
        r.stale("--install-git-hook")
        r.write("infra/vpc.tf", "2")
        r.stage()
        self.assertEqual(self.run_hook(r)[0], 1)
        self.assertEqual(self.run_hook(r, {"DOCS_SYNC_SKIP": "1"}), (0, ""))

    def test_husky_is_not_installed_over(self):
        r = self.mk()
        os.makedirs(os.path.join(r.root, ".husky"))
        rc, out, _ = r.stale("--install-git-hook")
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(hookfile(r)))
        self.assertIn(".husky/pre-commit", out)
        self.assertIn("git-path docu-sync", out)

    def test_pre_commit_framework_is_not_installed_over(self):
        r = self.mk()
        r.write(".pre-commit-config.yaml", "repos: []")
        out = r.stale("--install-git-hook")[1]
        self.assertFalse(os.path.exists(hookfile(r)))
        self.assertIn("repo: local", out)

    def test_existing_hook_is_chained(self):
        r = self.mk()
        os.makedirs(os.path.dirname(hookfile(r)), exist_ok=True)
        with open(hookfile(r), "w", newline="\n") as f:
            f.write("#!/bin/sh\necho dev-hook\n")
        r.stale("--install-git-hook")
        orig = hookfile(r, "pre-commit.docu-sync-orig")
        self.assertIn("dev-hook", read(orig))
        self.assertIn("docu-sync:managed", read(hookfile(r)))
        if HAS_SH and os.name != "nt":
            os.chmod(orig, 0o755)
            self.assertIn("dev-hook", self.run_hook(r)[1])
        r.stale("--uninstall-git-hook")
        self.assertIn("dev-hook", read(hookfile(r)))
        self.assertFalse(os.path.exists(orig))
        self.assertFalse(os.path.exists(os.path.join(r.root, ".git", "docu-sync")))

    def test_uninstall_removes_own_hook(self):
        r = self.mk()
        r.stale("--install-git-hook")
        r.stale("--uninstall-git-hook")
        self.assertFalse(os.path.exists(hookfile(r)))


if __name__ == "__main__":
    unittest.main()
