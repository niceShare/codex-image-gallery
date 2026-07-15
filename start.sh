#!/usr/bin/env sh
set -eu

URL="http://127.0.0.1:4177"
if command -v curl >/dev/null 2>&1 && curl -fsS "$URL/api/config" >/dev/null 2>&1; then
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$URL" >/dev/null 2>&1 || true
  else
    printf '%s\n' "Codex Image Gallery 已在运行：$URL"
  fi
  exit 0
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"
exec python3 server.py --open
