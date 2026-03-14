from __future__ import annotations

import ast
import subprocess
from dataclasses import dataclass
from pathlib import Path


BASE_SCHEMA = "org.gnome.settings-daemon.plugins.media-keys"
BASE_PATH = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings"
PROJECT_DIR = Path(__file__).resolve().parents[1]


@dataclass
class Shortcut:
    name: str
    binding: str
    command: str


SHORTCUTS = [
    Shortcut(
        name="Dictation Popup",
        binding="<Control>F9",
        command=str(PROJECT_DIR / "scripts" / "start_dictation.sh"),
    ),
    Shortcut(
        name="Dictation Stop",
        binding="<Control>F10",
        command=str(PROJECT_DIR / "scripts" / "stop_dictation.sh"),
    ),
]


def gsettings_get(schema: str, key: str) -> str:
    return subprocess.check_output(["gsettings", "get", schema, key], text=True).strip()


def gsettings_set(schema: str, key: str, value: str) -> None:
    subprocess.check_call(["gsettings", "set", schema, key, value])


def path_schema(path: str) -> str:
    return f"{BASE_SCHEMA}.custom-keybinding:{path}"


def list_paths() -> list[str]:
    raw = gsettings_get(BASE_SCHEMA, "custom-keybindings")
    return list(ast.literal_eval(raw))


def shortcut_matches(path: str, shortcut: Shortcut) -> bool:
    schema = path_schema(path)
    try:
        command = ast.literal_eval(gsettings_get(schema, "command"))
        binding = ast.literal_eval(gsettings_get(schema, "binding"))
    except subprocess.CalledProcessError:
        return False
    return command == shortcut.command or binding == shortcut.binding


def apply_shortcut(path: str, shortcut: Shortcut) -> None:
    schema = path_schema(path)
    gsettings_set(schema, "name", repr(shortcut.name))
    gsettings_set(schema, "command", repr(shortcut.command))
    gsettings_set(schema, "binding", repr(shortcut.binding))


def next_path(existing: list[str]) -> str:
    index = 0
    used = set(existing)
    while True:
        candidate = f"{BASE_PATH}/custom{index}/"
        if candidate not in used:
            return candidate
        index += 1


def main() -> None:
    paths = list_paths()
    for shortcut in SHORTCUTS:
        matched_path = next(
            (path for path in paths if shortcut_matches(path, shortcut)), None
        )
        if matched_path is None:
            matched_path = next_path(paths)
            paths.append(matched_path)
        apply_shortcut(matched_path, shortcut)
    gsettings_set(BASE_SCHEMA, "custom-keybindings", repr(paths))


if __name__ == "__main__":
    main()
