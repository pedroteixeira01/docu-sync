#!/bin/sh
# Uso: sh launch.sh <script.py> [args...]
# Tenta o python_command configurado (se houver), depois python3, python e py -3.
# Existe porque ${user_config.*} no command do hook falha ("option isn't set") quando o dev nunca configurou.
d="$(cd "$(dirname "$0")" && pwd)"
s="$1"
shift
for py in "${CLAUDE_PLUGIN_OPTION_PYTHON_COMMAND:-}" python3 python "py -3"; do
  [ -n "$py" ] || continue
  if $py -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec $py "$d/$s" "$@"
  fi
done
echo "docu-sync: Python 3.9+ nao encontrado (configure python_command); ignorado." >&2
exit 0
