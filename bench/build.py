#!/usr/bin/env python3
"""Build benchmark repos from real commits. Usage: build.py [scenario ...]

For each scenario in scenarios.json: a fresh repo at the commit's parent (no history, so the model cannot peek at the
future), with the commit's non-doc changes applied uncommitted. Docs stay stale ("stale") or are also updated
("uptodate"). The docs the human changed in the commit are saved as ground truth.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("BENCH_WORK", os.path.join(HERE, "work"))
DOC = re.compile(r"\.(md|mdx|d2|mmd|mermaid)$")


def git(repo, *a, inp=None):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, input=inp)
    if r.returncode:
        raise SystemExit("git %s failed: %s" % (a, r.stderr))
    return r.stdout


cfg_all = json.load(open(os.path.join(HERE, "scenarios.json"), encoding="utf-8"))
for name, sc in cfg_all["scenarios"].items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    src, c2 = sc["repo"], sc["commit"]
    c1 = git(src, "rev-parse", c2 + "^").strip()
    ch = [l.split("\t") for l in git(src, "diff", "--name-status", "--no-renames", c1, c2).splitlines()]
    docs = [p for _, p in ch if DOC.search(p) and not p.startswith(".claude/")]
    code = [p for _, p in ch if not DOC.search(p) and not p.startswith(".claude/")]
    for variant in ("stale", "uptodate"):
        if variant == "uptodate" and name not in cfg_all.get("uptodate_variants", []):
            continue
        dst = os.path.join(WORK, "base", "%s-%s" % (name, variant))
        shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(dst)
        idx = os.path.join(WORK, "tmp.index")
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        subprocess.run(["git", "-C", src, "read-tree", c1], env=env, check=True)
        subprocess.run(["git", "-C", src, "checkout-index", "-a", "--prefix=" + dst + "/"], env=env, check=True)
        os.remove(idx)
        shutil.rmtree(dst + "/.claude", ignore_errors=True)
        ident = ["-c", "user.name=bench", "-c", "user.email=bench@example.invalid"]
        git(dst, "init", "-q", "-b", "main")
        git(dst, *ident, "add", "-f", "-A")  # -f: files tracked upstream but matched by .gitignore
        git(dst, *ident, "commit", "-q", "-m", "base")
        patch = git(src, "diff", "--binary", "--no-renames", c1, c2, "--", *(code + (docs if variant == "uptodate" else [])))
        subprocess.run(["git", "-C", dst, "apply", "--index", "-"], input=patch, text=True, check=True)
    truth = []
    for s, p in ch:
        if p in docs:
            a, d = git(src, "diff", "--numstat", c1, c2, "--", p).split()[:2]
            truth.append({"path": p, "status": s, "added": int(a), "deleted": int(d)})
    json.dump({"code_files": len(code), "truth_docs": truth, "config": sc["config"]},
              open(os.path.join(WORK, "base", name + ".truth.json"), "w"), indent=1, ensure_ascii=False)
    print(name, "code files", len(code), "human-edited docs", [t["path"] for t in truth])
