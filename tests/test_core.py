import json
import os
import sys
import unittest

from helpers import CFG, SCRIPTS, Repo

sys.path.insert(0, SCRIPTS)
from docs_sync.globs import match  # noqa: E402


class Globs(unittest.TestCase):
    def test_match(self):
        self.assertTrue(match("infra/a/b.tf", "infra/**"))
        self.assertTrue(match("x.tf", "**/*.tf"))
        self.assertTrue(match("a/b/x.tf", "**/*.tf"))
        self.assertTrue(match("services/api/src/a/b.py", "services/*/src/**"))
        self.assertFalse(match("services/api/x/src/a.py", "services/*/src/**"))
        self.assertTrue(match("a/x.test.js", "**/*.test.*"))
        self.assertTrue(match("a/b", "a/?"))
        self.assertFalse(match("a/bc", "a/?"))
        self.assertTrue(match("a\\b.py", "a/*.py"))


class Core(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(self.r.close)
        self.r.write("infra/vpc.tf", "v1")
        self.r.write("infra/vpc.test.tf", "v1")
        self.r.write("services/api/src/app.py", "v1")
        self.r.write("README.md", "v1")
        self.r.commit()

    def test_sem_config(self):
        r = Repo(cfg=None)
        self.addCleanup(r.close)
        r.write("a.py", "1")
        self.assertEqual(r.stale(), (0, "", ""))

    def test_proprio_docs_map_nao_e_codigo(self):
        self.r.write("services/novo/.claude/docs-map.json", "{}")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_so_ignorado(self):
        self.r.write("README.md", "v2")
        self.r.write("infra/vpc.test.tf", "v2")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_mapeado(self):
        self.r.write("infra/vpc.tf", "v2")
        rc, out, _ = self.r.stale()
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines()[0], "DOCS A REVISAR:")
        self.assertIn("- docs/kb/infra.md  <- infra/vpc.tf", out)
        self.assertIn("- docs/arquitetura/infra.mmd  <- infra/vpc.tf", out)

    def test_staged(self):
        self.r.write("infra/vpc.tf", "v2")
        self.assertEqual(self.r.stale("--staged"), (0, "", ""))
        self.r.stage()
        self.assertIn("docs/kb/infra.md", self.r.stale("--staged")[1])

    def test_doc_tambem_alterado(self):
        self.r.write("infra/vpc.tf", "v2")
        self.r.write("docs/kb/infra.md", "novo")
        out = self.r.stale()[1]
        self.assertNotIn("docs/kb/infra.md", out)
        self.assertIn("docs/arquitetura/infra.mmd", out)

    def test_branch_vs_base(self):
        self.r.git("checkout", "-q", "-b", "feat")
        self.r.write("infra/vpc.tf", "v2")
        self.r.commit()
        self.assertIn("docs/kb/infra.md", self.r.stale()[1])

    def test_categorias(self):
        cfg = {
            "mappings": [
                {"code": ["services/billing/src/**"], "docs": ["docs/regras-negocio/faturamento.md#Cálculo"]},
                {"code": ["services/api/src/**"], "docs": ["docs/visao-geral.drawio", "services/api/openapi.json"]},
                {"code": ["services/web/src/**"], "docs": ["CHANGELOG.md"]},
            ],
            "reviewRequired": ["docs/regras-negocio/**"], "generated": ["**/openapi.json"],
            "appendOnly": ["CHANGELOG.md"], "diagrams": {"manualOnly": ["**/*.drawio"]},
        }
        r = Repo(cfg)
        self.addCleanup(r.close)
        for f in ("billing", "api", "web", "notify"):
            r.write("services/%s/src/m.py" % f, "1")
        r.commit()
        for f in ("billing", "api", "web", "notify"):
            r.write("services/%s/src/m.py" % f, "2")
        out = r.stale()[1].splitlines()
        self.assertEqual(out, [
            "DOCS A REVISAR:", "- CHANGELOG.md (só acrescentar)  <- services/web/src/m.py",
            "REVISAR COM CONFIRMAÇÃO:", "- docs/regras-negocio/faturamento.md#Cálculo  <- services/billing/src/m.py",
            "REVISÃO MANUAL (diagrama):", "- docs/visao-geral.drawio  <- services/api/src/m.py",
            "RODAR GERADOR:", "- services/api/openapi.json",
            "SEM MAPEAMENTO:", "- services/notify/src/m.py",
        ])

    def test_manual_por_padrao_para_binarios(self):
        r = Repo({"mappings": [{"code": ["a/**"], "docs": ["docs/arq.drawio", "docs/img.png"]}]})
        self.addCleanup(r.close)
        r.write("a/x.py", "1")
        r.commit()
        r.write("a/x.py", "2")
        self.assertEqual(r.stale()[1].splitlines()[:3],
                         ["REVISÃO MANUAL (diagrama):", "- docs/arq.drawio  <- a/x.py", "- docs/img.png  <- a/x.py"])

    def test_limite(self):
        cfg = {"mappings": [{"code": ["a/**"], "docs": ["d1.md", "d2.md"]}], "maxDocsPerRun": 1}
        r = Repo(cfg)
        self.addCleanup(r.close)
        r.write("a/x.py", "1")
        r.commit()
        r.write("a/x.py", "2")
        self.assertIn("LIMITE: 2 docs", r.stale()[1])

    def test_hash_estavel(self):
        self.r.write("infra/vpc.tf", "v2")
        h1 = self.r.stale("--hash")[1]
        self.assertEqual(h1, self.r.stale("--hash")[1])
        self.assertTrue(h1.strip())
        self.r.write("services/api/src/app.py", "v2")
        self.assertNotEqual(h1, self.r.stale("--hash")[1])

    def test_json(self):
        self.r.write("infra/vpc.tf", "v2")
        data = json.loads(self.r.stale("--json")[1])
        self.assertEqual([e["doc"] for e in data["edit"]], ["docs/kb/infra.md", "docs/arquitetura/infra.mmd"])

    def test_acento_e_espaco(self):
        self.r.write("services/cobrança/src/relatório final.py", "1")
        self.r.commit()
        self.r.write("services/cobrança/src/relatório final.py", "2")
        out = self.r.stale()[1]
        self.assertIn("docs/arquitetura/software.d2  <- services/cobrança/src/relatório final.py", out)


