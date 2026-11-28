#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# mac/scripts/install-app.sh -- Package /Applications/Omega Browser.app (ad-hoc signed,
# zero Apple notarization fees) + ~/Library/LaunchAgents/dev.aien.omega-webgate.plist
# auto-starting the standalone pure-OM-2 TLS 1.3 airlock on 127.0.0.1:18771.
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
APP_DIR="${APP_DIR:-/Applications/Omega Browser.app}"
PORT="${OMEGA_WEBGATE_PORT:-18771}"
PLIST="$HOME/Library/LaunchAgents/dev.aien.omega-webgate.plist"
BROWSER_BIN="$ROOT_DIR/bin/omega-browser"
GATE_BIN="$ROOT_DIR/gate/bin/omega-webgate-mac"

if [ ! -x "$BROWSER_BIN" ]; then
  sh "$ROOT_DIR/mac/scripts/build.sh" --local
fi
if [ ! -x "$GATE_BIN" ]; then
  bash "$ROOT_DIR/gate/scripts/build.sh" mac
fi

STAGE="$(mktemp -d "${TMPDIR:-/tmp}/omega-browser-app.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT
BUNDLE="$STAGE/Omega Browser.app"
mkdir -p "$BUNDLE/Contents/MacOS" "$BUNDLE/Contents/Resources"

cp "$BROWSER_BIN" "$BUNDLE/Contents/MacOS/omega-browser"
cp "$GATE_BIN" "$BUNDLE/Contents/MacOS/omega-webgate-mac"
chmod +x "$BUNDLE/Contents/MacOS/omega-browser" "$BUNDLE/Contents/MacOS/omega-webgate-mac"
python3 "$ROOT_DIR/mac/scripts/make_icns.py" "$BUNDLE/Contents/Resources/AppIcon.icns"

cat > "$BUNDLE/Contents/MacOS/launcher" <<'EOF'
#!/bin/sh
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PORT="${OMEGA_WEBGATE_PORT:-18771}"
if ! /usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  nohup "$HERE/omega-webgate-mac" serve "$PORT" >/tmp/omega-webgate-mac.log 2>&1 </dev/null &
  for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
    if /usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      break
    fi
    sleep 0.2
  done
fi
export OMEGA_WEBGATE_PORT="$PORT"
exec "$HERE/omega-browser"
EOF
chmod +x "$BUNDLE/Contents/MacOS/launcher"

cat > "$BUNDLE/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>Omega Browser</string>
  <key>CFBundleExecutable</key>
  <string>launcher</string>
  <key>CFBundleIconFile</key>
  <string>AppIcon</string>
  <key>CFBundleIdentifier</key>
  <string>dev.aien.omega-browser</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>Omega Browser</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>0.2.0</string>
  <key>CFBundleVersion</key>
  <string>2</string>
  <key>LSMinimumSystemVersion</key>
  <string>13.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>NSPrincipalClass</key>
  <string>NSApplication</string>
</dict>
</plist>
EOF

codesign --force --sign - -i dev.aien.omega-browser "$BUNDLE/Contents/MacOS/omega-browser" >/dev/null
# Preserve FIPS HMAC-SHA-256 Mach-O integrity boundary on omega-webgate-mac (already ad-hoc signed after itool)
codesign --verify "$BUNDLE/Contents/MacOS/omega-webgate-mac"
codesign --verify "$BUNDLE/Contents/MacOS/omega-browser"

# Atomic install into /Applications/Omega Browser.app
OLD_APP="${APP_DIR}.old.$$"
if [ -e "$APP_DIR" ]; then
  mv "$APP_DIR" "$OLD_APP"
fi
mv "$BUNDLE" "$APP_DIR"
rm -rf "$OLD_APP"

# Install & bootstrap LaunchAgent for standalone omega-webgate-mac on 127.0.0.1:18771
mkdir -p "$HOME/Library/LaunchAgents"
UID_NUM="$(id -u)"
launchctl bootout "gui/$UID_NUM/dev.aien.omega-webgate" 2>/dev/null || true
OLD_PIDS=$(/usr/sbin/lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)
if [ -n "$OLD_PIDS" ]; then
  echo "$OLD_PIDS" | xargs kill 2>/dev/null || true
  sleep 0.2
fi

cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>dev.aien.omega-webgate</string>
  <key>ProgramArguments</key>
  <array>
    <string>${APP_DIR}/Contents/MacOS/omega-webgate-mac</string>
    <string>serve</string>
    <string>${PORT}</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/tmp/omega-webgate-mac.log</string>
  <key>StandardErrorPath</key>
  <string>/tmp/omega-webgate-mac.log</string>
</dict>
</plist>
EOF

launchctl bootstrap "gui/$UID_NUM" "$PLIST"
for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  if /usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    break
  fi
  sleep 0.2
done

echo "=== INSTALLED /Applications/Omega Browser.app ==="
ls -la "$APP_DIR/Contents/MacOS/"
echo "=== LAUNCHAGENT LISTENING ON 127.0.0.1:$PORT ==="
/usr/sbin/lsof -nP -iTCP:"$PORT" -sTCP:LISTEN
cat /tmp/omega-webgate-mac.log
echo "INSTALL_APP_OK=1"
