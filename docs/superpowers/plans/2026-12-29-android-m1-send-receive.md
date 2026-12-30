# Android M1 · Send and Receive Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An Android app that lets the user pick, order and trim gallery clips, send the full originals to an AI Director server over the existing v1 protocol, and receive finished videos back.

**Architecture:** A Gradle project in `Android/` with two modules:
- **`:core`** is pure Kotlin/JVM. It holds the protocol, package staging and draft logic, all unit-tested on the JVM and interop-tested against the real `Reels/linux_peer.py`.
- **`:app`** is the Jetpack Compose UI and the Android adapters: MediaStore, NSD, camera QR scanning and Wi-Fi socket binding.

**Tech Stack:** Kotlin 2.5.0, AGP 9.5.3, Gradle 9.9.4, JDK 21, compile/target SDK 37, min SDK 29, Compose BOM 2026.12.00, Media3 1.11.2, CameraX 1.7.0, ML Kit barcode-scanning 17.3.0 (bundled model), Bouncy Castle `bctls-jdk18on` 1.87, kotlinx-serialization-json 1.13.0, JUnit 4.13.2.

**Spec:** [docs/superpowers/specs/2026-12-29-android-app-design.md](../specs/2026-12-29-android-app-design.md), sections A, B, C, F and milestone M1.

## Global Constraints

- **The server gets every selected video whole.** Send the entire original of each video, byte for byte. Never transcode, shorten or re-encode a video.
- **Protocol constants** (from `Nearby.swift` and `linux_peer.py`):

  | Constant | Value |
  |---|---|
  | PSK identity | `ReelDirector-v1` |
  | TLS | 1.2 only |
  | Cipher | `TLS_PSK_WITH_AES_128_GCM_SHA256` (0x00A8) |
  | HKDF salt | 32 zero bytes |
  | HKDF info | `ReelDirector-v1-session` |
  | Session key | 32 bytes |
  | Nonces | 32 bytes |
  | Role byte | client 0, server 1 |
  | QR prefix | `ReelDirector-v1:` |
  | Key | 16 bytes, base64 |
  | Frame | 4-byte big-endian length + UTF-8 JSON, 1–65 536 bytes |
  | Media blocks | ≤ 1 MiB (1 048 576) |
  | Upload service | `_reeldirector._tcp` |
  | Return service | `_reelreturn._tcp` |
  | Return size | ≤ 4 GiB (4 294 967 296) |
  | Review looks | `travel`, `adventure`, `cinematic`, `food` (1–4 variants) |

- **Package rules:**
  - media files are named `001`–`025` with extension `jpg`, `mov`, `mp4` or `m4v`;
  - an item is ≤ 64 GiB (68 719 476 736);
  - `shots.json`, `directions.json` and `brief.json` are each ≤ 65 536 bytes;
  - optional `reference.bin`;
  - 2–29 items in total and 2–25 shots;
  - every shot has `"effect":"cut"`;
  - JSON objects are written with keys in alphabetical order.
- **The key is a secret.** Never log, persist, display after entry, or put the key in a URL.
- **Transfer stays local.**
  - Transfer sockets bind to the Wi-Fi network only, never cellular.
  - Only private IPv4 addresses are accepted: `10/8`, `172.16/12`, `192.168/16`.
- **No GPL dependencies.** No Google Play Services dependency (ML Kit bundled model only).
- **Platform.** Package id `io.github.prodataman.aidirector`; app label `AI Director`.

## Review Focus

1. **The connection drops mid-upload (Wi-Fi blip, screen off), then the user retries with a fresh key.**
   - The upload resumes from the server's offset.
   - Success is shown only after the server's `saved`.
   - Pinned by `InteropTest.resumesAfterInterruptedUpload` (Task 4).
2. **Multi-GB 4K originals.**
   - Hashing and sending stream the file; nothing loads a whole file into memory.
   - Pinned by `DigestTest.streamsLargeFile` (Task 2) and `PackageStagerTest.copiesByStreaming` (Task 5).
