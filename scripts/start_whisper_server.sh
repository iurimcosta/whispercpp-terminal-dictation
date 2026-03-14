#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
SERVER="$PROJECT_DIR/whisper.cpp/build/bin/whisper-server"
MODEL="$PROJECT_DIR/models/ggml-small.bin"

exec "$SERVER" \
  --host 127.0.0.1 \
  --port 58080 \
  --threads 8 \
  --model "$MODEL"
