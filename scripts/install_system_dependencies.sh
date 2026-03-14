#!/usr/bin/env bash

set -euo pipefail

sudo apt-get update
sudo apt-get install -y \
  alsa-utils \
  curl \
  git \
  python3 \
  python3-tk \
  xsel \
  xdotool \
  x11-utils \
  cmake \
  build-essential \
  pkg-config \
  nvidia-cuda-toolkit
