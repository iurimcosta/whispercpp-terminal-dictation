#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
WHISPER_DIR="$PROJECT_DIR/whisper.cpp"

if [[ ! -x "$WHISPER_DIR/models/download-ggml-model.sh" ]]; then
  printf 'whisper.cpp sources not found. Run scripts/fetch_sources.sh first.\n' >&2
  exit 1
fi

mkdir -p "$PROJECT_DIR/models"
bash "$WHISPER_DIR/models/download-ggml-model.sh" small "$PROJECT_DIR/models"