3. **The gallery holds `3gp` or `webm` videos and HEIC or PNG photos.**
   - Unsupported videos are refused, and the error names the shot.
   - Other photo formats become JPEG.
   - Pinned by `PackageStagerTest` (Task 5).
4. **A wrong or expired key.**
   - The user sees "The key doesn't match this computer". The staging folder is deleted.
   - Pinned by `InteropTest.wrongKeyFailsCleanly` (Task 4) and `SendSessionTest.cleansUpOnFailure` (Task 8).
5. **A return of a file the phone already has, or a stale partial larger than the movie.**
   - An already-verified file is answered with the full size.
   - An oversize partial restarts from 0.
   - Pinned by `ReturnTest` (Task 4).

---

## File Structure

```
Android/
  settings.gradle.kts, build.gradle.kts, gradle.properties, gradle/libs.versions.toml, gradlew, gradle/wrapper/*
  core/build.gradle.kts
  core/src/main/kotlin/io/github/prodataman/aidirector/core/
    protocol/Frames.kt        length-prefixed JSON frames + raw block IO over streams
    protocol/SessionAuth.kt   HKDF session key, nonces, proofs
    protocol/PairingCode.kt   QR/manual key parsing
    protocol/Items.kt         Item, Movie, Variant + validation
    protocol/Digest.kt        streaming SHA-256 hex
    protocol/PskChannel.kt    Bouncy Castle TLS-PSK client over a Socket
    protocol/Wire.kt          upload(), download(), review()
    pkg/PackageStager.kt      ShotSource -> staged folder (001.mp4…, shots.json, …)
    draft/Draft.kt            Mark, Draft, DraftEditor (order/keep/trim/undo/redo)
    draft/DraftStore.kt       JSON persistence
  core/src/test/kotlin/...    unit + interop tests
  app/build.gradle.kts
  app/src/main/AndroidManifest.xml
  app/src/main/kotlin/io/github/prodataman/aidirector/
    MainActivity.kt, ui/Projects.kt, ui/Review.kt, ui/Trim.kt, ui/Send.kt, ui/Receive.kt, ui/Finished.kt
    media/MediaStoreShot.kt   ShotSource over content URIs, Bitmap JPEG encoder
    net/Discovery.kt          NsdManager browse + manual Endpoint
    net/WifiSockets.kt        socket bound to the Wi-Fi Network
    net/QrScanner.kt          CameraX + ML Kit barcode
    session/SendSession.kt    stage → upload → cleanup state machine
    session/ReceiveSession.kt download/review into FinishedStore
    store/FinishedStore.kt    app-private finished videos
Reels/android_peer_check.py   loopback harness driving linux_peer for JVM interop tests
.github/workflows/android.yml
skills/android/SKILL.md
```

---

### Task 1: Project scaffold and CI

**Files:**
- Create: `Android/settings.gradle.kts`, `Android/build.gradle.kts`, `Android/gradle.properties`, `Android/gradle/libs.versions.toml`, Gradle wrapper (9.9.4), `Android/core/build.gradle.kts`, `Android/app/build.gradle.kts`, `Android/app/src/main/AndroidManifest.xml`, `Android/app/src/main/kotlin/io/github/prodataman/aidirector/MainActivity.kt`, `Android/.gitignore` (`build/`, `.gradle/`, `local.properties`, `*.keystore`)
- Create: `.github/workflows/android.yml`
- Test: `Android/core/src/test/kotlin/io/github/prodataman/aidirector/core/SmokeTest.kt`

**Interfaces:**
- Produces:
  - module `:core`: `kotlin("jvm")` plus the serialization plugin, `jvmToolchain(21)`, with deps `bctls-jdk18on`, `kotlinx-serialization-json` and test `junit`;
  - module `:app`: `com.android.application`, namespace `io.github.prodataman.aidirector`, minSdk 29, compile/target 37, Compose enabled, depending on `project(":core")`.

