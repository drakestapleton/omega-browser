#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# gate/scripts/start-webgate.sh -- Start pure seeded-OM-2 omega-webgate daemon on DGX Spark
# (127.0.0.1:18770) via setsid -f and establish a local loopback SSH tunnel on MacBook
# 127.0.0.1:18770 -> Spark 127.0.0.1:18770 for omega-browser.
set -eu

SPARK_HOST="${SPARK_HOST:-spark}"
PORT="${1:-18770}"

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
# Kill any stale tunnel specifically bound to this local port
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
