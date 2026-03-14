#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
BIN_DIR="$HOME/.local/bin"

mkdir -p "$BIN_DIR"

ln -sfn "$PROJECT_DIR/BlahST/wsi" "$BIN_DIR/wsi"
ln -sfn "$PROJECT_DIR/BlahST/wsiml" "$BIN_DIR/wsiml"
ln -sfn "$PROJECT_DIR/BlahST/blooper" "$BIN_DIR/blooper"
ln -sfn "$PROJECT_DIR/config/blahst.cfg" "$BIN_DIR/blahst.cfg"
ln -sfn "$PROJECT_DIR/whisper.cpp/build/bin/whisper-cli" "$BIN_DIR/transcribe"
ln -sfn "$PROJECT_DIR/whisper.cpp/build/bin/whisper-server" "$BIN_DIR/whserver"

chmod +x "$PROJECT_DIR/BlahST/wsi" "$PROJECT_DIR/BlahST/wsiml" "$PROJECT_DIR/BlahST/blooper"
