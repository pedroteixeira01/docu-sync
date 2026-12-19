import json
import os
import subprocess
import sys
import tempfile

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")

CFG = {
    "mappings": [
        {"code": ["infra/**", "**/*.tf"], "docs": ["docs/kb/infra.md", "docs/architecture/infra.mmd"]},
        {"code": ["services/*/src/**"], "docs": ["docs/architecture/software.d2"]},
    ],
    "ignore": ["**/*.test.*", "**/*.md"],
}


class Repo:
    def __init__(self, cfg=CFG):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self._tmp.name)
        self.data = tempfile.TemporaryDirectory()
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        for k, v in (("user.email", "t@t"), ("user.name", "t"), ("commit.gpgsign", "false")):
            self.git("config", k, v)
        if cfg is not None:
            self.write(".claude/docs-map.json", json.dumps(cfg))

    def close(self):
        self._tmp.cleanup()
        self.data.cleanup()

    def git(self, *a):
        return subprocess.run(["git", "-C", self.root] + list(a), check=True, capture_output=True)

    def write(self, rel, text="x"):
        p = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c")

    def stage(self):
        self.git("add", "-A")

    def run(self, script, *args, stdin=None, env=None):
        e = {k: v for k, v in os.environ.items() if k != "DOCS_SYNC_SKIP"}
        e.update(CLAUDE_PLUGIN_DATA=self.data.name, **(env or {}))
        p = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + list(args), cwd=self.root,
                           input=stdin.encode("utf-8") if stdin is not None else None,
                           capture_output=True, env=e)
        return p.returncode, p.stdout.decode("utf-8"), p.stderr.decode("utf-8")

    def stale(self, *args):
        return self.run("docs_stale.py", *args)
