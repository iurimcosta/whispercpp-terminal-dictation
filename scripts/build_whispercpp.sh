#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
WHISPER_DIR="$PROJECT_DIR/whisper.cpp"

rm -rf "$WHISPER_DIR/build"

cmake -S "$WHISPER_DIR" -B "$WHISPER_DIR/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_CUDA=1 \
  -DWHISPER_BUILD_SERVER=ON \
  -DWHISPER_BUILD_EXAMPLES=ON \
  -DWHISPER_CURL=OFF \
  -DWHISPER_FFMPEG=OFF

cmake --build "$WHISPER_DIR/build" -j --config Release
