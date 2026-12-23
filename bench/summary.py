#!/usr/bin/env python3
"""Aggregate work/results.json (written by report.py): mean cost/turns/time per scenario and arm."""
import collections, json, os, statistics as st
W = os.environ.get("BENCH_WORK", os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"))
g = collections.defaultdict(list)
for r in json.load(open(W + "/results.json")):
    g[(r["scn"], r["var"], r["arm"])].append(r)
print("%-22s%-14s%2s %7s %6s %5s %6s  recall" % ("scenario", "arm", "n", "cost", "turns", "sec", "out"))
for k in sorted(g):
    v = g[k]
    print("%-22s%-14s%2d %7.3f %6.1f %5.0f %6.0f  %s" % (k[0] + "-" + k[1], k[2], len(v), st.mean(x["cost"] for x in v),
          st.mean(x["turns"] for x in v), st.mean(x["sec"] for x in v), st.mean(x["out"] for x in v),
          ",".join(x.get("recall", "") for x in v)))
