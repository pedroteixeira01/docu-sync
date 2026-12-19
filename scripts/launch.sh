#!/bin/sh
# Usage: sh launch.sh <script.py> [args...]
# Tries the configured python_command (if any), then python3, python and py -3.
# Exists because ${user_config.*} in a hook command fails ("option isn't set") when the dev never configured it.
d="$(cd "$(dirname "$0")" && pwd)"
s="$1"
shift
for py in "${CLAUDE_PLUGIN_OPTION_PYTHON_COMMAND:-}" python3 python "py -3"; do
  [ -n "$py" ] || continue
  if $py -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec $py "$d/$s" "$@"
  fi
done
echo "docu-sync: Python 3.9+ not found (set python_command); skipped." >&2
exit 0
