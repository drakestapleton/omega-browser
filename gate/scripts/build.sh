#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# gate/scripts/build.sh -- Build pure seeded-OM-2 omega-webgate for Apple Silicon macOS (standalone
# @ng a64 macho + om/tls) and/or DGX Spark Linux AArch64 (omc + om/tls).
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OM_DIR="$ROOT_DIR/om"
BIN_DIR="$ROOT_DIR/bin"
TARGET="${1:-mac}"
OMEGA_MV_DIR="${OMEGA_MV_DIR:-$HOME/workspace/omega-mv}"
LOCAL_OMC="${LOCAL_OMC:-$HOME/.local/bin/omc}"
NG_DIR="/tmp/omega-browser-local-build"
NG_BIN="$NG_DIR/ng"

mkdir -p "$BIN_DIR"

ensure_ng() {
  if [ -x "$NG_BIN" ]; then
    return 0
  fi
  if [ ! -x "$LOCAL_OMC" ]; then
    echo "error: missing $LOCAL_OMC (needed to bootstrap @ng compiler)" >&2
    exit 1
  fi
  local units_file="$OMEGA_MV_DIR/seed/ng/ng.units"
  if [ ! -f "$units_file" ]; then
    echo "error: missing $units_file" >&2
    exit 1
  fi
  mkdir -p "$NG_DIR"
  echo "[omega-webgate] bootstrapping native Apple Silicon @ng via $LOCAL_OMC..."
  local tmp_ng_src="$NG_DIR/ng_src.om"
  printf 'target a64macos\n' > "$tmp_ng_src"
  while read -r _ rel; do
    [ -z "$rel" ] && continue
    cat "$OMEGA_MV_DIR/$rel" >> "$tmp_ng_src"
    printf '\n' >> "$tmp_ng_src"
  done < "$units_file"
  "$LOCAL_OMC" < "$tmp_ng_src" > "$NG_BIN.tmp"
  chmod +x "$NG_BIN.tmp"
  codesign --force --sign - "$NG_BIN.tmp" >/dev/null 2>&1 || true
  mv -f "$NG_BIN.tmp" "$NG_BIN"
  rm -f "$tmp_ng_src"
}

compile_ng_macho() {
  local src_file="$1"
  local out_bin="$2"
  local ident="$3"
  local ir_file="$NG_DIR/wg_ir.bin"
  local opt_file="$NG_DIR/wg_opt.bin"
  {
    printf '@ng front-ir\n'
    cat "$src_file"
  } | "$NG_BIN" > "$ir_file"
  {
    printf '@ng opt\n'
    cat "$ir_file"
  } | "$NG_BIN" > "$opt_file"
  {
    printf '@ng a64 macho\n'
    cat "$opt_file"
  } | "$NG_BIN" > "$out_bin.tmp"
  chmod +x "$out_bin.tmp"
  codesign --force --sign - -i "$ident" "$out_bin.tmp" >/dev/null
  mv -f "$out_bin.tmp" "$out_bin"
  rm -f "$ir_file" "$opt_file"
}

build_mac() {
  if [ ! -d "$OMEGA_MV_DIR/om/tls" ]; then
    echo "error: missing $OMEGA_MV_DIR/om/tls (required read-only pure-OM-2 TLS 1.3 units)" >&2
    exit 1
  fi
  ensure_ng
  echo "[omega-webgate] composing pure seeded OM-2 + om/tls for Apple Silicon Mach-O..."
  local itool_src="$NG_DIR/wg_itool.om"
  local gate_src="$NG_DIR/wg_mac.om"
  local itool_bin="$NG_DIR/omega-webgate-itool"
  local out_bin="$BIN_DIR/omega-webgate-mac"
  python3 "$ROOT_DIR/scripts/compose_mac_tls.py" itool "$OMEGA_MV_DIR" "$OM_DIR" > "$itool_src"
  python3 "$ROOT_DIR/scripts/compose_mac_tls.py" webgate "$OMEGA_MV_DIR" "$OM_DIR" > "$gate_src"

  compile_ng_macho "$itool_src" "$itool_bin" "dev.aien.omega-itool"
  compile_ng_macho "$gate_src" "$out_bin.unsigned" "dev.aien.omega-webgate"
  "$itool_bin" "$out_bin.unsigned"
  codesign --force --sign - -i "dev.aien.omega-webgate" "$out_bin.unsigned" >/dev/null
  mv -f "$out_bin.unsigned" "$out_bin"
  rm -f "$itool_src" "$gate_src" "$itool_bin"
  file "$out_bin"
  ls -lh "$out_bin"
  shasum -a 256 "$out_bin"
}

build_spark() {
  echo "[omega-webgate] building pure seeded OM-2 omega-webgate + om/tls on DGX Spark..."
  local tmp_prog
  tmp_prog="$(mktemp /tmp/omega-webgate-spark.XXXXXX.om)"
  cat \
    "$OM_DIR/pal_linux.om" \
    "$OM_DIR/state.om" \
    "$OM_DIR/ssrf.om" \
    "$OM_DIR/memo.om" \
    "$OM_DIR/distill.om" \
    "$OM_DIR/routes.om" \
    "$OM_DIR/tls_fetch.om" \
    "$OM_DIR/selftest.om" \
    "$OM_DIR/main_serve.om" > "$tmp_prog"
  scp -q -o ConnectTimeout=8 "$tmp_prog" spark:/tmp/omega_webgate_prog.om
  rm -f "$tmp_prog"
  ssh -o ConnectTimeout=8 spark 'mkdir -p ~/omega-webgate && mv /tmp/omega_webgate_prog.om ~/omega-webgate/prog.om && sh ~/canon/omega-mv/om/tls/build.sh ~/canon/omega-mv/seed/out/omc ~/omega-webgate/prog.om ~/omega-webgate/omega-webgate.tmp && chmod +x ~/omega-webgate/omega-webgate.tmp && mv -f ~/omega-webgate/omega-webgate.tmp ~/omega-webgate/omega-webgate && ls -lh ~/omega-webgate/omega-webgate && sha256sum ~/omega-webgate/omega-webgate'
}

case "$TARGET" in
  mac)
    build_mac
    ;;
  spark)
    build_spark
    ;;
  all)
    build_mac
    build_spark
    ;;
  *)
    echo "usage: $0 [mac|spark|all]" >&2
    exit 2
    ;;
esac
