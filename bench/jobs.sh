#!/bin/sh
# Prints the job list (scenario variant arm rep) used for the published numbers; pipe it to xargs:
#   ./jobs.sh | xargs -P 4 -L 1 ./run_one.sh
cd "$(dirname "$0")" || exit 1
python3 - <<'PY'
import json
c = json.load(open("scenarios.json"))
names, up = list(c["scenarios"]), c.get("uptodate_variants", [])
for rep in (1, 2, 3):
    for s in names:
        for a in ("plugin", "baseline"):
            print(s, "stale", a, rep)
for rep in (1, 2):
    for s in up:
        for a in ("plugin", "baseline"):
            print(s, "uptodate", a, rep)
for rep in (1, 2, 3):
    for a in ("idle-plugin", "idle-baseline"):
        print(names[0], "stale", a, rep)
PY
