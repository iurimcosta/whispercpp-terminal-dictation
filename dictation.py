from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time
import wave
from collections import deque
from pathlib import Path


STATE_DIR = Path.home() / ".local" / "state" / "blahst-dictation"
PID_FILE = STATE_DIR / "worker.pid"
STATUS_FILE = STATE_DIR / "status.json"
SETTINGS_FILE = STATE_DIR / "settings.json"
LOG_FILE = STATE_DIR / "last-run.log"
TRANSCRIPT_FILE = STATE_DIR / "last-transcript.txt"
AUDIO_FILE = Path("/dev/shm/blahst-dictation.wav")

SERVER_URL = "http://127.0.0.1:58080/inference"
SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2
FRAME_MS = 100
FRAME_BYTES = SAMPLE_RATE * SAMPLE_WIDTH * FRAME_MS // 1000
RMS_THRESHOLD = 0.008
MIN_SPEECH_FRAMES = 3
SILENCE_FRAMES = 12
PREROLL_FRAMES = 4
AUTO_MAX_RECORD_SECONDS = 60
MANUAL_MAX_RECORD_SECONDS = 1800
MIN_TRANSCRIBE_SECONDS = 0.35
TERMINAL_CLASSES = {
    "Tilix",
    "tilix",
    "Gnome-terminal",
    "gnome-terminal-server",
    "org.gnome.Console",
    "Alacritty",
    "kitty",
    "XTerm",
    "Konsole",
    "WezTerm",
}

STOP_REQUESTED = False
CANCEL_REQUESTED = False


def ensure_state_dir() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)


def log(message: str) -> None:
    ensure_state_dir()
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(f"{time.strftime('%F %T')} {message}\n")


def set_status(state: str, message: str, *, auto_close: bool = False) -> None:
    ensure_state_dir()
    payload = {
        "state": state,
        "message": message,
        "auto_close": auto_close,
        "updated_at": time.time(),
    }
    STATUS_FILE.write_text(json.dumps(payload), encoding="utf-8")


def read_settings() -> dict[str, object]:
    ensure_state_dir()
    if not SETTINGS_FILE.exists():
        return {"auto_stop": True}
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"auto_stop": True}
    return {"auto_stop": bool(data.get("auto_stop", True))}


def write_settings(auto_stop: bool) -> None:
    ensure_state_dir()
    SETTINGS_FILE.write_text(json.dumps({"auto_stop": auto_stop}), encoding="utf-8")


def run_command(
    command: list[str], *, check: bool = False
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=check)


def get_active_window_id() -> str:
    result = run_command(["xdotool", "getactivewindow"])
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()

    result = run_command(["xprop", "-root", "_NET_ACTIVE_WINDOW"])
    if result.returncode == 0 and result.stdout.strip():
        value = result.stdout.strip().split()[-1]
        if value != "0x0":
            return value
    return ""


def get_window_class(window_id: str) -> str:
    if not window_id:
        return ""

    result = run_command(["xdotool", "getwindowclassname", window_id])
    if result.returncode == 0 and result.stdout.strip():
        return result.stdout.strip()

    result = run_command(["xprop", "-id", window_id, "WM_CLASS"])
    if result.returncode == 0 and result.stdout.strip() and '"' in result.stdout:
        return result.stdout.split('"')[-2]
    return ""


def set_clipboard(text: str) -> None:
    process = subprocess.Popen(["xsel", "-ib"], stdin=subprocess.PIPE)
    assert process.stdin is not None
    process.stdin.write(text.encode("utf-8"))
    process.stdin.close()
    process.wait(timeout=2)


