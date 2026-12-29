#!/bin/sh
set -eu
cd ..
mkdir -p Probe.app/Contents/MacOS
cp native-probe Probe.app/Contents/MacOS/Probe
cat >Probe.app/Contents/Info.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>Probe</string>
<key>CFBundleIdentifier</key><string>dev.redband.fixture</string>
<key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST
codesign --force -s - Probe.app
: >stdout
: >stderr
open -n -g --stdout "$PWD/stdout" --stderr "$PWD/stderr" Probe.app --args credential
for tick in 1 2 3 4 5 6 7 8 9 10; do
    if grep -q "Synthetic credential retrieved and removed" stdout; then break; fi
    sleep 1
done
cat stdout stderr
grep -q "Synthetic credential retrieved and removed" stdout
