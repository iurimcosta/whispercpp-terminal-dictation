#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

bash "$PROJECT_DIR/scripts/install_system_dependencies.sh"
bash "$PROJECT_DIR/scripts/fetch_sources.sh"
bash "$PROJECT_DIR/scripts/download_model.sh"
bash "$PROJECT_DIR/scripts/build_whispercpp.sh"
bash "$PROJECT_DIR/scripts/install_user_links.sh"
bash "$PROJECT_DIR/scripts/install_service.sh"
python3 "$PROJECT_DIR/scripts/configure_hotkeys.py"
python3 "$PROJECT_DIR/scripts/configure_opencode.py"
bash "$PROJECT_DIR/scripts/verify_setup.sh"

printf '\nSetup complete. Use Ctrl+F9 to open the popup.\n'