def notify(title: str, body: str) -> None:
    subprocess.run(
        ["notify-send", title, body],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def rms_of_pcm16(data: bytes) -> float:
    if not data:
        return 0.0
    count = len(data) // 2
    total = 0.0
    for index in range(0, count * 2, 2):
        sample = int.from_bytes(
            data[index : index + 2], byteorder="little", signed=True
        )
        value = sample / 32768.0
        total += value * value
    return math.sqrt(total / count) if count else 0.0


def write_wav(frames: list[bytes]) -> None:
    with wave.open(str(AUDIO_FILE), "wb") as handle:
        handle.setnchannels(CHANNELS)
        handle.setsampwidth(SAMPLE_WIDTH)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(b"".join(frames))


def transcribe() -> str:
    command = [
        "curl",
        "-S",
        "-s",
        SERVER_URL,
        "-H",
        "Content-Type: multipart/form-data",
        "-F",
        f"file=@{AUDIO_FILE}",
        "-F",
        "language=pt",
        "-F",
        "temperature=0.0",
        "-F",
        "temperature_inc=0.2",
        "-F",
        "response_format=text",
    ]
    result = run_command(command)
    return result.stdout.strip()


def activate_and_paste(window_id: str, window_class: str) -> None:
    if window_id:
        run_command(["xdotool", "windowactivate", "--sync", window_id])

    if window_class in TERMINAL_CLASSES:
        log("paste_mode=terminal")
        run_command(["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"])
        return

    log("paste_mode=fallback-terminal-then-default")
    run_command(["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"])
    time.sleep(0.1)
    run_command(["xdotool", "key", "--clearmodifiers", "ctrl+v"])


def mark_stop_requested(_: int, __) -> None:
    global STOP_REQUESTED
    STOP_REQUESTED = True


def mark_cancel_requested(_: int, __) -> None:
    global CANCEL_REQUESTED
    CANCEL_REQUESTED = True


def worker(manual_stop_only: bool) -> int:
    global STOP_REQUESTED, CANCEL_REQUESTED

    STOP_REQUESTED = False
    CANCEL_REQUESTED = False
    ensure_state_dir()
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    LOG_FILE.write_text("", encoding="utf-8")
    TRANSCRIPT_FILE.write_text("", encoding="utf-8")
    set_status("recording", "Recording...")
    signal.signal(signal.SIGTERM, mark_stop_requested)
    signal.signal(signal.SIGINT, mark_stop_requested)
    signal.signal(signal.SIGUSR1, mark_stop_requested)
    signal.signal(signal.SIGUSR2, mark_cancel_requested)

    window_id = get_active_window_id()
    window_class = get_window_class(window_id)
    log(f"start window_id={window_id or 'none'} class={window_class or 'unknown'}")

    recorder = subprocess.Popen(
        [
            "arecord",
            "-q",
            "-D",
            "default",
            "-f",
            "S16_LE",
            "-c",
            "1",
            "-r",
            str(SAMPLE_RATE),
            "-t",
            "raw",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )

    preroll: deque[bytes] = deque(maxlen=PREROLL_FRAMES)
    frames: list[bytes] = []
    speech_frames = 0
    silence_frames = 0
    speech_started = False
    max_rms = 0.0
    started_at = time.monotonic()
    max_record_seconds = (
        MANUAL_MAX_RECORD_SECONDS if manual_stop_only else AUTO_MAX_RECORD_SECONDS
    )
    log(
        f"mode={'manual' if manual_stop_only else 'auto'} max_record_seconds={max_record_seconds}"
    )

    try:
        while True:
            if CANCEL_REQUESTED:
                log("cancel_requested=true")
                break
            if STOP_REQUESTED:
                log("manual_stop_requested=true")
                break
            if time.monotonic() - started_at > max_record_seconds:
                log("max_record_seconds_reached=true")
                break

            assert recorder.stdout is not None
            data = recorder.stdout.read(FRAME_BYTES)
            if not data:
                time.sleep(0.01)
                continue

            rms = rms_of_pcm16(data)
            if rms > max_rms:
                max_rms = rms
            preroll.append(data)

            if speech_started:
                frames.append(data)
                if rms >= RMS_THRESHOLD:
                    silence_frames = 0
                else:
                    silence_frames += 1
                    if not manual_stop_only and silence_frames >= SILENCE_FRAMES:
                        set_status("processing", "Processing speech...")
                        log(
                            f"auto_stop silence_frames={silence_frames} max_rms={max_rms:.4f}"
                        )
                        break
            else:
                if rms >= RMS_THRESHOLD:
                    speech_frames += 1
                    if speech_frames >= MIN_SPEECH_FRAMES:
                        speech_started = True
                        frames.extend(preroll)
                        log(f"speech_started rms={rms:.4f} max_rms={max_rms:.4f}")
                else:
                    speech_frames = 0
    finally:
        recorder.terminate()
        try:
            recorder.wait(timeout=2)
        except subprocess.TimeoutExpired:
            recorder.kill()
        PID_FILE.unlink(missing_ok=True)

    if CANCEL_REQUESTED:
        TRANSCRIPT_FILE.write_text("", encoding="utf-8")
        log("recording_discarded=true")
        set_status("cancelled", "Recording discarded", auto_close=True)
        if AUDIO_FILE.exists():
            AUDIO_FILE.unlink(missing_ok=True)
        return 0

    duration_seconds = len(b"".join(frames)) / (SAMPLE_RATE * SAMPLE_WIDTH)
    log(f"captured_seconds={duration_seconds:.2f} max_rms={max_rms:.4f}")
    if duration_seconds < MIN_TRANSCRIBE_SECONDS:
        log("audio_too_short_for_transcription=true")
        set_status("error", "Audio too short")
        notify("BlahST", "Audio too short")
        return 1

    write_wav(frames)
    set_status("processing", "Processing speech...")
    text = transcribe().strip()
    TRANSCRIPT_FILE.write_text(text, encoding="utf-8")
    log(f"transcript_chars={len(text)}")

    if not text:
        log("empty_transcription=true")
        set_status("error", "No speech detected")
        notify("BlahST", "No speech detected")
        return 1

    set_clipboard(text)
    activate_and_paste(window_id, window_class)
    log("paste_complete")
    set_status("done", "Text inserted", auto_close=True)
    return 0


def start(manual_stop_only: bool) -> int:
    ensure_state_dir()
    write_settings(auto_stop=not manual_stop_only)
    set_status("ready", "Ready to record")
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text(encoding="utf-8").strip())
        except ValueError:
            pid = 0
        if pid:
            try:
                os.kill(pid, 0)
                set_status("recording", "Recording...")
                return 0
            except OSError:
                PID_FILE.unlink(missing_ok=True)

    subprocess.Popen(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "worker",
            *(["--manual-stop-only"] if manual_stop_only else []),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    set_status("recording", "Recording...")
    return 0


def stop() -> int:
    if not PID_FILE.exists():
        return 0
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        PID_FILE.unlink(missing_ok=True)
        return 0
    try:
        os.kill(pid, signal.SIGUSR1)
        set_status("processing", "Processing speech...")
    except OSError:
        PID_FILE.unlink(missing_ok=True)
    return 0


def cancel() -> int:
    if not PID_FILE.exists():
        set_status("ready", "Ready to record")
        return 0
    try:
        pid = int(PID_FILE.read_text(encoding="utf-8").strip())
    except ValueError:
        PID_FILE.unlink(missing_ok=True)
        set_status("ready", "Ready to record")
        return 0
    try:
        os.kill(pid, signal.SIGUSR2)
    except OSError:
        PID_FILE.unlink(missing_ok=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["start", "stop", "cancel", "worker"])
    parser.add_argument("--manual-stop-only", action="store_true")
    args = parser.parse_args()

    if args.command == "start":
        return start(args.manual_stop_only)
    if args.command == "stop":
        return stop()
    if args.command == "cancel":
        return cancel()
    return worker(args.manual_stop_only)


if __name__ == "__main__":
    raise SystemExit(main())
