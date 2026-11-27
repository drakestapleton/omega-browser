#!/bin/sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
BIN="$ROOT_DIR/bin/omega-browser"

if [ ! -x "$BIN" ]; then
  echo "[omega-browser] binary missing; building first..."
  sh "$ROOT_DIR/mac/scripts/build.sh"
fi

if ! lsof -iTCP:18770 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "[omega-browser] note: 127.0.0.1:18770 (omega-webgate) is not listening yet; browser will show airlock-offline notice until started."
fi

exec "$BIN"
