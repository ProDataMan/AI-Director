# Android app and container server · design

Status: approved by owner 2026-12-29 (FFmpeg in the supporting role) · branch `feature/android-app`

## Intent

AI Director today has one phone client, the iPhone app. The owner wants an Android app because Android users matter, most of the owner's friends use Android, and Android apps are easier to hand out (an APK file, no App Store review or yearly fee).

The Android app is the start of a full client, not a test tool. It must:

1. **Make a basic video on the phone alone.** No computer needed.
2. **Hand off to a "DaVinci server" for advanced edits.** The server is the existing AI Director receiver (Linux or Mac) with DaVinci Resolve installed beside it.

The owner also wants the server packaged so it can be installed from a container.

The first use is immediate: test the phone → Ubuntu laptop → Resolve path without the iPhone and Mac hardware that STATE.md lists as the blocker.

## Goals

- Android app with feature parity with the iPhone app over time, built in milestones (below).
- On-phone basic render: cuts in order, trims, photos held for their length, optional fade through black, original audio kept or muted, vertical 1080 × 1920 at 30 fps, saved to the gallery or shared.
- Server hand-off over the **existing** v1 transfer protocol, byte-compatible with the iPhone, so the Linux and Mac receivers need no changes.
- Receive finished videos and three-look review batches from the server.
- A container image of the AI Director server for Linux, with Resolve installed natively on the same computer.
- Free distribution: signed APK on GitHub Releases, server image on GitHub Container Registry.

## Non-goals

- No change to the transfer protocol, the receivers, the iPhone app or the HTTP API.
- No internet relay or cloud pairing. A phone reaches a server on the same Wi-Fi only.
- No Resolve inside the container (licence forbids redistribution; it is a GPU desktop app; R51 keeps interactive Resolve on the workstation).
- No Play Store listing for now (one-time fee; revisit on request).
- No Bluetooth discovery from the container or the Android app in the first milestones (optional on iPhone too, R45).
- Mac container: not supported. Mac keeps the native install.
- OBS work stays paused.

## Anti-goals (would be failures even if it works)

- Shortened or re-encoded originals sent to the server. The server must receive the **entire original** of every selected video (AGENTS.md primary workflow, R14).
- Any paid service, paid API or account requirement for friends.
- Uploading media anywhere except the user's own server on the local network.
- GPL code in the APK (it would force the whole app under GPL; see FFmpeg below).
- An Android app that only works on Google Play–certified phones.

## Constraints from the project

- AGENTS.md guardrails: free first, offline operation, preserve source media and v1 API consumers, no publishing without direction.
- SPEC R1 names the iPhone as *the* primary creative client. This design amends R1 to "the phone (iPhone or Android)" and adds R67–R70 (below). Primary selection stays on the phone.
- Receiver limits (`linux_peer.py accept`, `Nearby.Item.check`): 2–29 items; media named `001`–`025` with extension `jpg`, `mov`, `mp4` or `m4v`; `shots.json` required; `directions.json`, `brief.json` ≤ 64 KiB; optional `reference.bin`; every video shot has effect `cut`.

## Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| Native Kotlin + Jetpack Compose, Media3 for playback and rendering | Fast hardware encoding, small app, maintained by Google; output not frame-identical to the server's FFmpeg | **Chosen** |
| Bundle FFmpeg as the phone's render engine | Same filters as the server (`reel.py`); 30–60 MB, slow software encode, self-maintained build (ffmpeg-kit retired 2025), licence obligations | **Also chosen by owner, in a bounded role** (below) |
| Cross-platform (Flutter / Compose Multiplatform) replacing the iPhone app | One codebase later, but the iPhone app works and rendering, PSK TLS and gallery still need native code per platform | Rejected |

### Role of each video engine (owner approved 2026-12-29)

- **Media3 ExoPlayer:** all in-app preview playback.
- **Media3 Transformer:** the default **Make video** path: trims, concatenation, stills, fades, mute. Hardware H.264 + AAC.
- **FFmpeg (bundled):**
  - probing every selected source (rotation, frame rate, variable frame rate, HDR transfer, codecs), using the same checks as the server's `phone_export.probe`;
  - the extra on-phone effects that `reel.py` already defines and Media3 lacks: `pixel`, `tiles`, `slow`, `fast`. Use the same filter expressions so a phone render and a server render of the same effect look alike;
  - fallback render when Transformer rejects a source.
- **FFmpeg build rules:** LGPL-only configuration (no `--enable-gpl`, no libx264/x265). H.264 encoding uses the phone's hardware via FFmpeg's `h264_mediacodec`; AAC uses FFmpeg's native encoder. Shared `.so` libraries so the LGPL relink requirement is met. `arm64-v8a` only (covers current phones; keeps the APK small). Built from pinned source with the Android NDK in CI; the APK ships the licence text and a source link.

## Design

### A. Android app

- **Stack:**
  - Kotlin, Jetpack Compose, minSdk 29 (Android 10), target and compile SDK 37;
  - Gradle 9.9 wrapper, AGP 9.5;
  - Media3, Bouncy Castle `bctls` for PSK TLS, CameraX + ML Kit barcode scanning (bundled model, works without Play services);
  - ML Kit image labelling (bundled model) for suggestions.
