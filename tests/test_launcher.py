import json
import os
import shutil
import subprocess
import unittest

from helpers import CFG, SCRIPTS, Repo

LAUNCH = os.path.join(SCRIPTS, "launch.sh")


@unittest.skipUnless(shutil.which("sh"), "sem sh")
class Launcher(unittest.TestCase):
    def go(self, repo, script, stdin="", **env):
        e = dict(os.environ, CLAUDE_PLUGIN_DATA=repo.data.name, **env)
        p = subprocess.run(["sh", LAUNCH, script], cwd=repo.root, input=stdin.encode(), env=e, capture_output=True)
        return p.returncode, p.stdout.decode("utf-8")

    def mk(self):
        r = Repo(CFG)
        self.addCleanup(r.close)
        r.write("infra/vpc.tf", "1")
        r.commit()
        r.write("infra/vpc.tf", "2")
        r.stage()
        return r

    def payload(self, r):
        return json.dumps({"cwd": r.root, "tool_input": {"command": "git commit -m x"}})

    def test_stdin_chega_ao_hook_sem_user_config(self):
        r = self.mk()
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_OPTION_PYTHON_COMMAND"}
        p = subprocess.run(["sh", LAUNCH, "hook_pre_tool.py"], cwd=r.root, input=self.payload(r).encode(),
                           env=dict(env, CLAUDE_PLUGIN_DATA=r.data.name), capture_output=True)
        out = json.loads(p.stdout.decode("utf-8"))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_python_command_invalido_cai_no_fallback(self):
        r = self.mk()
        rc, out = self.go(r, "hook_pre_tool.py", self.payload(r), CLAUDE_PLUGIN_OPTION_PYTHON_COMMAND="nao-existe")
        self.assertIn("deny", out)

    def test_python_command_configurado_e_usado(self):
        r = self.mk()
        import sys
        rc, out = self.go(r, "hook_pre_tool.py", self.payload(r), CLAUDE_PLUGIN_OPTION_PYTHON_COMMAND=sys.executable)
        self.assertIn("deny", out)


if __name__ == "__main__":
    unittest.main()
