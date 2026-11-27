#!/bin/sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
MODE="spark"
if [ "${1:-}" = "--local" ]; then
  MODE="local"
  shift
elif [ "${1:-}" = "--spark" ]; then
  MODE="spark"
  shift
fi

SRC="${1:-$ROOT_DIR/mac/om/omega_browser.om}"
OUT="${2:-$ROOT_DIR/bin/omega-browser}"
mkdir -p "$(dirname "$OUT")"

if [ "$MODE" = "local" ]; then
  OMC="${LOCAL_OMC:-$HOME/.local/bin/omc}"
  MV_DIR="${OMEGA_MV_DIR:-$HOME/workspace/omega-mv}"
  WORK="/tmp/omega-browser-local-build"
  mkdir -p "$WORK"
  echo "[omega-browser] building native Apple Silicon ng via $OMC..."
  if [ ! -x "$WORK/ng" ]; then
    printf 'target a64macos\n' > "$WORK/ng.om"
    while read -r _ p; do
      [ -z "$p" ] && continue
      cat "$MV_DIR/$p" >> "$WORK/ng.om"
      printf '\n' >> "$WORK/ng.om"
    done < "$MV_DIR/seed/ng/ng.units"
    "$OMC" < "$WORK/ng.om" > "$WORK/ng"
    chmod +x "$WORK/ng"
    codesign --force --sign - "$WORK/ng"
  fi
  echo "[omega-browser] compiling pure seeded OM-2 locally via @ng a64 macho..."
  { printf '@ng front-ir\n'; cat "$SRC"; } | "$WORK/ng" > "$WORK/omega_browser.ir"
  { printf '@ng opt\n'; cat "$WORK/omega_browser.ir"; } | "$WORK/ng" > "$WORK/omega_browser.opt.ir"
  { printf '@ng a64 macho\n'; cat "$WORK/omega_browser.opt.ir"; } | "$WORK/ng" > "$OUT"
else
  SPARK="${SPARK:-spark}"
  REMOTE_DIR="${REMOTE_DIR:-/tmp/omega-browser-build}"
  echo "[omega-browser] syncing source to $SPARK:$REMOTE_DIR..."
  ssh "$SPARK" "mkdir -p '$REMOTE_DIR'"
  scp -q "$SRC" "$SPARK:$REMOTE_DIR/omega_browser.om"

  echo "[omega-browser] cross-compiling pure seeded OM-2 via Spark @ng a64 macho..."
  ssh "$SPARK" "set -eu
    cd '$REMOTE_DIR'
    if [ ! -x ./omc-pin ]; then
      git -C ~/git/omega-mv.git show main:seed/out/omc > ./omc-pin
      chmod +x ./omc-pin
    fi
    if [ ! -x ./ng ]; then
      git -C ~/git/omega-mv.git show main:seed/ng/ng.units > ./ng.units
      : > ./ng.om
      while read -r _ p; do
        [ -z \"\$p\" ] && continue
        git -C ~/git/omega-mv.git show \"main:\$p\" >> ./ng.om
        printf '\n' >> ./ng.om
      done < ./ng.units
      ./omc-pin < ./ng.om > ./ng
      chmod +x ./ng
    fi
    { printf '@ng front-ir\n'; cat ./omega_browser.om; } | ./ng > ./omega_browser.ir
    { printf '@ng opt\n'; cat ./omega_browser.ir; } | ./ng > ./omega_browser.opt.ir
    { printf '@ng a64 macho\n'; cat ./omega_browser.opt.ir; } | ./ng > ./omega-browser
    ls -lh ./omega-browser
  "
  scp -q "$SPARK:$REMOTE_DIR/omega-browser" "$OUT"
fi

chmod +x "$OUT"
codesign --force --sign - "$OUT"
file "$OUT"
ls -lh "$OUT"
shasum -a 256 "$OUT"