- **Location:** `Android/` at the repository root, a Gradle project of its own.
- **Package id:** `io.github.prodataman.aidirector` (builder may change before first release; never after).

**Screens:**
- **Projects:** a list with duplicate, rename and delete.
- **Find moments:** profile, brief keywords, date range, skip previously posted.
- **Review:** order, keep switches, trim with in point + seconds, undo/redo, notes per shot.
- **Play:** fade and mute are preview preferences.
- **Make video:** on-phone render with progress, then save to the gallery or share.
- **Send to computer.**
- **Receive from computer:** a single return or the three-look review.
- **Finished videos.**

**Data:**
- Drafts are JSON in app-private storage, mirroring `ReelDraft` and `Mark` fields so concepts match the iPhone.
- Drafts store MediaStore content URIs, not copies.
- Finished videos live in app-private storage. They reach the gallery only through the user's **Save** action.

**Permissions:**
- `READ_MEDIA_VIDEO` and `READ_MEDIA_IMAGES`; on Android 14+, handle partial ("selected photos") access gracefully.
- `CAMERA` only while scanning a QR code.
- `INTERNET` and `ACCESS_WIFI_STATE` / `CHANGE_WIFI_MULTICAST_STATE` for local transfer and discovery.
- No location, no contacts, no network access other than the paired server.

### B. Transfer, byte-compatible with `Nearby.swift` and `linux_peer.py`

- **Discovery:**
  - Android `NsdManager` browses `_reeldirector._tcp` (upload) and `_reelreturn._tcp` (return).
  - Always offer manual `IP:port` entry as a fallback, because NSD is unreliable on some phones.
  - Bind the socket to the Wi-Fi network (never cellular), matching `prohibitedInterfaceTypes = [.cellular]`.
- **Key:**
  - From the QR payload `ReelDirector-v1:<base64 16-byte key>`, or typed manually.
  - Kept in memory only.
  - Never logged, stored, shown after entry or put in a URL.
- **TLS:**
  - TLS 1.2 only, cipher `TLS_PSK_WITH_AES_128_GCM_SHA256` (0x00A8), PSK identity `ReelDirector-v1`.
  - No session tickets or resumption.
  - Bouncy Castle `TlsClientProtocol` with a `PSKTlsClient`, because the platform TLS lacks this cipher.
- **Session proof** (after TLS, same as `authenticate`):
  1. Derive the session key: HKDF-SHA256 with a 32-byte zero salt, the key as IKM, info `ReelDirector-v1-session`, 32 bytes.
  2. Exchange 32-byte random nonces. The transcript is the client nonce followed by the server nonce.
  3. Exchange HMAC-SHA256 proofs over a role byte + transcript. The client role byte is 0; the server's is 1.
- **Framing:** 4-byte big-endian length + UTF-8 JSON, at most 65 536 bytes. Raw media in blocks of at most 1 MiB.
- **Upload (`_reeldirector._tcp`):**
  1. Send the item list `[{digest,name,size}]`, sorted by name. Each digest is lowercase hex SHA-256.
  2. For each item, read the server's resume offset, then send the bytes from that offset.
  3. Expect the string `saved`. Report success only then.
- **Single return (`return-v1`):**
  1. Send `"return-v1"`.
  2. Receive `{size,digest}`; reject anything over 4 GiB.
  3. Send the resume offset taken from a `<digest>.partial` file.
  4. Receive the bytes and verify the SHA-256.
  5. Rename the file to `<digest>.mp4` and send `verified`.
  6. On a digest mismatch, delete the partial file.
- **Review (`review-v1`):** receive 1–4 variants, each with a `look` from {travel, adventure, cinematic, food}. Each movie is then received as in a single return.

### C. Package the phone sends (same as `Transfer.stage`)

- **Media:** shots are numbered `001`, `002`, … in timeline order.
  - **Video:** the entire original, copied byte for byte from MediaStore. Keep its extension if it is `mp4`, `mov` or `m4v`. Any other container (for example `3gp` or `webm`) can't be selected for sending; tell the user why. Never transcode.
  - **Photo:** a JPEG original is copied as is. Any other format (HEIC, PNG, WebP) is decoded and written as JPEG at quality 95, like the iPhone.
- **`shots.json`:** an array of `{"effect":"cut","file":"001.mp4","seconds":S,"start":T}` with sorted keys. `start` is the in point in seconds; `seconds` is the length.
- **`directions.json`:** always written (`[]` when there are no notes). Items are `{offset,seconds,shot,suggestion}` with one-based `shot`.
- **`brief.json`:** `{"text": ...}`, written only when the brief is not empty.
- **`reference.bin`:** the optional reference video, sent whole. It must not also be one of the shots.
- **Staging:** files go to a temporary app-cache folder, which is deleted after a confirmed `saved` or on cancel. Shot limits: 2–25 media files, and 2–29 items overall.

### D. Suggestions (later milestone)

