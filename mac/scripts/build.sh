#!/bin/sh
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
SPARK="${SPARK:-spark}"
REMOTE_DIR="${REMOTE_DIR:-/tmp/omega-browser-build}"
SRC="${1:-$ROOT_DIR/mac/om/omega_browser.om}"
OUT="${2:-$ROOT_DIR/bin/omega-browser}"

mkdir -p "$(dirname "$OUT")"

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
chmod +x "$OUT"
codesign --force --sign - "$OUT"
file "$OUT"
ls -lh "$OUT"
shasum -a 256 "$OUT"
