from __future__ import annotations

import json
from pathlib import Path


CONFIG_PATH = Path.home() / ".config" / "opencode" / "opencode.json"


def main() -> None:
    if not CONFIG_PATH.exists():
        print(f"Skipping OpenCode config patch; file not found: {CONFIG_PATH}")
        return
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    experimental = config.setdefault("experimental", {})
    experimental["disable_paste_summary"] = True
    CONFIG_PATH.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