- Port `Creative.swift`'s `Brief`, `Profile`, `Style`, `Moment`, `Planner` and `StorySet` to Kotlin. They are pure logic, so port the unit tests with them.
- **Replacing Apple Vision:**
  - ML Kit image labels on up to three sampled frames per candidate;
  - a quality score from sharpness (Laplacian variance), exposure (luminance histogram) and stability (frame difference).
  - Weights are the builder's call, tuned on synthetic and owner-supplied footage.
  - The score is documented as a heuristic, not equivalent to Apple's aesthetic score.
- Near-duplicate suppression uses the same 16 × 16 luminance fingerprint as `LocalMedia.fingerprint`.
- The three versions are Cinematic, High energy and Story, with label-weight learning bounded as in R24.

### E. Container server (Linux)

- **Image:** a new `Reels/server.Dockerfile` from `python:3.13-slim-trixie` with ffmpeg, fonts-dejavu-core, avahi-utils and qrencode.
  - Its Python has TLS PSK, which removes the Ubuntu 22.04 Python problem.
  - The entry point runs the dashboard (`dashboard.py --headless` plus its existing pairing/receive endpoints).
- **Compose service `server`** in `Reels/compose.yaml`, next to the existing network-less `worker`:
  - `network_mode: host`, so mDNS and the LAN listener work;
  - mount `/run/dbus/system_bus_socket`, so `avahi-publish-service` uses the host's avahi-daemon;
  - run as the user's UID/GID;
  - bind-mount the studio root at the **same absolute path**, so FCPXML file URLs resolve in the host's Resolve;
  - read-only root filesystem with tmpfs `/tmp`;
  - dashboard on `127.0.0.1:8765` only.
- **Publishing:** CI builds the image and publishes `ghcr.io/prodataman/ai-director-server:<sha>` and `:main` on pushes to main. Free for public repos.
- **Install for friends:** a short `Reels/install-server.sh`:
  1. Check that Docker or Podman and Avahi are present; print the distro command if not, without running sudo itself.
  2. Write `~/.config/ai-director/compose.yaml` with their UID and folder.
  3. Pull and start the server.
  4. Print the dashboard URL.
- **Resolve:** installed natively by the user. Projects appear under `~/Videos/AI Director`, with the existing `linux_resolve.py` DNxHR copies for the free Linux Resolve.

### F. Build, test and release

- **CI (`.github/workflows/android.yml`, standard Ubuntu runner):**
  - build, unit tests and lint;
  - FFmpeg built for arm64 with a pinned NDK and cached;
  - protocol interop test: a JVM test drives the real `linux_peer.py` (Python 3.13) over loopback, covering upload, return and review, like `check_peer.py` does for Swift;
  - a Media3 render instrumentation test on an emulator, if runner time allows (builder's call).
- **Release:**
  - a tag `android-v*` builds a release APK signed with the owner's keystore, held as a GitHub Actions secret;
  - the APK is attached to a GitHub Release;
  - the owner generates the keystore and keeps a backup (losing it breaks updates for friends).
- **Local tools** (installed 2026-12-29): JDK 21, SDK 37, build tools 37, Gradle 9.9.4. The NDK still needs installing for FFmpeg builds.

## Milestones

1. **M1 · Send and receive (unblocks the Resolve test):**
   - Android project, manual gallery pick, order and trim, and package staging;
   - discovery, QR/manual key, PSK transfer, single return, Finished videos;
   - interop test against `linux_peer.py`.
   - **Success:** a project sent from an Android phone arrives in `Inbox/Reel-*` on this laptop, converts with `linux_resolve.py`, imports into Resolve with handles, and a finished video returns to the phone.
2. **M2 · Basic video on the phone:**
   - Media3 preview and **Make video**;
   - FFmpeg build, probe and the extra effects;
   - save and share.
   - **Success:** a 25-shot mixed photo/video project renders on a mid-range phone, plays at 1080 × 1920, 30 fps, and its cut points are within one frame of the marks.
3. **M3 · Container server:**
   - image, compose service, GHCR publishing, install script, docs.
   - **Success:** on a clean Ubuntu with Docker, `install-server.sh` brings up a server that receives from the Android app and writes a project Resolve opens.
4. **M4 · Suggestions:** ported planner, ML Kit labels and quality heuristic, three versions, brief and profiles.
5. **M5 · Parity:**
   - directions notes, reference video, three-look review, caption and hashtag copy, posted tracking, planned date, label preferences reset;
   - release pipeline and first APK for friends.

## Spec and doc changes

- `Reels/SPEC.md`:
  - amend R1;
  - add R67 (Android client and package parity);
  - add R68 (on-phone basic render, engines and LGPL rule);
  - add R69 (container server and its limits);
  - add R70 (APK distribution and signing).
- `Reels/README.md` and `Reels/LINUX.md`: Android and container sections.
- New `skills/android/SKILL.md`: how to build, install with adb (including wireless pairing) and test.
- AGENTS.md: amend the "Primary workflow" line to name both phones. Tests line: add the Android CI.

## Left to the builder

UI layout and visual design within the screens listed, Kotlin module structure, library versions at build time, quality-score weights, FFmpeg configure flags within the LGPL rule, and whether the emulator test runs on every push.