class Monorepo(unittest.TestCase):
    def setUp(self):
        cfg = dict(CFG, packageConfigs=["services/*/.claude/docs-map.json"])
        self.r = Repo(cfg)
        self.addCleanup(self.r.close)
        self.r.write("services/a/.claude/docs-map.json", json.dumps(
            {"mappings": [{"code": ["src/**"], "docs": ["docs/api.md"]}], "ignore": ["**/*.test.*"]}))
        self.r.write("services/b/.claude/docs-map.json", "{ quebrado")  # so avaliado se b mudar
        self.r.write("services/a/src/x.py", "1")
        self.r.write("services/a/src/x.test.py", "1")
        self.r.commit()

    def test_caminho_relativo_e_so_pacotes_alterados(self):
        self.r.write("services/a/src/x.py", "2")
        rc, out, err = self.r.stale()
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("- services/a/docs/api.md  <- services/a/src/x.py", out)

    def test_doc_da_raiz_referenciado_por_pacote(self):
        self.r.write("services/a/.claude/docs-map.json", json.dumps(
            {"mappings": [{"code": ["src/**"], "docs": ["../../docs/api.md"]}]}))
        self.r.commit()
        self.r.write("services/a/src/x.py", "2")
        self.assertIn("- docs/api.md  <- services/a/src/x.py", self.r.stale()[1])
        self.r.write("docs/api.md", "novo")  # doc atualizado no diff -> em dia
        self.assertNotIn("docs/api.md", self.r.stale()[1])

    def test_ignore_do_pacote(self):
        self.r.write("services/a/src/x.test.py", "2")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_pacote_invalido_avisa_sem_quebrar(self):
        self.r.write("services/b/src/y.py", "1")
        rc, out, err = self.r.stale()
        self.assertEqual((rc, out), (0, ""))
        self.assertIn("invalido", err)


if __name__ == "__main__":
    unittest.main()
