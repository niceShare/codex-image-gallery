#!/bin/zsh
URL="http://127.0.0.1:4177"
if command -v curl >/dev/null 2>&1 && curl -fsS "$URL/api/config" >/dev/null 2>&1; then
  /usr/bin/open "$URL"
  exit 0
fi
cd "$(dirname "$0")" || exit 1
exec python3 server.py --open
