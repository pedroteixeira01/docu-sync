import json
import unittest

from helpers import CFG, Repo


def pre(repo, cmd):
    return repo.run("hook_pre_tool.py", stdin=json.dumps(
        {"cwd": repo.root, "tool_name": "Bash", "tool_input": {"command": cmd}}))


class PreTool(unittest.TestCase):
    def setUp(self, cfg=CFG):
        self.r = Repo(cfg)
        self.addCleanup(self.r.close)
        self.r.write("infra/vpc.tf", "v1")
        self.r.commit()
        self.r.write("infra/vpc.tf", "v2")
        self.r.stage()

    def deny(self, out):
        return json.loads(out)["hookSpecificOutput"]

    def test_not_a_commit(self):
        for c in ("ls -la", "git status", "git log --grep commit", "git diff"):
            self.assertEqual(pre(self.r, c), (0, "", ""), c)

    def test_commit_with_pending_docs_blocks_then_repeats_short(self):
        rc, out, _ = pre(self.r, 'git commit -m "x"')
        h = self.deny(out)
        self.assertEqual((rc, h["permissionDecision"]), (0, "deny"))
        self.assertIn("docs/kb/infra.md, docs/architecture/infra.mmd", h["permissionDecisionReason"])
        self.assertIn("[skip-docs]", h["permissionDecisionReason"])
        h2 = self.deny(pre(self.r, 'git commit -m "x"')[1])
        self.assertEqual(h2["permissionDecision"], "deny")
        self.assertIn("same state", h2["permissionDecisionReason"])

    def test_skip_docs(self):
        self.assertEqual(pre(self.r, 'git commit -m "x [skip-docs]"'), (0, "", ""))

    def test_add_and_commit_in_the_same_line(self):
        self.r.git("reset", "-q")  # nothing staged; only a working tree change
        out = pre(self.r, 'git add -A && git commit -m "x"')[1]
        self.assertEqual(self.deny(out)["permissionDecision"], "deny")
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))  # nothing staged

    def test_does_not_charge_earlier_branch_commits(self):
        r = Repo(CFG)
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.write("other.txt", "1")
        r.commit()
        r.git("checkout", "-q", "-b", "feat")
        r.write("infra/vpc.tf", "2")  # earlier manual commit, docs not updated
        r.commit()
        r.write("other.txt", "2")
        self.assertEqual(pre(r, 'git add other.txt && git commit -m "x"'), (0, "", ""))

    def test_commit_a(self):
        self.r.git("reset", "-q")
        self.assertIn("deny", pre(self.r, 'git commit -am "x"')[1])

    def test_no_pending_docs(self):
        self.r.write("docs/kb/infra.md", "n")
        self.r.write("docs/architecture/infra.mmd", "n")
        self.r.stage()
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))

    def test_invalid_json(self):
        self.assertEqual(self.r.run("hook_pre_tool.py", stdin="not json"), (0, "", ""))


class PreToolModes(PreTool):
    def setUp(self):
        super().setUp(dict(CFG, claudeCommitMode="warn"))

    def test_warn(self):
        h = self.deny(pre(self.r, 'git commit -m "x"')[1])
        self.assertNotIn("permissionDecision", h)
        self.assertIn("docs/kb/infra.md", h["additionalContext"])
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))  # does not repeat

    # inherited tests that only make sense in block mode
    test_commit_with_pending_docs_blocks_then_repeats_short = test_add_and_commit_in_the_same_line = test_commit_a = None


class Off(unittest.TestCase):
    def test_off(self):
        r = Repo(dict(CFG, claudeCommitMode="off"))
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.commit()
        r.write("infra/vpc.tf", "2")
        r.stage()
        self.assertEqual(pre(r, "git commit -m x"), (0, "", ""))


class Stop(unittest.TestCase):
    def mk(self, **kw):
        r = Repo(dict(CFG, **kw))
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.commit()
        r.write("infra/vpc.tf", "2")
        return r

    def stop(self, r, **extra):
        return r.run("hook_stop.py", stdin=json.dumps(dict({"cwd": r.root}, **extra)))

    def test_off_by_default(self):
        self.assertEqual(self.stop(self.mk()), (0, "", ""))

    def test_stop_hook_active(self):
        self.assertEqual(self.stop(self.mk(stopHook=True), stop_hook_active=True), (0, "", ""))

    def test_blocks_once_per_state(self):
        r = self.mk(stopHook=True)
        out = json.loads(self.stop(r)[1])
        self.assertEqual(out["decision"], "block")
        self.assertIn("docs/kb/infra.md", out["reason"])
        self.assertEqual(self.stop(r), (0, "", ""))
        r.write("infra/other.tf", "new")  # new state -> warns again
        self.assertEqual(json.loads(self.stop(r)[1])["decision"], "block")


if __name__ == "__main__":
    unittest.main()
