"""Descobre docs defasados. Nenhuma chamada de modelo."""
import hashlib
import json

from . import config, git
from .globs import match_any, norm

SECTIONS = (
    ("edit", "DOCS A REVISAR:"),
    ("confirm", "REVISAR COM CONFIRMAÇÃO:"),
    ("manual", "REVISÃO MANUAL (diagrama):"),
    ("generate", "RODAR GERADOR:"),
)
CAP = 6


def _add(d, key, code):
    lst = d.setdefault(key, [])
    if code not in lst:
        lst.append(code)


def analyze(root, cfg, staged, branch=True):
    """branch=False: so staged/nao staged/novos, sem o diff base...HEAD (commits ja feitos)."""
    res = {"edit": [], "confirm": [], "manual": [], "generate": [], "unmapped": [],
           "hash": "", "maxDocsPerRun": cfg["maxDocsPerRun"]}
    changed = git.changed_files(root, cfg["baseBranch"], staged, branch)
    if not changed:
        return res
    config.add_packages(root, cfg, changed)
    cset = set(changed)
    docs_paths = {norm(d.split("#", 1)[0]) for m in cfg["mappings"] for d in m.get("docs", [])}
    doc_globs = ["**/" + config.REL] + cfg["appendOnly"] + cfg["reviewRequired"] + cfg["generated"] + cfg["text"] + cfg["manual"]
    code = [f for f in changed
            if not match_any(f, cfg["ignore"]) and f not in docs_paths and not match_any(f, doc_globs)]

    pend, mapped = {}, set()
    for f in code:
        for m in cfg["mappings"]:
            if not match_any(f, m.get("code", [])):
                continue
            mapped.add(f)
            for d in m.get("docs", []):
                d = norm(d)
                if d.split("#", 1)[0] not in cset:  # doc alterado no mesmo diff = em dia
                    _add(pend, d, f)

    gen = {}
    for d, files in pend.items():
        p = d.split("#", 1)[0]
        if match_any(p, cfg["generated"]):
            for f in files:
                _add(gen, p, f)
        elif match_any(p, cfg["manual"]):
            res["manual"].append({"doc": d, "code": files})
        elif match_any(p, cfg["reviewRequired"]):
            res["confirm"].append({"doc": d, "code": files})
        else:
            res["edit"].append({"doc": d, "code": files, "append": match_any(p, cfg["appendOnly"])})
    res["generate"] = [{"doc": p, "code": f} for p, f in gen.items()]
    res["unmapped"] = [f for f in code if f not in mapped]

    keys = [(k, e["doc"]) for k, _ in SECTIONS for e in res[k]]
    res["hash"] = hashlib.sha1(
        (json.dumps(sorted(changed)) + json.dumps(keys)).encode("utf-8")).hexdigest()[:12]
    return res


def pending(res):
    """Docs que justificam bloquear/avisar (diagrama manual so informa)."""
    return [e["doc"] for k in ("edit", "confirm", "generate") for e in res[k]]


def has_output(res):
    return bool(res["unmapped"] or any(res[k] for k, _ in SECTIONS))


def docs_msg(docs, cap=5):
    s = ", ".join(docs[:cap])
    return s + (" (+%d)" % (len(docs) - cap) if len(docs) > cap else "")


def _item(e):
    s = "- " + e["doc"] + (" (só acrescentar)" if e.get("append") else "")
    c = e.get("code") or []
    if c and e["doc"] not in c:
        s += "  <- " + ", ".join(c[:2]) + (" +%d" % (len(c) - 2) if len(c) > 2 else "")
    return s


def _section(title, items, cap):
    if not items:
        return []
    if len(items) > cap:
        items = items[: cap - 1] + ["- ... (mais %d omitidos)" % (len(items) - cap + 1)]
    return [title] + items


def format_text(res):
    lines = []
    for key, title in SECTIONS:
        entries = res[key]
        items = [("- " + e["doc"]) if key == "generate" else _item(e) for e in entries]
        lines += _section(title, items, CAP)
    lines += _section("SEM MAPEAMENTO:", ["- " + f for f in res["unmapped"]], 5)
    n = len(res["edit"])
    if n > res["maxDocsPerRun"]:
        lines.append("LIMITE: %d docs para editar > maxDocsPerRun (%d): listar e perguntar antes de continuar."
                     % (n, res["maxDocsPerRun"]))
    return "\n".join(lines)
