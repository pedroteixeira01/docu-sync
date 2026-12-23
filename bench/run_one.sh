#!/bin/bash
# usage: run_one.sh <scenario> <stale|uptodate> <plugin|baseline|idle-plugin|idle-baseline> <rep>
# Copies work/base/<scenario>-<variant> to work/runs/<...> and runs Claude Code headless on it.
# Do NOT add Read/Grep/Glob to --allowedTools: it makes shell `grep` with `\|` silently return nothing.
HERE=$(cd "$(dirname "$0")" && pwd); PLUGIN=$(cd "$HERE/.." && pwd); W=${BENCH_WORK:-$HERE/work}
scn=$1; var=$2; arm=$3; rep=$4
run=$W/runs/$scn-$var-$arm-$rep; rm -rf "$run"; mkdir -p "$run"
cp -a "$W/base/$scn-$var" "$run/repo" || exit 1
cd "$run/repo"
FLAGS=(--model "${BENCH_MODEL:-sonnet}" --setting-sources project --strict-mcp-config --max-budget-usd 2.5 --no-session-persistence
  --allowedTools "Edit,Write,Bash(git diff:*),Bash(git status:*),Bash(git log:*),Bash(git show:*),Bash(ls:*),Bash(cat:*),Bash(wc:*),Bash(head:*),Bash(find:*),Bash(grep:*),Bash(rg:*),Bash(sed -n:*),Bash(sh:*)"
  --output-format stream-json --verbose)
case $arm in
 plugin)
  mkdir -p .claude; python3 -c "import json;json.dump(json.load(open('$W/base/$scn.truth.json'))['config'],open('.claude/docs-map.json','w'))"
  P="/docu-sync:update"; FLAGS+=(--plugin-dir "$PLUGIN");;
 baseline)
  P="My working tree has uncommitted changes (see git diff HEAD). Update the project documentation (docs/ and any text diagrams) so it reflects those changes. Edit only docs that are actually affected, with minimal edits. Do not modify code and do not run formatters, linters or tests.";;
 idle-plugin) P="Reply with the single word: ok"; FLAGS+=(--plugin-dir "$PLUGIN");;
 idle-baseline) P="Reply with the single word: ok";;
esac
timeout 900 claude -p "$P" "${FLAGS[@]}" < /dev/null > "$run/out.jsonl" 2> "$run/err.txt"
echo "exit=$?" > "$run/exit.txt"
