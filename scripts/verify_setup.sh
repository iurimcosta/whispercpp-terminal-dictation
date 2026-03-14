#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

printf '== Service ==\n'
systemctl --user is-enabled blahst-whisper-server.service
systemctl --user is-active blahst-whisper-server.service

printf '\n== Server ==\n'
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:58080

printf '\n== Hotkeys ==\n'
python3 "$PROJECT_DIR/scripts/configure_hotkeys.py"
gsettings get org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom2/ binding
gsettings get org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom3/ binding

printf '\n== Model ==\n'
test -f "$PROJECT_DIR/models/ggml-small.bin"
printf 'ok\n'
