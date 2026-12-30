# Android app · build, install and test

The Android client lives in `Android/` (Gradle project, modules `:core` and `:app`). Design: [docs/superpowers/specs/2026-12-29-android-app-design.md](../../docs/superpowers/specs/2026-12-29-android-app-design.md). Spec: R67 in [Reels/SPEC.md](../../Reels/SPEC.md).

## Tools

Installed without sudo on the owner's Ubuntu laptop (2026-12-29):

| Tool | Location |
|---|---|
| JDK 21 (Temurin) | `~/.local/share/jdk-21` (`JAVA_HOME`) |
| Android SDK: cmdline-tools 24, platform-tools, API 37 / 37.1, build-tools 37 | `~/Android/Sdk` (`ANDROID_HOME`) |
| Gradle 9.9.4 (the project uses `./gradlew`) | `~/.local/share/gradle` |

`Android/local.properties` holds `sdk.dir=…` and is not committed. The SDK's new `android` CLI collects usage metrics unless you pass `--no-metrics`.

## Build and test

```bash
cd Android
PEER_PYTHON=python3.13 ./gradlew :core:test :app:testDebugUnitTest :app:assembleDebug :app:lintDebug
```

- `:core` is pure JVM: protocol, package staging and drafts.
- `InteropTest` drives the real `Reels/linux_peer.py` through `Reels/android_peer_check.py`. It needs a Python 3.13 with `ssl.HAS_PSK` and FFmpeg. Without them the interop tests are skipped, not failed; check the XML report shows `skipped="0"` before claiming they passed.
- CI: `.github/workflows/android.yml` (Ubuntu runner, Python 3.13).

## Install on a phone

The debug APK is `Android/app/build/outputs/apk/debug/app-debug.apk`.

- **Over Wi-Fi (no sudo):**
  1. On the phone, open Developer options → Wireless debugging → Pair device with pairing code.
  2. Run `adb pair <ip>:<pair-port>` and enter the code.
  3. Run `adb connect <ip>:<port>`.
- **Over USB:** needs udev rules first (`sudo apt install android-sdk-platform-tools-common`), then `adb devices`.
- **Install:** `adb install -r app/build/outputs/apk/debug/app-debug.apk`.

## End-to-end check with Resolve (M1 acceptance)

1. On the laptop, run `cd Reels && python3.13 studio.py laptop` → **Receive and edit**, on the trusted Wi-Fi.
2. In the app, go to **New project** → pick 3 items → trim one → **Send to computer**. Choose the discovered "AI Director Linux" service or type the address, then scan the QR code or type the key.
3. Check that a new `~/Videos/AI Director/Inbox/Reel-*` holds byte-identical originals: compare `sha256sum` with `adb shell sha256sum /sdcard/DCIM/Camera/<file>`.
4. Run `python3.13 studio.py resolve <that folder>`, then import `Sources.fcpxml` in Resolve. Clips should show their full source length, with in and out points matching the phone.
5. Return a finished video (studio menu 3). In the app, go to **Receive from computer**; the video appears in **Finished videos**.

Record results in the devlog; physical validation is still open in STATE.md.
