#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# gate/scripts/build.sh -- Build pure seeded-OM-2 omega-webgate binaries for:
#   1) Native Apple Silicon macOS Mach-O (gate/bin/omega-webgate-mac) via ~/.local/bin/omc
#   2) DGX Spark Linux AArch64 ELF (~/omega-webgate/omega-webgate) with full om/tls TLS 1.3
#      and FIPS HMAC-SHA-256 self-integrity patch via pinned Spark omc (85b84c6d...)
set -eu

ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
OM_DIR="$ROOT/om"
BIN_DIR="$ROOT/bin"
OMEGA_MV="${OMEGA_MV:-$HOME/workspace/omega-mv}"
MAC_OMC="${MAC_OMC:-$HOME/.local/bin/omc}"
SPARK_HOST="${SPARK_HOST:-spark}"
SPARK_DIR="${SPARK_DIR:-omega-webgate}"
PIN_OMC_SHA="85b84c6de85083e4d9d2368015c1ddcab3d863aada922be0e63d774dddf23134"

mkdir -p "$BIN_DIR"

MODE="${1:-all}"

build_mac() {
  echo "==> Building native Apple Silicon Mach-O: $BIN_DIR/omega-webgate-mac"
  UNIT="$BIN_DIR/omega-webgate-mac.unit.om"
  {
    printf 'target a64macos\nom2\n'
    cat "$OMEGA_MV/om/tls/sha2.om"
    cat "$OM_DIR/state.om" "$OM_DIR/ssrf.om" "$OM_DIR/distill.om" \
        "$OM_DIR/memo.om" "$OM_DIR/routes.om" "$OM_DIR/selftest.om" \
        "$OM_DIR/main_mac.om"
  } > "$UNIT"
  "$MAC_OMC" < "$UNIT" > "$BIN_DIR/omega-webgate-mac.tmp"
  chmod +x "$BIN_DIR/omega-webgate-mac.tmp"
  codesign -s - -f "$BIN_DIR/omega-webgate-mac.tmp" >/dev/null 2>&1
  mv -f "$BIN_DIR/omega-webgate-mac.tmp" "$BIN_DIR/omega-webgate-mac"
  rm -f "$UNIT"
  ls -lh "$BIN_DIR/omega-webgate-mac"
  file "$BIN_DIR/omega-webgate-mac"
}

build_spark() {
  echo "==> Building DGX Spark Linux AArch64 ELF (pure OM-2 + om/tls TLS 1.3)"
  PROG="$BIN_DIR/omega-webgate-spark.prog.om"
  cat "$OM_DIR/state.om" "$OM_DIR/ssrf.om" "$OM_DIR/distill.om" \
      "$OM_DIR/memo.om" "$OM_DIR/routes.om" "$OM_DIR/selftest.om" \
      "$OM_DIR/tls_fetch.om" "$OM_DIR/main_spark.om" > "$PROG"

  ssh "$SPARK_HOST" "mkdir -p ~/$SPARK_DIR"
  scp -q "$PROG" "$SPARK_HOST:~/$SPARK_DIR/prog.om"
  rm -f "$PROG"

  ssh "$SPARK_HOST" "set -eu
    git -C ~/git/omega-mv.git show main:seed/out/omc > /tmp/omc-pin
    chmod +x /tmp/omc-pin
    got=\$(sha256sum /tmp/omc-pin | awk '{print \$1}')
    if [ \"\$got\" != \"$PIN_OMC_SHA\" ]; then
      echo \"OMC PIN MISMATCH: got=\$got want=$PIN_OMC_SHA\" >&2
      exit 2
    fi
    echo \"Spark pinned omc verified: \$got\"
    sh ~/canon/omega-mv/om/tls/build.sh /tmp/omc-pin ~/$SPARK_DIR/prog.om ~/$SPARK_DIR/omega-webgate.tmp
    chmod +x ~/$SPARK_DIR/omega-webgate.tmp
    mv -f ~/$SPARK_DIR/omega-webgate.tmp ~/$SPARK_DIR/omega-webgate
    ls -lh ~/$SPARK_DIR/omega-webgate
    file ~/$SPARK_DIR/omega-webgate
  "
}

case "$MODE" in
  mac)   build_mac ;;
  spark) build_spark ;;
  all)   build_mac; build_spark ;;
  *) echo "usage: $0 [mac|spark|all]" >&2; exit 2 ;;
esac
