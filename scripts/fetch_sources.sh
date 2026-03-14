#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

WHISPER_CPP_REPO="https://github.com/ggml-org/whisper.cpp"
WHISPER_CPP_COMMIT="30c5194c9691e4e9a98b3dea9f19727397d3f46e"

BLAHST_REPO="https://github.com/QuantiusBenignus/BlahST"
BLAHST_COMMIT="b87786449e198493b1bc04dd83b8335e44e9ae6b"

clone_or_update() {
  local repo_url="$1"
  local commit="$2"
  local dest="$3"

  if [[ ! -d "$dest/.git" ]]; then
    rm -rf "$dest"
    git clone "$repo_url" "$dest"
  fi

  git -C "$dest" fetch --depth 1 origin "$commit"
  git -C "$dest" checkout --detach "$commit"
}

clone_or_update "$WHISPER_CPP_REPO" "$WHISPER_CPP_COMMIT" "$PROJECT_DIR/whisper.cpp"
clone_or_update "$BLAHST_REPO" "$BLAHST_COMMIT" "$PROJECT_DIR/BlahST"
