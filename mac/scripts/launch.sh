#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
BIN="$ROOT_DIR/bin/omega-browser"
GATE="$ROOT_DIR/gate/bin/omega-webgate-mac"
PORT="${OMEGA_WEBGATE_PORT:-18771}"

if [ ! -x "$BIN" ]; then
  echo "[omega-browser] binary missing; building locally..."
  sh "$ROOT_DIR/mac/scripts/build.sh" --local
fi

if ! /usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  if [ -x "$GATE" ]; then
    echo "[omega-browser] auto-starting standalone pure-OM-2 omega-webgate-mac on 127.0.0.1:$PORT..."
    nohup "$GATE" serve "$PORT" >/tmp/omega-webgate-mac.log 2>&1 </dev/null &
    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
      if /usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
        break
      fi
      sleep 0.2
    done
  else
    echo "[omega-browser] note: 127.0.0.1:$PORT (omega-webgate) is not listening yet."
  fi
fi

export OMEGA_WEBGATE_PORT="$PORT"
exec "$BIN"
