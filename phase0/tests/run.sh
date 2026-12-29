#!/bin/sh
# Run in a disposable project directory created for the probe.
set -eu
t=$(CDPATH='' cd "$(dirname "$0")" && pwd)
case "${1:-}" in
    new)
        python3 "$t/fixture.py"
        node "$t/fade.mjs"
        python3 "$t/media.py"
        ;;
    reopen) test -f overlay.json ;;
    *) echo "Expected new or reopen" >&2; exit 2 ;;
esac
python3 "$t/inspect_cut.py"
python3 "$t/recovery.py"
python3 "$t/shot.py" "$1"
sh "$t/proxy.sh"
python3 "$t/verify.py"
python3 "$t/https.py"
case "$(uname)" in
    Darwin) sh "$t/keychain.sh" ;;
    Linux) printf synthetic-phase-zero | ../native-probe credential ;;
esac
