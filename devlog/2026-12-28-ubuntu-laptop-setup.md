# 2026-12-28 · Ubuntu 22.04 laptop setup · partial

- Branch `chore/ubuntu-laptop-setup` from main 9d39382; client Claude Code (VS Code, Pop!_OS 22.04 laptop), model Opus 5.5.
- Goal: let this laptop run the Reels tests and wireless transfers. Owner asked for `__pycache__` ignored, the merged local branch `feature/portable-orphan-cleanup` deleted (done, local only), and a script that installs whatever is missing.
- Starting state: main matched origin/main at 02b4576. `python3 -m unittest` in Reels ran 46 tests: 24 errors, all `FileNotFoundError: 'ffmpeg'`. System Python 3.10.12 has no `ssl.HAS_PSK`. `qrencode` was missing too.

## Changes

- `Reels/install-linux.sh`: installs only missing apt packages; if no Python 3.13+ with TLS PSK exists and the system has an Ubuntu base, asks before adding the free deadsnakes PPA and installing `python3.13` (`--yes` accepts); starts Avahi only if inactive; runs `test_linux` and `dashboard.py --doctor` with the PSK-capable Python and prints the launch command. Debian 13 path is unchanged in effect.
- `Reels/LINUX.md`: install section covers Ubuntu 22.04+ derivatives and notes that BLE discovery needs dbus/gi, which the deadsnakes Python cannot import from the system bindings.
- `.gitignore`: `__pycache__/` and `*.pyc`.

## Checks

- `bash -n Reels/install-linux.sh`: OK. Detection functions run on this laptop: reported `ffmpeg qrencode` missing, no PSK Python, `UBUNTU_CODENAME=jammy`.
- Not run: the install itself (sudo needs the owner's password), the Reels test suite after install. CI does not exercise the installer.

## Next

Owner runs `bash Reels/install-linux.sh` on the laptop, then from Reels `bash test.sh` and `python3 -m unittest`. Success: no ffmpeg errors, the script reports a wireless-ready `python3.13`, and `test_linux.Peer` passes under it.
