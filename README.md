# whisper.cpp Terminal Dictation

Local terminal dictation for Linux, tuned for:

- `whisper.cpp` with CUDA on NVIDIA GPUs
- `whisper-server` kept warm in the background
- a popup opened by `Ctrl+F9`
- final text insertion into Tilix, OpenCode, and other editors

This repo is designed so a future reinstall is straightforward: clone it anywhere, run one bootstrap script, and get back to the same working state.

The current UX is intentionally simple:

- `Ctrl+F9` opens the popup
- `Start` begins recording
- `Stop` finishes and inserts the text
- `Close` during recording cancels and discards the capture
- `Ctrl+F10` is the emergency stop/finalize shortcut

## What this repository contains

This repository stores the custom project code and setup automation.

It does **not** store heavyweight third-party sources or the model file inside git.
Instead, the bootstrap scripts fetch pinned versions of:

- `whisper.cpp`
- `BlahST`
- `ggml-small.bin`

That keeps the repo lightweight and makes reinstallation reproducible.

## Is `git clone` enough?

No.

After cloning, you still need to run the bootstrap script once so the machine gets:

- system packages
- fetched third-party sources
- the Whisper model
- a CUDA build of `whisper.cpp`
- the user service for `whisper-server`
- GNOME hotkeys
- the OpenCode paste-summary tweak

The project path does **not** need to be exactly the same as this machine. The setup scripts derive paths dynamically from the cloned repository.

## Supported environment

The current automation assumes:

- Ubuntu/Zorin-style system with `apt`
- X11 session
- NVIDIA proprietary driver already working
- a working default microphone/input device

Also expected during installation:

- internet access to fetch dependencies, sources, and the model
- permission to use `sudo` for package installation
- a GitHub clone of this repo on the local machine

If you switch to Wayland or your default microphone changes, small manual adjustments may be needed.

## Fresh machine setup

Choose any directory you want, then run:

```bash
git clone https://github.com/iurimcosta/whispercpp-terminal-dictation.git
cd whispercpp-terminal-dictation
bash scripts/bootstrap.sh
```

The bootstrap script does all of this:

1. installs system dependencies with `sudo`
2. clones pinned `whisper.cpp` and `BlahST` commits
3. downloads `ggml-small.bin`
4. builds `whisper.cpp` with CUDA
5. installs user links in `~/.local/bin`
6. installs and enables the user `systemd` service
7. configures the GNOME hotkeys
8. patches `~/.config/opencode/opencode.json` to disable paste summaries
9. verifies the service, server, hotkeys, and model

## Fresh machine checklist

Before running the bootstrap script:

- confirm NVIDIA driver is already installed and `nvidia-smi` works
- confirm you are in an X11 session
- confirm the correct microphone is the system default input

After running the bootstrap script:

- press `Ctrl+F9`
- confirm the popup appears
- click `Start`
- speak a short phrase
- confirm the text is inserted

## Files that matter

- `dictation.py` - recording, silence handling, inference request, paste logic
- `popup.py` - temporary top-center popup UI
- `scripts/bootstrap.sh` - full reinstall flow for a fresh machine
- `scripts/install_system_dependencies.sh` - `sudo apt` dependencies
- `scripts/fetch_sources.sh` - pinned third-party sources
- `scripts/download_model.sh` - model fetch
- `scripts/build_whispercpp.sh` - CUDA build
- `scripts/install_service.sh` - user `systemd` service installer
- `scripts/configure_hotkeys.py` - `Ctrl+F9` / `Ctrl+F10`
- `scripts/configure_opencode.py` - OpenCode config patch
- `scripts/verify_setup.sh` - post-install validation
- `scripts/start_dictation.sh` - popup launcher
- `scripts/stop_dictation.sh` - emergency stop/finalize shortcut

## Expected hotkeys

- `Ctrl+F9` -> open dictation popup
- `Ctrl+F10` -> stop/finalize active recording

## Runtime flow

1. `whisper-server` stays loaded through `systemd --user`
2. popup starts/stops the capture worker
3. `dictation.py` records with `arecord`
4. audio is sent to `whisper-server`
5. final text is pasted into the original target window

## Verifying the setup

Quick verification after install:

```bash
bash scripts/verify_setup.sh
```

Expected result:

- service is enabled and active
- HTTP status is `200`
- model file exists
- hotkeys remain configured

If you want the individual checks instead:

```bash
systemctl --user status blahst-whisper-server.service
curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:58080
```

## If audio does not transcribe

Check these files:

```bash
sed -n '1,120p' ~/.local/state/blahst-dictation/last-run.log
sed -n '1,40p' ~/.local/state/blahst-dictation/last-transcript.txt
```

## Manual adjustments you may still need on a fresh machine

These are the only common things that may still need user attention:

- confirming your default microphone/input device is correct
- making sure you are on X11
- having the NVIDIA driver already installed and working before bootstrap

If your default input is wrong, the quickest fix is usually to change the system default microphone instead of editing the code.

If you move the repository after running bootstrap, rerun these commands from the new path:

```bash
bash scripts/install_user_links.sh
bash scripts/install_service.sh
python3 scripts/configure_hotkeys.py
```

## Notes

- `Auto stop` is enabled by default in the popup
- disabling `Auto stop` makes recording stop only on `Stop` or `Ctrl+F10`
- closing the popup during recording cancels and discards the audio
- the current project intentionally inserts only final text, not partial live text
