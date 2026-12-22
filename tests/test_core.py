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

    def test_no_config(self):
        r = Repo(cfg=None)
        self.addCleanup(r.close)
        r.write("a.py", "1")
        self.assertEqual(r.stale(), (0, "", ""))

    def test_docs_map_itself_is_not_code(self):
        self.r.write("services/new/.claude/docs-map.json", "{}")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_ignored_only(self):
        self.r.write("README.md", "v2")
        self.r.write("infra/vpc.test.tf", "v2")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_mapped(self):
        self.r.write("infra/vpc.tf", "v2")
        rc, out, _ = self.r.stale()
        self.assertEqual(rc, 0)
        self.assertEqual(out.splitlines()[0], "DOCS TO REVIEW:")
        self.assertIn("- docs/kb/infra.md  <- infra/vpc.tf", out)
        self.assertIn("- docs/architecture/infra.mmd  <- infra/vpc.tf", out)

    def test_staged(self):
        self.r.write("infra/vpc.tf", "v2")
        self.assertEqual(self.r.stale("--staged"), (0, "", ""))
        self.r.stage()
        self.assertIn("docs/kb/infra.md", self.r.stale("--staged")[1])

    def test_doc_also_changed(self):
        self.r.write("infra/vpc.tf", "v2")
        self.r.write("docs/kb/infra.md", "new")
        out = self.r.stale()[1]
        self.assertNotIn("docs/kb/infra.md", out)
        self.assertIn("docs/architecture/infra.mmd", out)

    def test_branch_vs_base(self):
        self.r.git("checkout", "-q", "-b", "feat")
        self.r.write("infra/vpc.tf", "v2")
        self.r.commit()
        self.assertIn("docs/kb/infra.md", self.r.stale()[1])

    def test_categories(self):
        cfg = {
            "mappings": [
                {"code": ["services/billing/src/**"], "docs": ["docs/business-rules/billing.md#Calculation"]},
                {"code": ["services/api/src/**"], "docs": ["docs/overview.drawio", "services/api/openapi.json"]},
                {"code": ["services/web/src/**"], "docs": ["CHANGELOG.md"]},
            ],
            "reviewRequired": ["docs/business-rules/**"], "generated": ["**/openapi.json"],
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
            "DOCS TO REVIEW:", "- CHANGELOG.md (append only)  <- services/web/src/m.py",
            "REVIEW WITH CONFIRMATION:", "- docs/business-rules/billing.md#Calculation  <- services/billing/src/m.py",
            "MANUAL REVIEW (diagram):", "- docs/overview.drawio  <- services/api/src/m.py",
            "RUN GENERATOR:", "- services/api/openapi.json",
            "UNMAPPED:", "- services/notify/src/m.py",
        ])

    def test_unmapped_skips_noise_but_explicit_mapping_wins(self):
        for f in (".github/CODEOWNERS", ".easignore", "package.json", "x.lock", "Dockerfile", "web/biome.jsonc",
                  "a/tests/t.py", "docs/notes.md"):
            self.r.write(f, "2")
        self.r.write("tools/script.py", "1")
        self.assertEqual(self.r.stale()[1].splitlines(), ["UNMAPPED:", "- tools/script.py"])
        r = Repo({"mappings": [{"code": ["package.json"], "docs": ["docs/setup.md"]}]})
        self.addCleanup(r.close)
        r.write("package.json", "1")
        r.commit()
        r.write("package.json", "2")
        self.assertIn("- docs/setup.md  <- package.json", r.stale()[1])

    def test_base_branch_defaults_to_remote_default_branch(self):
        self.r.git("checkout", "-q", "-b", "dev")
        self.r.write("services/api/src/app.py", "v2")  # work already on the default branch
        self.r.commit()
        self.r.git("update-ref", "refs/remotes/origin/dev", "dev")
        self.r.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/dev")
        self.r.git("checkout", "-q", "-b", "feat")
        self.r.write("infra/vpc.tf", "v2")
        self.r.commit()
        out = self.r.stale()[1]
        self.assertIn("docs/kb/infra.md", out)
        self.assertNotIn("software.d2", out)
        # an explicit baseBranch still wins
        self.r.write(".claude/docs-map.json", json.dumps(dict(CFG, baseBranch="main")))
        self.assertIn("software.d2", self.r.stale()[1])

    def test_binaries_are_manual_by_default(self):
        r = Repo({"mappings": [{"code": ["a/**"], "docs": ["docs/arch.drawio", "docs/img.png"]}]})
        self.addCleanup(r.close)
        r.write("a/x.py", "1")
        r.commit()
        r.write("a/x.py", "2")
        self.assertEqual(r.stale()[1].splitlines()[:3],
                         ["MANUAL REVIEW (diagram):", "- docs/arch.drawio  <- a/x.py", "- docs/img.png  <- a/x.py"])

    def test_limit(self):
        cfg = {"mappings": [{"code": ["a/**"], "docs": ["d1.md", "d2.md"]}], "maxDocsPerRun": 1}
        r = Repo(cfg)
        self.addCleanup(r.close)
        r.write("a/x.py", "1")
        r.commit()
        r.write("a/x.py", "2")
        self.assertIn("LIMIT: 2 docs", r.stale()[1])

    def test_stable_hash(self):
        self.r.write("infra/vpc.tf", "v2")
        h1 = self.r.stale("--hash")[1]
        self.assertEqual(h1, self.r.stale("--hash")[1])
        self.assertTrue(h1.strip())
        self.r.write("services/api/src/app.py", "v2")
        self.assertNotEqual(h1, self.r.stale("--hash")[1])

    def test_json(self):
        self.r.write("infra/vpc.tf", "v2")
        data = json.loads(self.r.stale("--json")[1])
        self.assertEqual([e["doc"] for e in data["edit"]], ["docs/kb/infra.md", "docs/architecture/infra.mmd"])

    def test_accents_and_spaces(self):
        self.r.write("services/cobrança/src/relatório final.py", "1")
        self.r.commit()
        self.r.write("services/cobrança/src/relatório final.py", "2")
        out = self.r.stale()[1]
        self.assertIn("docs/architecture/software.d2  <- services/cobrança/src/relatório final.py", out)


