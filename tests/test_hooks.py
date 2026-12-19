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

    def test_nao_commit(self):
        for c in ("ls -la", "git status", "git log --grep commit", "git diff"):
            self.assertEqual(pre(self.r, c), (0, "", ""), c)

    def test_commit_com_pendencia_bloqueia_e_repete_curto(self):
        rc, out, _ = pre(self.r, 'git commit -m "x"')
        h = self.deny(out)
        self.assertEqual((rc, h["permissionDecision"]), (0, "deny"))
        self.assertIn("docs/kb/infra.md, docs/arquitetura/infra.mmd", h["permissionDecisionReason"])
        self.assertIn("[skip-docs]", h["permissionDecisionReason"])
        h2 = self.deny(pre(self.r, 'git commit -m "x"')[1])
        self.assertEqual(h2["permissionDecision"], "deny")
        self.assertIn("mesmo estado", h2["permissionDecisionReason"])

    def test_skip_docs(self):
        self.assertEqual(pre(self.r, 'git commit -m "x [skip-docs]"'), (0, "", ""))

    def test_add_e_commit_na_mesma_linha(self):
        self.r.git("reset", "-q")  # nada staged; so alteracao no working tree
        out = pre(self.r, 'git add -A && git commit -m "x"')[1]
        self.assertEqual(self.deny(out)["permissionDecision"], "deny")
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))  # staged vazio

    def test_nao_cobra_commits_anteriores_da_branch(self):
        r = Repo(CFG)
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.write("other.txt", "1")
        r.commit()
        r.git("checkout", "-q", "-b", "feat")
        r.write("infra/vpc.tf", "2")  # commit manual anterior, docs nao atualizados
        r.commit()
        r.write("other.txt", "2")
        self.assertEqual(pre(r, 'git add other.txt && git commit -m "x"'), (0, "", ""))

    def test_commit_a(self):
        self.r.git("reset", "-q")
        self.assertIn("deny", pre(self.r, 'git commit -am "x"')[1])

    def test_sem_pendencia(self):
        self.r.write("docs/kb/infra.md", "n")
        self.r.write("docs/arquitetura/infra.mmd", "n")
        self.r.stage()
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))

    def test_json_invalido(self):
        self.assertEqual(self.r.run("hook_pre_tool.py", stdin="nao e json"), (0, "", ""))


class PreToolModos(PreTool):
    def setUp(self):
        super().setUp(dict(CFG, claudeCommitMode="warn"))

    def test_warn(self):
        h = self.deny(pre(self.r, 'git commit -m "x"')[1])
        self.assertNotIn("permissionDecision", h)
        self.assertIn("docs/kb/infra.md", h["additionalContext"])
        self.assertEqual(pre(self.r, 'git commit -m "x"'), (0, "", ""))  # nao repete

    # herdados que so valem no modo block
    test_commit_com_pendencia_bloqueia_e_repete_curto = test_add_e_commit_na_mesma_linha = test_commit_a = None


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

    def test_desligado_por_padrao(self):
        self.assertEqual(self.stop(self.mk()), (0, "", ""))

    def test_stop_hook_active(self):
        self.assertEqual(self.stop(self.mk(stopHook=True), stop_hook_active=True), (0, "", ""))

    def test_bloqueia_uma_vez_por_estado(self):
        r = self.mk(stopHook=True)
        out = json.loads(self.stop(r)[1])
        self.assertEqual(out["decision"], "block")
        self.assertIn("docs/kb/infra.md", out["reason"])
        self.assertEqual(self.stop(r), (0, "", ""))
        r.write("infra/other.tf", "novo")  # estado novo -> avisa de novo
        self.assertEqual(json.loads(self.stop(r)[1])["decision"], "block")


if __name__ == "__main__":
    unittest.main()