- [ ] **Step 1:** Write `SmokeTest.coreModuleRuns()` asserting `1 + 1 == 2`. Then run `cd Android && ./gradlew :core:test`. Expected: FAIL (the project doesn't exist yet), then create the files.
- [ ] **Step 2:** Generate the wrapper with `gradle wrapper --gradle-version 9.9.4`. Write the version catalog with the Tech Stack versions. Declare `org.jetbrains.kotlin.jvm`, `plugin.compose` and `plugin.serialization` at 2.5.0, with `apply false`, in the root.
- [ ] **Step 3:** In `MainActivity`, call `setContent { Text("AI Director") }`.
- [ ] **Step 4:** Run `./gradlew :core:test :app:assembleDebug :app:lintDebug`. Expected: BUILD SUCCESSFUL and `app/build/outputs/apk/debug/app-debug.apk` exists.
- [ ] **Step 5:** Write `android.yml`:
  - triggers: push and PR on paths `Android/**`, `Reels/linux_peer.py`, `Reels/android_peer_check.py`;
  - runner: `ubuntu-latest`;
  - setup: `actions/setup-java@v4` (temurin 21), `actions/setup-python@v5` (3.13), `sudo apt-get install -y ffmpeg`;
  - steps: `python -c "import ssl; assert ssl.HAS_PSK"`, then `cd Android && ./gradlew :core:test :app:assembleDebug :app:lintDebug` with env `PEER_PYTHON=python`;
  - upload the debug APK as an artifact.
- [ ] **Step 6:** Commit `Android: scaffold core and app modules with CI`.

### Task 2: Protocol primitives

**Files:**
- Create: `core/.../protocol/Frames.kt`, `SessionAuth.kt`, `PairingCode.kt`, `Items.kt`, `Digest.kt`
- Test: `core/src/test/.../protocol/FramesTest.kt`, `SessionAuthTest.kt`, `PairingCodeTest.kt`, `ItemsTest.kt`, `DigestTest.kt`

**Interfaces:**
- Produces:
  - `Frames`:
    - `fun writeFrame(out: OutputStream, json: JsonElement)`;
    - `fun readFrame(input: InputStream): JsonElement` (throws `ProtocolException` on a length of 0 or over 65 536);
    - `fun readFully(input: InputStream, n: Int): ByteArray` (throws `EOFException`).
  - `SessionAuth`:
    - `fun sessionKey(key: ByteArray): ByteArray`;
    - `fun proof(session: ByteArray, role: Int, transcript: ByteArray): ByteArray`;
    - `fun authenticateClient(input: InputStream, out: OutputStream, key: ByteArray, nonce: ByteArray = random32())` (throws `AuthException`).
  - `PairingCode`:
    - `fun parse(text: String): ByteArray?`, which accepts `ReelDirector-v1:<b64>` or bare base64 and returns 16 bytes or null.
  - `Items`, with keys in alphabetical order (`@Serializable` property order `digest`, `name`, `size`):
    - `data class Item(val digest: String, val name: String, val size: Long)` with `fun check()`;
    - `data class Movie(val digest: String, val size: Long)` with `fun check()` (≤ 4 GiB);
    - `data class Variant(val look: String, val movie: Movie)`.
  - `Digest`:
    - `fun sha256Hex(file: File): String`, streaming with a 1 MiB buffer.
- `class ProtocolException : IOException`; `class AuthException : IOException`.

- [ ] **Step 1: Write failing tests with the Python-derived vectors.** For key `ByteArray(16){it}`, client nonce `ByteArray(32){0x11}` and server nonce `ByteArray(32){0x22}`, with transcript = client nonce + server nonce:
  ```kotlin
  assertEquals("75821863b0a043d189336d080afaefcfa4913c60a5c790765c9f32d1a88244e3", SessionAuth.sessionKey(key).hex())
  assertEquals("aa4826f22facc6ffe996f0654494979c0b700dae08bc8ef0ac0550f8cabf5274", SessionAuth.proof(s, 0, t).hex())
  assertEquals("3c58fd33dec17177831edd988cb969c3a64d847960a42fb353fe924ca6e7b7ec", SessionAuth.proof(s, 1, t).hex())
  ```
  - `authenticateClient` against piped streams: it writes the nonce and then the client proof. It throws `AuthException` when the server proof is altered by one bit.
  - `FramesTest`:
    - a round trip of `{"a":1}` produces bytes `00 00 00 07` + `{"a":1}`;
    - a length of 0 or 65 537 throws `ProtocolException`.
  - `PairingCodeTest`:
    - `parse("ReelDirector-v1:AAECAwQFBgcICQoLDA0ODw==")` gives bytes 0..15;
    - a 15-byte key gives null;
    - `parse("garbage")` gives null.
  - `ItemsTest`:
    - pass: `001.mp4`, `025.jpg`, `reference.bin`, `shots.json` (size 65 536);
    - fail: `026.mp4`, `000.jpg`, `001.3gp`, `shots.json` (size 65 537), size 0, an uppercase digest;
    - `Json.encodeToString(Item("ab…", "001.mp4", 5))` starts with `{"digest":`.
  - `DigestTest`:
    - the digest of an empty-safe 3-byte file `abc` is `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`;
    - `streamsLargeFile`: a 5 MiB file digests correctly. Compare against `MessageDigest` over the whole file in the test.
- [ ] **Step 2:** Run `./gradlew :core:test`. Expected: FAIL (unresolved references).
- [ ] **Step 3:** Implement. Use `javax.crypto.Mac("HmacSHA256")`.
  - The session key is `HMAC(HMAC(zero32, key), "ReelDirector-v1-session" + 0x01)`.
  - Compare proofs with `MessageDigest.isEqual`.
- [ ] **Step 4:** Run `./gradlew :core:test`. Expected: PASS.
- [ ] **Step 5:** Commit `Android core: protocol frames, session proof, items, digest`.

### Task 3: PSK TLS channel and upload

**Files:**
- Create: `core/.../protocol/PskChannel.kt`, `core/.../protocol/Wire.kt` (upload part)
- Create: `Reels/android_peer_check.py`
- Test: `core/src/test/.../protocol/InteropTest.kt`

**Interfaces:**
- Consumes: Task 2.
- Produces:
  - `object PskChannel`:
    - `fun open(socket: Socket, key: ByteArray): Duplex`, where `class Duplex(val input: InputStream, val output: OutputStream) : Closeable`;
    - it uses BC `TlsClientProtocol` with a `PSKTlsClient(BcTlsCrypto(SecureRandom()), BasicTlsPSKIdentity("ReelDirector-v1", key))`;
    - `getSupportedVersions()` returns TLS 1.2 only;
    - `getCipherSuites()` returns `intArrayOf(CipherSuite.TLS_PSK_WITH_AES_128_GCM_SHA256)`.
  - `object Wire`:
    - `fun upload(channel: Duplex, key: ByteArray, folder: File, progress: (sent: Long, total: Long) -> Unit = { _, _ -> }, cancelled: () -> Boolean = { false }): Long`. It returns the bytes sent this session.
    - `upload` sends the items sorted by name. For each item it reads the resume offset as a JSON number, checks it is within `0..size`, and streams from that offset. It then requires the frame `"saved"`.
    - `class CancelledException : IOException`.
- Harness `Reels/android_peer_check.py`:
  - CLI: `--root DIR --key-hex HEX --mode upload|return|review|fixture [--movie FILE…]`;
  - binds `127.0.0.1:0` and prints `PORT <n>` on stdout, flushed;
  - serves one connection with `linux_peer.context` + `authenticate` + `accept` or `offer`;
  - prints a final JSON line: `{"saved": "<Reel-folder>"}` or `{"error": "<Type>"}`;
  - `--mode fixture DIR` writes `001.mp4` (FFmpeg `testsrc2`, 1 s, 180×320) and `002.jpg`;
  - the code reuses `linux_peer` functions and never edits them.
- The test helper launches `System.getenv("PEER_PYTHON") ?: "python3.13"` with the working directory `Reels/`. It uses `Assume.assumeTrue` when that Python lacks `ssl.HAS_PSK`.

- [ ] **Step 1: Write failing tests:**
  - `InteropTest.uploadsPackageToLinuxPeer`:
    1. Create a fixture with the harness.
    2. Add `shots.json` = `[{"effect":"cut","file":"001.mp4","seconds":0.5,"start":0.1},{"effect":"cut","file":"002.jpg","seconds":1.0,"start":0.0}]`.
    3. Add `directions.json` = `[]`.
    4. Upload.
    5. Assert the harness prints `saved`, and the saved folder holds byte-identical `001.mp4` and `002.jpg`.
  - `wrongKeyFailsCleanly`: the client key differs, so `upload` throws `AuthException` or `IOException` within 10 s, and the harness prints `error`.
- [ ] **Step 2:** Run `./gradlew :core:test --tests '*InteropTest*'`. Expected: FAIL.
- [ ] **Step 3:** Implement `PskChannel`, `Wire.upload` and the harness.
- [ ] **Step 4:** Run with `PEER_PYTHON=python3.13`. Expected: PASS. Also confirm `cd Reels && python3 -m unittest test_linux` still passes.
- [ ] **Step 5:** Commit `Android core: TLS-PSK channel and upload, interop with linux_peer`.

### Task 4: Resume, return and review

**Files:**
- Modify: `core/.../protocol/Wire.kt`, `Reels/android_peer_check.py`
- Test: `core/src/test/.../protocol/InteropTest.kt`, `ReturnTest.kt`

**Interfaces:**
- Produces:
  - `fun download(channel: Duplex, key: ByteArray, folder: File, progress: (Long, Long) -> Unit = { _, _ -> }): File`:
    - sends `"return-v1"`, receives a `Movie` and calls `check()`;
    - partial file `<digest>.partial`, result `<digest>.mp4`;
    - if the result exists with a matching digest, send `size` and then `"verified"`;
    - if the partial is longer than `size`, truncate it to 0;
    - on a digest mismatch, delete the partial and throw `ProtocolException("damaged")`;
    - rename only after verification, then send `"verified"`.
  - `fun review(channel: Duplex, key: ByteArray, folder: File, progress: (Long, Long) -> Unit): List<Pair<String, File>>`:
    - sends `"review-v1"` and requires 1–4 variants with looks from the allowed set;
    - writes `<digest>.look` containing the look name next to each mp4.

- [ ] **Step 1: Write failing tests:**
  - `resumesAfterInterruptedUpload`:
    1. The first harness run uses a 300 KB fixture video. The client passes `cancelled = { sent >= 100_000 }` and gets `CancelledException`. The phone dropping mid-send leaves the server's partial cache exactly as a Wi-Fi drop would.
    2. The second run uses the same `--root` and a new key. Its first offset for `001.mp4` is ≥ 100000 and the upload succeeds.
    3. The saved file is byte-identical.
  - `downloadsReturn`: harness `--mode return --movie f.mp4`; the result equals the file and is named `<digest>.mp4`.
  - `reviewsThreeLooks`: three movies; the looks are `travel`, `adventure` and `cinematic`.
  - `ReturnTest` (piped fake server, no Python):
    - an existing verified file means the client sends `size` and `"verified"` without reading bytes;
    - an oversize partial means the client sends offset 0;
    - a corrupted payload means `ProtocolException` and no partial file remains.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. The harness modes `return` and `review` call `linux_peer.offer(stream, path or {look: path})`.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit `Android core: resumable upload, single return and review`.

### Task 5: Package staging

**Files:**
- Create: `core/.../pkg/PackageStager.kt`
- Test: `core/src/test/.../pkg/PackageStagerTest.kt`

**Interfaces:**
- Produces:
  - `interface ShotSource { val isVideo: Boolean; val displayName: String; val mimeType: String; fun open(): InputStream }`;
  - `fun interface JpegEncoder { fun toJpeg(input: InputStream, out: OutputStream) }`;
  - `data class Shot(val source: ShotSource, val start: Double, val seconds: Double)`;
  - `data class Cue(val offset: Double, val seconds: Double, val shot: Int, val suggestion: String)`, with properties in alphabetical order;
  - `class PackageStager(private val parent: File, private val jpeg: JpegEncoder)`:
    - `fun stage(shots: List<Shot>, directions: List<Cue> = emptyList(), brief: String? = null, reference: ShotSource? = null): File`;
    - it returns a new folder `Reel-<uuid>` under `parent` and deletes that folder if anything throws.
  - `class UnsupportedShotException(val index: Int, val displayName: String) : IOException`.
- Rules:
  - video extension from `displayName` (lowercased) must be `mp4`, `mov` or `m4v`, else `UnsupportedShotException`;
  - photo: `image/jpeg` is copied raw, anything else goes through `jpeg.toJpeg`;
  - there must be 2–25 shots, else `IllegalArgumentException`;
  - `reference` is copied to `reference.bin`.

- [ ] **Step 1: Write failing tests:**
  - **names:** a video `a.MP4` + a photo `b.jpg` give the files `001.mp4` and `002.jpg`;
  - **exact `shots.json`:** `[{"effect":"cut","file":"001.mp4","seconds":0.5,"start":0.25},{"effect":"cut","file":"002.jpg","seconds":2.0,"start":0.0}]`;
  - **directions:** `directions.json` is `[]` when empty;
  - **brief:** `brief.json` is absent when the brief is `"  "`, and is `{"text":"sunset"}` for `" sunset "`;
  - **HEIC photo:** a photo with mime `image/heic` goes through the encoder;
  - **unsupported video:** `clip.3gp` throws `UnsupportedShotException(index=0)`, and no `Reel-*` folder remains;
  - **too few shots:** 1 shot throws;
  - **`copiesByStreaming`:** a 5 MiB video copies byte-identically from a stream that returns at most 8 KiB per read.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. `seconds` and `start` are encoded as JSON doubles.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit `Android core: package staging matching iPhone Transfer.stage`.

### Task 6: Drafts

**Files:**
- Create: `core/.../draft/Draft.kt`, `core/.../draft/DraftStore.kt`
- Test: `core/src/test/.../draft/DraftEditorTest.kt`, `DraftStoreTest.kt`

**Interfaces:**
- Produces:
  - `@Serializable data class Mark(val uri: String, val isVideo: Boolean, val duration: Double, val keep: Boolean = true, val start: Double = 0.0, val seconds: Double)`;
  - `@Serializable data class Draft(val id: String, val name: String, val marks: List<Mark>, val brief: String? = null, val modified: Long)`;
  - `class DraftEditor(initial: Draft)`:
    - `val draft: Draft`;
    - `fun move(from: Int, to: Int)`, `fun setKeep(i: Int, keep: Boolean)`, `fun trim(i: Int, start: Double, seconds: Double)`;
    - `fun undo(): Boolean`, `fun redo(): Boolean`;
    - `fun kept(): List<Mark>`.
  - `class DraftStore(dir: File)`:
    - `fun save(d: Draft)`, writing atomically through a temp file and rename;
    - `fun list(): List<Draft>`, newest first, skipping unreadable files and counting them in `unreadable: Int`;
    - `fun delete(id: String)`.
- Trim rules:
  - video: `start` is clamped to `0..duration-0.1`, and `seconds` to `0.1..duration-start`;
  - photo: `start` is always 0, and `seconds` is clamped to `0.5..10.0`;
  - the default photo `seconds` is 2.0.

- [ ] **Step 1: Write failing tests:**
  - **clamps:** `trim(0, 9.95, 5.0)` on a 10 s video gives `start = 9.9`, `seconds ≈ 0.1`;
  - **undo/redo:** `move` then `undo` restores the order; `redo` reapplies it; a new edit clears redo;
  - **keep:** `kept()` excludes `keep = false`;
  - **store:** save, then list round-trips; a corrupt file is skipped and counted.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5:** Commit `Android core: drafts with undo and trim rules`.

### Task 7: Gallery pick, review and trim screens

**Files:**
- Create: `app/.../media/MediaStoreShot.kt`, `app/.../ui/Projects.kt`, `ui/Review.kt`, `ui/Trim.kt`
- Modify: `MainActivity.kt`, `AndroidManifest.xml` (`READ_MEDIA_VIDEO`, `READ_MEDIA_IMAGES`, `READ_MEDIA_VISUAL_USER_SELECTED`, and `READ_EXTERNAL_STORAGE` with `maxSdkVersion="32"`)
- Test: `app/src/test/.../media/MediaStoreShotTest.kt`

**Interfaces:**
- Consumes: `ShotSource`, `JpegEncoder`, `Draft`, `DraftEditor`, `DraftStore`.
- Produces:
  - `class MediaStoreShot(resolver: ContentResolver, uri: Uri, displayName: String, mimeType: String, isVideo: Boolean) : ShotSource`;
  - `object BitmapJpeg : JpegEncoder`, using `ImageDecoder` and `Bitmap.compress(JPEG, 95)`;
  - `fun canSend(displayName: String, isVideo: Boolean): Boolean`, a pure function.

**Screens:**
- **Projects:** the list from `DraftStore`, with **New project**, rename and delete.
- **New project:** opens the system photo picker (`PickMultipleVisualMedia`, max 25) and creates a `Draft` whose marks hold each video's duration from `MediaMetadataRetriever`.
- **Review:** a reorderable list with drag handles, a keep switch and a thumbnail. Undo and Redo sit in the toolbar.
- **Trim:** a Media3 `ExoPlayer` preview with a range slider for in and out (out = start + seconds), and **Play selection**.

- [ ] **Step 1:** Write a failing `MediaStoreShotTest.canSend`:
  - `("VID_1.mp4", true)` is true;
  - `("x.3gp", true)` is false;
  - `("IMG.heic", false)` is true.
- [ ] **Step 2:** Run `./gradlew :app:testDebugUnitTest`. Expected: FAIL.
- [ ] **Step 3:** Implement the screens and adapters.
  - In Review, a shot that `canSend` rejects shows "Can't be sent: <name> is not MP4, MOV or M4V".
- [ ] **Step 4:** Run `./gradlew :app:testDebugUnitTest :app:assembleDebug :app:lintDebug`. Expected: PASS.
- [ ] **Step 5:** Check on a device or emulator: pick 3 items, reorder, trim one, then kill and relaunch the app. The draft is restored.
- [ ] **Step 6:** Commit `Android app: projects, gallery pick, review and trim`.

### Task 8: Send, receive and finished videos

**Files:**
- Create: `app/.../net/Discovery.kt`, `net/WifiSockets.kt`, `net/QrScanner.kt`, `session/SendSession.kt`, `session/ReceiveSession.kt`, `store/FinishedStore.kt`, `ui/Send.kt`, `ui/Receive.kt`, `ui/Finished.kt`
- Modify: `AndroidManifest.xml` (`INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, `CHANGE_WIFI_MULTICAST_STATE`, `CAMERA`)
- Test: `app/src/test/.../net/EndpointTest.kt`, `app/src/test/.../session/SendSessionTest.kt`

**Interfaces:**
- Consumes: `PackageStager`, `Wire`, `PskChannel`, `PairingCode`.
- Produces:
  - `data class Endpoint(val host: String, val port: Int)` with `companion fun parse(text: String): Endpoint?`. It accepts private IPv4 and a port in 1–65535, and nothing else.
  - `class Discovery(context)` with `fun browse(service: String): Flow<List<Pair<String, Endpoint>>>`.
  - `fun interface Connector { fun connect(e: Endpoint): Socket }`. `WifiSockets` implements it by binding to the Wi-Fi `Network` from `ConnectivityManager`, and throws `IOException("Connect to Wi-Fi first")` when Wi-Fi is absent.
  - `class SendSession(stager: PackageStager, connector: Connector)`:
    - `suspend fun send(draft: Draft, sources: List<ShotSource>, endpoint: Endpoint, key: ByteArray, progress: (Long, Long) -> Unit): Result<Long>`;
    - it always deletes the staged folder at the end;
    - it maps `AuthException` to the message "The key doesn't match this computer".
  - `class FinishedStore(dir: File)` with `fun list(): List<File>` (mp4 only, newest first), `fun delete(f: File)` and `fun saveToGallery(context, f: File)`. Saving to the gallery uses MediaStore insert into `Movies/AI Director`, only on user action.

**Screens:**
- **Send:**
  - discovered "AI Director" services, plus "Enter address";
  - "Scan QR code" (CameraX + ML Kit, runtime camera permission), or "Type key";
  - progress with **Cancel**;
  - success only after `saved`.
- **Receive:** the same discovery on `_reelreturn._tcp`, with a "Receive three looks" switch (review-v1).
- **Finished:** play (ExoPlayer), share (`FileProvider`), save to gallery, delete.

- [ ] **Step 1: Write failing tests:**
  - `EndpointTest`:
    - `parse("192.168.1.20:5000")` is OK;
    - `parse("8.8.8.8:5000")` is null;
    - `parse("10.0.0.1:0")` is null;
    - `parse("172.32.0.1:80")` is null.
  - `SendSessionTest.cleansUpOnFailure`: a fake `Connector` whose socket throws during the handshake gives a `Result.failure`, and the stager parent folder is empty afterwards.
- [ ] **Step 2:** Run the tests. Expected: FAIL.
- [ ] **Step 3:** Implement. Run the network IO on `Dispatchers.IO`. Keep the screen on during a transfer (`FLAG_KEEP_SCREEN_ON`).
- [ ] **Step 4:** Run `./gradlew :app:testDebugUnitTest :app:assembleDebug :app:lintDebug`. Expected: PASS.
- [ ] **Step 5: End-to-end check on this laptop with a real Android phone:**
  1. Run `cd Reels && python3.13 studio.py laptop` and choose **Receive and edit**.
  2. Send a 3-shot project from the phone. A new `~/Videos/AI Director/Inbox/Reel-*` holds the original files, byte-identical. Compare `sha256sum` against `adb shell sha256sum` on the phone's originals.
  3. Run `python3.13 studio.py resolve <folder>`. Import `Sources.fcpxml` in Resolve: clips show the full source length with the in and out points from the phone.
  4. Return the finished video and confirm it plays in **Finished**.
- [ ] **Step 6:** Commit `Android app: send, receive and finished videos`.

### Task 9: Docs, spec and handoff

**Files:**
- Modify: `Reels/SPEC.md`:
  - R1 now reads "phone (iPhone or Android)";
  - add R67 (Android client: same package and v1 protocol, Wi-Fi only, key never stored);
  - add R68 to R70 as one-line placeholders pointing to the design doc, marked "planned".
- Modify: `AGENTS.md`:
  - "Primary workflow" names both phones;
  - the Tests line adds `cd Android && ./gradlew :core:test :app:assembleDebug`.
- Modify: `Reels/README.md` (a short "Android" section linking the skill).
- Create: `skills/android/SKILL.md`. It covers:
  - the tool locations (`~/.local/share/jdk-21`, `~/Android/Sdk`);
  - build;
  - `adb pair` wireless install;
  - the interop test with `PEER_PYTHON`;
  - the end-to-end Resolve check from Task 8 Step 5.
- Create: `devlog/2026-12-29-android-m1.md`.

- [ ] **Step 1:** Write the doc changes.
- [ ] **Step 2:** Run `cd Reels && python3 -m unittest && bash test.sh` and `cd Android && ./gradlew :core:test :app:assembleDebug`. Expected: all pass.
- [ ] **Step 3:** Commit in one commit with the devlog. Push and open a draft PR. Replace `STATE.md` on main: PR link, verified vs not, next action (M2 plan), and release the claim.
