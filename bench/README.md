# bench

Cost benchmark behind the numbers in the main README ("Measuring cost"): `/docu-sync:update` versus a plain prompt,
on real commits of your own repos, with the docs the human edited in the commit as ground truth.

1. `cp scenarios.example.json scenarios.json` and list local repos, a commit that changed code **and** docs, and the
   `docs-map.json` config to use for the plugin arm (`scenarios.json` is gitignored: it names your projects).
2. `python3 build.py` builds `work/base/<scenario>-stale` (code changes applied uncommitted, docs at the parent
   commit) and `-uptodate` for the scenarios listed in `uptodate_variants`.
3. `./jobs.sh | xargs -P 4 -L 1 ./run_one.sh` runs plugin vs baseline (3 reps stale, 2 reps up to date, 3 idle).
   Needs the `claude` CLI logged in; spends real money (about US$5 for the full list on Sonnet).
4. `python3 report.py && python3 summary.py` for cost, turns, time and recall against the human-edited docs.

`results-2026-12-23.json` holds the published run data (costs and token counts only). Env vars: `BENCH_WORK`
(output dir), `BENCH_MODEL` (default `sonnet`).

Pitfall: never put `Read`, `Grep` or `Glob` in `--allowedTools` of `claude -p`; shell `grep` with `\|` then returns
nothing silently, which reads as "no impact" and skews both arms.
