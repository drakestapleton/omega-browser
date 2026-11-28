#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# gate/scripts/start-webgate.sh -- Start pure seeded-OM-2 omega-webgate on 127.0.0.1:18771.
# Default: standalone native macOS omega-webgate-mac (pure-OM-2 om/tls TLS 1.3, zero Spark needed).
# Pass --spark [port] to explicitly offload to DGX Spark over a loopback SSH tunnel.
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MODE="local"
if [ "${1:-}" = "--spark" ]; then
  MODE="spark"
  shift
elif [ "${1:-}" = "--local" ]; then
  MODE="local"
  shift
fi

PORT="${1:-18771}"

if [ "$MODE" = "local" ]; then
  BIN="$ROOT_DIR/bin/omega-webgate-mac"
  if [ ! -x "$BIN" ]; then
    echo "==> Building standalone macOS omega-webgate-mac..."
    bash "$ROOT_DIR/scripts/build.sh" mac
  fi
  OLD_PIDS=$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$OLD_PIDS" ]; then
    echo "$OLD_PIDS" | xargs kill 2>/dev/null || true
    sleep 0.2
  fi
  echo "==> Starting standalone pure-OM-2 omega-webgate-mac on 127.0.0.1:$PORT"
  nohup "$BIN" serve "$PORT" >/tmp/omega-webgate-mac.log 2>&1 </dev/null &
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      break
    fi
    sleep 0.2
  done
  lsof -nP -iTCP:"$PORT" -sTCP:LISTEN
  cat /tmp/omega-webgate-mac.log
  echo "READY: standalone macOS pure-OM-2 TLS 1.3 airlock on 127.0.0.1:$PORT"
  exit 0
fi

SPARK_HOST="${SPARK_HOST:-spark}"
echo "==> Starting pure seeded-OM-2 omega-webgate on $SPARK_HOST (127.0.0.1:$PORT)"
ssh "$SPARK_HOST" "set -eu
  pkill -x omega-webgate 2>/dev/null || true
  sleep 0.2
  setsid -f /home/drakestapleton/omega-webgate/omega-webgate serve $PORT >/tmp/omega-webgate.log 2>&1 </dev/null
  sleep 0.4
  pgrep -a omega-webgate
  cat /tmp/omega-webgate.log
"

echo "==> Ensuring MacBook loopback tunnel 127.0.0.1:$PORT -> $SPARK_HOST:127.0.0.1:$PORT"
OLD_PIDS=$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)
if [ -n "$OLD_PIDS" ]; then
  echo "$OLD_PIDS" | xargs kill 2>/dev/null || true
  sleep 0.2
fi

ssh -fN \
  -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 \
  -o ServerAliveCountMax=3 \
  -L "127.0.0.1:${PORT}:127.0.0.1:${PORT}" \
  "$SPARK_HOST"

sleep 0.3
lsof -nP -iTCP:"$PORT" -sTCP:LISTEN
echo "READY: OMNET1 airlock listening on MacBook 127.0.0.1:$PORT -> Spark pure-OM-2 omega-webgate"