class Monorepo(unittest.TestCase):
    def setUp(self):
        cfg = dict(CFG, packageConfigs=["services/*/.claude/docs-map.json"])
        self.r = Repo(cfg)
        self.addCleanup(self.r.close)
        self.r.write("services/a/.claude/docs-map.json", json.dumps(
            {"mappings": [{"code": ["src/**"], "docs": ["docs/api.md"]}], "ignore": ["**/*.test.*"]}))
        self.r.write("services/b/.claude/docs-map.json", "{ broken")  # only read if b changes
        self.r.write("services/a/src/x.py", "1")
        self.r.write("services/a/src/x.test.py", "1")
        self.r.commit()

    def test_relative_path_and_only_changed_packages(self):
        self.r.write("services/a/src/x.py", "2")
        rc, out, err = self.r.stale()
        self.assertEqual((rc, err), (0, ""))
        self.assertIn("- services/a/docs/api.md  <- services/a/src/x.py", out)

    def test_root_doc_referenced_by_package(self):
        self.r.write("services/a/.claude/docs-map.json", json.dumps(
            {"mappings": [{"code": ["src/**"], "docs": ["../../docs/api.md"]}]}))
        self.r.commit()
        self.r.write("services/a/src/x.py", "2")
        self.assertIn("- docs/api.md  <- services/a/src/x.py", self.r.stale()[1])
        self.r.write("docs/api.md", "new")  # doc updated in the diff -> up to date
        self.assertNotIn("docs/api.md", self.r.stale()[1])

    def test_package_ignore(self):
        self.r.write("services/a/src/x.test.py", "2")
        self.assertEqual(self.r.stale(), (0, "", ""))

    def test_invalid_package_config_warns_without_breaking(self):
        self.r.write("services/b/src/y.py", "1")
        rc, out, err = self.r.stale()
        self.assertEqual((rc, out), (0, ""))
        self.assertIn("is invalid", err)


if __name__ == "__main__":
    unittest.main()
