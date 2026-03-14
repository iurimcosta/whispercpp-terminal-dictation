from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import fcntl
import tkinter as tk


STATE_DIR = Path.home() / ".local" / "state" / "blahst-dictation"
STATUS_FILE = STATE_DIR / "status.json"
SETTINGS_FILE = STATE_DIR / "settings.json"
LOCK_FILE = STATE_DIR / "popup.lock"
PROJECT_DIR = Path(__file__).resolve().parent
DICTATION = [sys.executable, str(PROJECT_DIR / "dictation.py")]

BG = "#11161c"
CARD_BG = "#1a222d"
BORDER = "#2a3746"
TEXT = "#f4f7fb"
MUTED = "#9ba9bb"
PRIMARY = "#2d8a60"
PRIMARY_HOVER = "#369c6d"
DANGER = "#b54a48"
DANGER_HOVER = "#c85d5a"
SECONDARY = "#27323f"
SECONDARY_HOVER = "#314051"
TOGGLE_ON_BG = "#173428"
TOGGLE_ON_TEXT = "#9be1bb"
TOGGLE_OFF_BG = "#222c37"


class DictationPopup:
    def __init__(self) -> None:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        self.lock_handle = LOCK_FILE.open("w", encoding="utf-8")
        try:
            fcntl.flock(self.lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit(0)

        self.root = tk.Tk()
        self.root.title("Dictation")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=BG)

        settings = self.read_settings()
        self.auto_stop = bool(settings.get("auto_stop", True))

        self.card = tk.Frame(
            self.root,
            bg=CARD_BG,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
            highlightthickness=1,
            bd=0,
        )
        self.card.pack(fill="both", expand=True, padx=10, pady=10)

        self.status_label = tk.Label(
            self.card,
            text="Ready to record",
            fg=TEXT,
            bg=CARD_BG,
            font=("Sans", 12, "bold"),
            padx=18,
            pady=16,
        )
        self.status_label.pack(fill="x")

        self.controls = tk.Frame(self.card, bg=CARD_BG, padx=16, pady=0)
        self.controls.pack(fill="x")

        self.toggle_button = tk.Button(
            self.controls,
            text="Start",
            command=self.on_toggle,
            relief="flat",
            bd=0,
            bg=PRIMARY,
            fg=TEXT,
            activebackground=PRIMARY_HOVER,
            activeforeground=TEXT,
            font=("Sans", 10, "bold"),
            padx=16,
            pady=10,
            cursor="hand2",
            width=14,
        )
        self.toggle_button.pack(side="left", fill="x", expand=True)

        self.close_button = tk.Button(
            self.controls,
            text="Close",
            command=self.on_close,
            relief="flat",
            bd=0,
            bg=SECONDARY,
            fg=MUTED,
            activebackground=SECONDARY_HOVER,
            activeforeground=TEXT,
            font=("Sans", 10),
            padx=14,
            pady=10,
            cursor="hand2",
            width=10,
        )
        self.close_button.pack(side="left", padx=(8, 0))

        self.footer = tk.Frame(self.card, bg=CARD_BG, padx=16, pady=14)
        self.footer.pack(fill="x")

        self.auto_stop_label = tk.Label(
            self.footer,
            text="Auto stop",
            fg=MUTED,
            bg=CARD_BG,
            font=("Sans", 9),
        )
        self.auto_stop_label.pack(side="left")

        self.auto_stop_button = tk.Button(
            self.footer,
            text="",
            command=self.toggle_auto_stop,
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            font=("Sans", 9, "bold"),
            cursor="hand2",
            width=5,
        )
        self.auto_stop_button.pack(side="right")
        self.update_auto_stop_button()

        self.root.bind("<Escape>", lambda _: self.on_close())
        self.root.after(10, self.position_window)
        self.root.after(120, self.poll_status)

    def position_window(self) -> None:
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        screen_width = self.root.winfo_screenwidth()
        x_pos = (screen_width - width) // 2
        y_pos = 24
        self.root.geometry(f"{width}x{height}+{x_pos}+{y_pos}")

    def read_status(self) -> dict[str, object]:
        default = {
            "state": "ready",
            "message": "Ready to record",
            "auto_close": False,
        }
        if not STATUS_FILE.exists():
            return default
        try:
            return json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return default

    def read_settings(self) -> dict[str, object]:
        if not SETTINGS_FILE.exists():
            return {"auto_stop": True}
        try:
            return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {"auto_stop": True}

    def write_settings(self) -> None:
        SETTINGS_FILE.write_text(
            json.dumps({"auto_stop": self.auto_stop}),
            encoding="utf-8",
        )

    def set_ready(self) -> None:
        STATUS_FILE.write_text(
            json.dumps(
                {
                    "state": "ready",
                    "message": "Ready to record",
                    "auto_close": False,
                    "updated_at": time.time(),
                }
            ),
            encoding="utf-8",
        )

    def toggle_auto_stop(self) -> None:
        self.auto_stop = not self.auto_stop
        self.write_settings()
        self.update_auto_stop_button()

    def update_auto_stop_button(self, *, enabled: bool = True) -> None:
        if self.auto_stop:
            self.auto_stop_button.configure(
                text="ON",
                bg=TOGGLE_ON_BG,
                fg=TOGGLE_ON_TEXT,
                activebackground=TOGGLE_ON_BG,
                activeforeground=TOGGLE_ON_TEXT,
                state="normal" if enabled else "disabled",
            )
        else:
            self.auto_stop_button.configure(
                text="OFF",
                bg=TOGGLE_OFF_BG,
                fg=MUTED,
                activebackground=TOGGLE_OFF_BG,
                activeforeground=TEXT,
                state="normal" if enabled else "disabled",
            )

    def on_toggle(self) -> None:
        status = self.read_status()
        state = str(status.get("state", "ready"))
        if state == "recording":
            subprocess.Popen(
                DICTATION + ["stop"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return

        subprocess.Popen(
            DICTATION
            + [
                "start",
                *(["--manual-stop-only"] if not self.auto_stop else []),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def on_close(self) -> None:
        status = self.read_status()
        if str(status.get("state", "ready")) == "recording":
            subprocess.Popen(
                DICTATION + ["cancel"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        self.root.destroy()

    def apply_status(self, state: str, message: str) -> None:
        self.status_label.configure(text=message)

        if state == "recording":
            self.toggle_button.configure(
                text="Stop",
                state="normal",
                bg=DANGER,
                fg=TEXT,
                activebackground=DANGER_HOVER,
                activeforeground=TEXT,
            )
            self.update_auto_stop_button(enabled=False)
            return

        if state == "processing":
            self.toggle_button.configure(
                text="Wait",
                state="disabled",
                bg=SECONDARY,
                fg=MUTED,
                activebackground=SECONDARY,
                activeforeground=MUTED,
            )
            self.update_auto_stop_button(enabled=False)
            return

        self.toggle_button.configure(
            text="Start",
            state="normal",
            bg=PRIMARY,
            fg=TEXT,
            activebackground=PRIMARY_HOVER,
            activeforeground=TEXT,
        )
        self.update_auto_stop_button(enabled=True)

    def poll_status(self) -> None:
        status = self.read_status()
        state = str(status.get("state", "ready"))
        message = str(status.get("message", "Ready to record"))
        auto_close = bool(status.get("auto_close", False))
        self.apply_status(state, message)
        if auto_close and state in {"done", "cancelled"}:
            self.root.after(650, self.root.destroy)
            return
        self.root.after(150, self.poll_status)

    def run(self) -> None:
        self.write_settings()
        self.set_ready()
        self.root.mainloop()


if __name__ == "__main__":
    DictationPopup().run()
