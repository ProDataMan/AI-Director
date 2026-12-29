# Android M2 · On-Phone Render Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** **Make video** on the phone turns the reviewed draft into a vertical 1080 × 1920, 30 fps H.264/AAC MP4 with no computer involved. Media3 Transformer does the normal path; a bundled LGPL FFmpeg probes sources and renders the server's extra effects.

**Architecture:**
- **Pure Kotlin in `:core`:** the probe parser, the render plan, the FFmpeg argument builder and the fade curve. All are JVM-tested; the effect filters are checked against `Reels/reel.py` itself.
- **`:app`:**
  - a Media3 Transformer composition;
  - a tiny JNI spawn shim that runs the bundled `ffmpeg` and `ffprobe` executables with the gallery file passed as an inherited descriptor (`fd:3`), so originals are never copied;
  - a render session;
  - the UI.
- **FFmpeg:** built from pinned source by `Android/ffmpeg/build.sh` with the NDK, and never committed. CI caches it.

**Tech Stack:**
- Kotlin, Compose and Media3 1.11.2 (`media3-transformer`, `media3-effect`);
- Android NDK 30.0.16248370 with CMake;
- FFmpeg 9.1, LGPL-only, arm64-v8a, shared libraries;
- JUnit 4, plus AndroidX Test for device tests.

**Spec:** [docs/superpowers/specs/2026-12-29-android-app-design.md](../specs/2026-12-29-android-app-design.md): "Role of each video engine", section A and milestone M2. Owner decision 2026-12-29: FFmpeg plays a supporting role.

## Global Constraints

- **Output:**
  - 1080 × 1920, 30 fps, H.264 video and AAC audio, in an MP4;
  - cut points within one frame (1/30 s) of the marks;
  - it lands in the app-private `Finished/` folder, and reaches the gallery only through the existing **Save** action.
- **Originals:**
  - Never modified, copied or transcoded for sending. The server package (`PackageStager`) keeps `"effect":"cut"` for every shot.
  - On-phone effects are a render-only choice stored on the draft.
- **FFmpeg licence:**
  - LGPL only: no `--enable-gpl`, no `--enable-nonfree`, no libx264 or x265;
  - shared `.so` libraries plus the `ffmpeg` and `ffprobe` programs, for **arm64-v8a only**;
  - the app shows the LGPL text and the exact source URL and version.
- **The extra effects must match the server.** Their filter strings are byte-identical to the `effects` dict in `Reels/reel.py`: `pixel`, `tiles`, `slow`, `fast`, plus `cut` (`null`) for the FFmpeg fallback. Plain cuts and fades normally go through Transformer.
- **Shared rules:**
  - frames per shot = `round(30 × seconds)`, in 1..1800;
  - photos are held for `seconds`;
  - the per-shot filter prefix is `setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,`;
  - the suffix is `,fps=30,format=yuv420p`.
- **HDR:** HLG or PQ sources are tone-mapped to SDR (Pixel 8 Pro records 10-bit HLG by default).
- **Build:** minSdk 29, and the APK ships `arm64-v8a` native code only.
- **No new permissions.** Sources open through the content URIs kept from M1.

## Review Focus

1. **A Pixel 8 Pro HDR (10-bit HLG) clip** must look like SDR, not washed out. Pinned by `ProbeTest.detectsHlgAndPq` (Task 3) and `RenderDeviceTest.hdrSourceIsToneMapped` (Task 6).
2. **Rotated portrait and landscape sources** must fill the frame upright. Pinned by `RenderDeviceTest.rotatedAndLandscapeFillUpright` (Task 6).
3. **A 60 fps or variable-frame-rate source** gives exactly 30 fps, with frame counts per shot within ±1. Pinned by `RenderDeviceTest.sixtyFpsBecomesThirty` (Task 6).
4. **Shots without audio and photos, mixed with shots that have audio,** keep one continuous audio track as long as the video, unless the draft is muted. Pinned by `RenderDeviceTest.audioSpansWholeVideo` (Task 6).
5. **Cancel, or leaving the screen mid-render,** leaves no partial file in `Finished/` and no intermediates in the cache. Pinned by `RenderDeviceTest.cancelLeavesNothing` (Task 6).

---

## File Structure

```
Android/ffmpeg/build.sh                 download FFmpeg 9.1 (sha256-pinned), configure LGPL arm64, build to ffmpeg/out/
Android/ffmpeg/LICENSE.md               LGPL notice + source URL (copied into app assets)
Android/core/src/main/kotlin/.../core/render/
  Probe.kt          ffprobe JSON -> SourceInfo
  RenderPlan.kt     marks + infos -> ordered Segments (Transformer or FFmpeg)
  FfmpegArgs.kt     argv for an effect clip, from reel.py's filters
  Fade.kt           fade-through-black brightness curve
Android/core/src/main/kotlin/.../core/draft/Draft.kt   + Mark.effect, Draft.muted, Draft.fades
Android/app/src/main/cpp/{CMakeLists.txt,spawn.c}      JNI posix_spawn with inherited fds
Android/app/src/main/kotlin/.../render/
  Native.kt         Spawn JNI + Ffmpeg/Ffprobe runners (nativeLibraryDir executables)
  Composer.kt       Segments -> Media3 Composition
  RenderSession.kt  probe -> FFmpeg intermediates -> Transformer export -> Finished/
Android/app/src/main/kotlin/.../ui/{MakeVideo.kt, About.kt}  + Review/Trim changes
Android/app/src/androidTest/kotlin/.../render/{NativeDeviceTest.kt, RenderDeviceTest.kt}
```

---

### Task 1: FFmpeg build, the gate

**Files:**
- Create: `Android/ffmpeg/build.sh`, `Android/ffmpeg/LICENSE.md`
- Modify: `Android/.gitignore` (`ffmpeg/out/`, `ffmpeg/src/`), `.github/workflows/android.yml` (install NDK, cache keyed on `hashFiles('Android/ffmpeg/build.sh')`, run `build.sh`)
- Install locally: `android --no-metrics sdk install ndk/30.0.16248370`

**Interfaces:**
- Produces: `Android/ffmpeg/out/arm64-v8a/` containing `libavcodec.so`, `libavformat.so`, `libavfilter.so`, `libavutil.so`, `libswscale.so`, `libswresample.so`, plus the executables renamed `libffmpeg_exec.so` and `libffprobe_exec.so`. The `lib…so` names make the APK packager install them into `nativeLibraryDir`, which is executable. `build.sh` prints the configure line and exits non-zero if `ffmpeg -L` (licence) mentions GPL version 2 or 3 "or later" without "Lesser".
- Configure essentials:
  - `--target-os=android --arch=aarch64 --enable-cross-compile --cc=$NDK/.../aarch64-linux-android29-clang --enable-shared --disable-static --enable-pic`;
  - `--enable-jni --enable-mediacodec --disable-doc --disable-debug --disable-network`;
  - `--disable-vulkan`;
  - `--disable-ffplay --disable-sdl2 --disable-xlib --disable-libxcb`;
  - no `--enable-gpl` and no `--enable-nonfree`.

- [ ] **Step 1:** Install the NDK, write `build.sh` (download `https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz`, check its sha256 against the published `.sha256`, extract to `ffmpeg/src/`), and run it. Expected: the `out/arm64-v8a/` files exist, and `file libffmpeg_exec.so` reports `ELF 64-bit … ARM aarch64 … pie executable`.
- [ ] **Step 2 (device gate; needs USB debugging):**
  1. `adb push out/arm64-v8a /data/local/tmp/ff`.
  2. Run `adb shell 'cd /data/local/tmp/ff && LD_LIBRARY_PATH=. ./libffmpeg_exec.so -f lavfi -i testsrc2=s=1080x1920:r=30:d=2 -c:v h264_mediacodec -ndk_codec 1 -b:v 8M /data/local/tmp/gate.mp4'`, then probe the result with `./libffprobe_exec.so`.
  3. Expected: `codec_name=h264`, 1080x1920, 60 frames.
  4. **If h264_mediacodec fails,** add a ledger Ruling and switch to `--enable-libopenh264`, built from pinned openh264 source (BSD-2, LGPL-compatible). The encoder name becomes `libopenh264` everywhere below.
- [ ] **Step 3:** Run `bash -n`, then run `build.sh` twice. The second run is a no-op (it checks a stamp file).
- [ ] **Step 4:** Commit `Android: reproducible LGPL FFmpeg build for arm64`.

### Task 2: Spawn shim and runners

**Files:**
- Create: `app/src/main/cpp/CMakeLists.txt`, `app/src/main/cpp/spawn.c`, `app/src/main/kotlin/.../render/Native.kt`
- Modify: `app/build.gradle.kts`:
  - `externalNativeBuild { cmake { path = "src/main/cpp/CMakeLists.txt" } }`;
  - `ndkVersion = "30.0.16248370"`;
  - `ndk { abiFilters += "arm64-v8a" }`;
  - `sourceSets["main"].jniLibs.srcDir("../ffmpeg/out")`;
  - `packaging.jniLibs.useLegacyPackaging = true`;
  - androidTest dependencies.
- Test: `app/src/androidTest/kotlin/.../render/NativeDeviceTest.kt`

**Interfaces:**
- Produces:
  - `object Spawn { external fun run(argv: Array<String>, fds: IntArray, timeoutMs: Long): IntArray }`. It returns `[exitCode, signal]`. stderr goes to a pipe whose last 8 KiB are kept, and `Spawn.lastError(): String` returns that tail.
    - `fds[i]` becomes child fd `3 + i` through `posix_spawn_file_actions_adddup2`.
    - A timeout kills the child with SIGKILL.
    - `Spawn.cancel()` kills the running child. One child at a time; this is guarded.
  - `class Ffmpeg(context: Context)`:
    - `fun ffmpeg(args: List<String>, fds: List<ParcelFileDescriptor> = emptyList(), timeoutMs: Long = 600_000): String`, which returns stderr and throws `IOException(tail)` on a non-zero exit;
    - `fun ffprobeJson(fd: ParcelFileDescriptor): String`, which runs `-v error -show_streams -show_format -of json fd:3`;
    - executables come from `context.applicationInfo.nativeLibraryDir`, with `LD_LIBRARY_PATH` set to the same directory.

- [ ] **Step 1: Write the failing device tests:**
  - `NativeDeviceTest.versionRuns`: `ffmpeg(listOf("-version"))` contains `ffmpeg version 9.1` and `--disable-network`, and does not contain `enable-gpl`;
  - `probesInheritedFd`:
    1. Generate a 1 s 1080×1920 clip into `cacheDir` with `ffmpeg -f lavfi -i testsrc2=...`.
    2. Open it as a `ParcelFileDescriptor`.
    3. The `ffprobeJson` output contains `"width": 1080`.
- [ ] **Step 2:** Run `./gradlew :app:connectedDebugAndroidTest --tests '*NativeDeviceTest*'`. Expected: FAIL (`Spawn` is unresolved).
- [ ] **Step 3:** Implement `spawn.c` (about 80 lines: `posix_spawn`, `adddup2`, a pipe for stderr, `waitpid` with a poll loop for the timeout) and `Native.kt`.
- [ ] **Step 4:** Run the same command. Expected: PASS on the Pixel 8 Pro.
- [ ] **Step 5:** Commit `Android: spawn bundled ffmpeg with inherited descriptors`.

### Task 3: Probe parsing

**Files:**
- Create: `core/.../render/Probe.kt`
- Test: `core/src/test/.../render/ProbeTest.kt`, plus fixtures in `core/src/test/resources/probe/*.json`. Generate the fixtures once with desktop ffprobe from ffmpeg-made samples: HLG HEVC 10-bit, rotated −90, 60 fps, a JPEG, and no audio. Commit only the JSON.

**Interfaces:**
- Produces:
  - `data class SourceInfo(val width: Int, val height: Int, val rotation: Int, val fps: Double, val variableRate: Boolean, val hdr: Boolean, val hasAudio: Boolean, val codec: String, val duration: Double)`;
  - `object Probe { fun parse(json: String): SourceInfo }`. It picks the first video stream that isn't an `attached_pic`, like `phone_export.probe`, and throws `IllegalArgumentException("No video")` when there is none.
  - **Field rules:**
    - `rotation` comes from `side_data_list[].rotation`, normalised to 0, 90, 180 or 270;
    - `hdr` is `color_transfer in {smpte2084, arib-std-b67}`;
    - `variableRate` is `r_frame_rate != avg_frame_rate`;
    - `fps` comes from `avg_frame_rate`.

- [ ] **Step 1: Write the failing tests.**
  - `ProbeTest.detectsHlgAndPq`: the HLG fixture gives `hdr == true`, and the SDR one gives false.
  - `readsRotation`: −90 gives 270.
  - `readsSixtyAndVfr`.
  - `photoHasNoAudio`.
  - `skipsAttachedPicture`.
- [ ] **Step 2:** Run `./gradlew :core:test --tests '*ProbeTest*'`. Expected: FAIL.
- [ ] **Step 3:** Implement with `kotlinx.serialization.json`.
- [ ] **Step 4:** Run it again. Expected: PASS.
- [ ] **Step 5:** Commit `Android core: ffprobe parsing`.

### Task 4: Effects, render plan, FFmpeg args and fade curve

**Files:**
- Modify: `core/.../draft/Draft.kt`:
  - `Mark.effect: String = "cut"`;
  - `Draft.muted: Boolean = false`, `Draft.fades: Boolean = false`;
  - `DraftEditor.setEffect(i, effect)` (accepts only `EFFECTS`), `setMuted`, `setFades`.
- Create: `core/.../render/RenderPlan.kt`, `FfmpegArgs.kt`, `Fade.kt`
- Test: `core/src/test/.../render/RenderPlanTest.kt`, `FfmpegArgsTest.kt`, `FadeTest.kt`, plus `DraftEditorTest` additions

**Interfaces:**
- Produces:
  - `val EFFECTS = listOf("cut", "pixel", "tiles", "slow", "fast")`;
  - `val REEL_FILTERS: Map<String, String>`, holding the five strings for cut, pixel, tiles, slow and fast, copied from `reel.py`;
  - `sealed interface Segment { val index: Int; val frames: Int }`, where:
    - `data class Plain(index, frames, val start: Double, val isVideo: Boolean)` renders in Transformer;
    - `data class Effect(index, frames, val start: Double, val isVideo: Boolean, val effect: String)` renders in FFmpeg to an intermediate clip.
  - `fun plan(marks: List<Mark>): List<Segment>`. It uses kept marks only; `frames = round(30 × seconds)`, which must be in 1..1800, otherwise `IllegalArgumentException`.
  - `fun effectArgs(seg: Effect, encoder: String, out: String): List<String>`:
    - video: `-ss <start> -i fd:3`;
    - photo: `-loop 1 -framerate 30 -i fd:3`;
    - then `-an -vf <prefix + filter + suffix> -frames:v <frames> -c:v <encoder> -b:v 12M -y <out>`.
  - `object Fade { fun brightness(tUs: Long, durationUs: Long, frames: Int = 8): Float }`. It is 0 at a shot's first frame, rises linearly to 1 by frame 8, stays at 1, then falls to 0 over the last 8 frames.

- [ ] **Step 1: Write the failing tests.**
  - `FfmpegArgsTest.filtersMatchReelPy`: read `$REELS_DIR/reel.py`, extract the `effects = {…}` block with a regex, and assert each of the five values equals `REEL_FILTERS[key]` exactly.
  - `videoArgs` asserts the full argv for `Effect(0, 45, 1.25, true, "slow")` with `h264_mediacodec`.
  - `photoArgs` uses `-loop 1 -framerate 30`.
  - `RenderPlanTest`:
    - frames for 1.5 s is 45;
    - dropped marks are skipped;
    - a `cut` mark gives `Plain` and a `pixel` mark gives `Effect`;
    - 61 s throws.
  - `FadeTest`: `brightness(0, …)` is 0; frame 4 is 0.5 within 1e-3; mid-shot is 1; the last frame is 0.
  - `DraftEditorTest.setEffectRejectsUnknown`.
  - `PackageStagerTest.stagedShotsStayCut`: a draft with a `pixel` mark still stages `"effect":"cut"`.
- [ ] **Step 2:** Run `./gradlew :core:test`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `./gradlew :core:test`. Expected: PASS, with no other test changed.
- [ ] **Step 5:** Commit `Android core: render plan and reel.py-identical effect args`.

### Task 5: Media3 composition

**Files:**
- Create: `app/.../render/Composer.kt`
- Modify: `app/build.gradle.kts` (add `media3-transformer` and `media3-effect`)
- Test: `app/src/test/.../render/ComposerTest.kt` (JVM; it inspects the built `Composition` objects only)

**Interfaces:**
- Consumes: `Segment` and `Fade`.
- Produces: `fun compose(items: List<Pair<Segment, Uri>>, muted: Boolean, fades: Boolean, hdr: Boolean): Composition`.
  - It builds one `EditedMediaItemSequence` with `experimentalSetForceAudioTrack(true)`.
  - Each item:
    - video: `ClippingConfiguration` from `start` to `start + frames/30`;
    - photo: `setDurationUs(frames × 1_000_000 / 30)` and `setFrameRate(30)`;
    - `setRemoveAudio(muted)`.
  - Video effects are `Presentation.createForWidthAndHeight(1080, 1920, LAYOUT_SCALE_TO_FIT_WITH_CROP)` and `FrameDropEffect.createDefaultFrameDropEffect(30f)`. When `fades` is on, add an `RgbMatrix` that scales by `Fade.brightness`.
  - The composition uses `HDR_MODE_TONE_MAP_HDR_TO_SDR_USING_OPEN_GL` when `hdr`.
- `fun transformer(context): Transformer` uses video `MimeTypes.VIDEO_H264` and audio `MimeTypes.AUDIO_AAC`.

- [ ] **Step 1: Write the failing tests.**
  - `ComposerTest.clipsVideoToMarks`: start 1.25 s, 45 frames gives clipping of 1 250 000 to 2 750 000 µs.
  - `holdsPhotos`: 60 frames gives a duration of 2 000 000 µs.
  - `mutedRemovesAudio`.
  - `hdrTurnsOnToneMapping`.
- [ ] **Step 2:** Run `./gradlew :app:testDebugUnitTest --tests '*ComposerTest*'`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it again. Expected: PASS.
- [ ] **Step 5:** Commit `Android app: Media3 composition for the basic video`.

### Task 6: Render session

**Files:**
- Create: `app/.../render/RenderSession.kt`
- Test: `app/src/androidTest/.../render/RenderDeviceTest.kt`

**Interfaces:**
- Consumes: `Ffmpeg`, `Probe`, `plan`, `effectArgs`, `compose` and `transformer`.
- Produces: `class RenderSession(context: Context, finished: File, cache: File)` with `suspend fun render(draft: Draft, progress: (Float) -> Unit): Result<File>`.
  - Steps:
    1. Probe every kept source through `ffprobeJson`.
    2. Render the `Effect` segments with FFmpeg into `cache/render-<uuid>/NNN.mp4`. Each becomes a `Plain` video item with start 0.
    3. Export with Transformer to `cache/render-<uuid>/out.mp4`.
    4. Move the result to `finished/<uuid>.mp4`.
    - **Fallback:** if the export fails with an `ExportException` caused by a decoder or format error, re-render each `Plain` video segment through FFmpeg as `Effect(…, effect = "cut")`, then export once more. If that fails too, report "Shot N can't be rendered on this phone".
  - It always deletes `cache/render-<uuid>`.
  - On cancel it calls `Spawn.cancel()` and `Transformer.cancel()`.
  - Progress is 10 % for probing, 30 % split across the effect clips, and 60 % from Transformer's `getProgress`.

- [ ] **Step 1: Write the failing device tests.** Inputs are generated on the device with the bundled FFmpeg into a test directory and inserted into MediaStore through `ContentResolver`.
  - `basicMixedProject`:
    - 25 shots, alternating 1 s video and 1 s photo;
    - output 1080×1920, `avg_frame_rate` 30/1;
    - `nb_frames` = Σ frames ± 25;
    - one audio stream.
  - `rotatedAndLandscapeFillUpright`:
    - one source generated with `-display_rotation 90`, one 1920×1080;
    - output 1080×1920;
    - the top-left 16×16 average colour of frame 1 matches the source's upright top-left within 10 %.
  - `sixtyFpsBecomesThirty`: a 60 fps 2 s source gives 60 frames ± 1.
  - `audioSpansWholeVideo`: an audio source, a silent source and a photo give an audio duration within 0.1 s of the video's; `muted = true` gives no audio stream.
  - `hdrSourceIsToneMapped`:
    - the source is encoded with `-c:v hevc_mediacodec`, 10-bit, `-color_trc arib-std-b67 -color_primaries bt2020`;
    - the output `color_transfer` is not HLG or PQ.
    - If the device encoder can't make 10-bit HLG, `assumeTrue` and record it.
  - `effectShotUsesFfmpeg`: a `pixel` shot gives frames identical in count to its marks ± 1.
  - `fallsBackToFfmpeg`: a source Transformer can't decode (an MPEG-4 Part 2 video in MP4, made with FFmpeg's `mpeg4` encoder; if this device's decoder handles it, `assumeTrue` and record it) still renders with the right frame count.
  - `cancelLeavesNothing`: cancel at 20 %; `finished/` has no new file and `cache/render-*` is gone.
- [ ] **Step 2:** Run `./gradlew :app:connectedDebugAndroidTest --tests '*RenderDeviceTest*'`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run it again. Expected: PASS on the Pixel 8 Pro. Record the 25-shot render time in the devlog.
- [ ] **Step 5:** Commit `Android app: on-phone render session`.

### Task 7: UI

**Files:**
- Create: `app/.../ui/MakeVideo.kt`, `app/.../ui/About.kt`, `app/src/main/assets/LICENSE-FFmpeg.md` (copied from `ffmpeg/LICENSE.md` by a Gradle `copy` task)
- Modify: `ui/Review.kt`, `ui/Trim.kt`, `MainActivity.kt` (screens `MakeVideo(id)` and `About`), `ui/Projects.kt` (an About link)
- Test: `app/src/test/.../ui/MakeVideoStateTest.kt`

**Interfaces:**
- Consumes: `RenderSession` and `DraftEditor.setEffect/setMuted/setFades`.
- Produces: `class MakeState { working; progress; status; result: File?; fun run(scope, block): Job }`. It is the `PairState.run` pattern: it always releases on cancel.

**Screens:**
- **Review:** "Mute original audio" and "Fade through black" switches, and a **Make video** button next to **Send to computer**, enabled for 2–25 kept shots.
- **Trim:** an effect chooser (Cut, Pixelate, Tiles, Slow, Fast) with the note "Phone video only. The computer always gets your full originals."
- **Make video:** progress, **Cancel** and back held while working. The result plays, and offers Save to gallery and Share through the existing `FinishedStore`.
- **About:** the app version, plus the FFmpeg version, LGPL text and source URL.

- [ ] **Step 1:** Write the failing `MakeStateTest.cancelResets` and `successKeepsResult`.
- [ ] **Step 2:** Run `./gradlew :app:testDebugUnitTest`. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `./gradlew :app:testDebugUnitTest :app:assembleDebug :app:lintDebug`. Expected: PASS.
- [ ] **Step 5:** On the Pixel 8 Pro, check:
  1. Pick 4 items, including one HDR camera clip.
  2. Set one shot to Pixelate and turn on fades.
  3. Make the video, then play and save it.
  - Expected: it plays upright, isn't washed out, and appears in Movies/AI Director.
- [ ] **Step 6:** Commit `Android app: Make video, effects and About`.

### Task 8: Size, docs and handoff

**Files:**
- Modify: `Reels/SPEC.md` (R68 changes from "Planned" to its implemented text), `skills/android/SKILL.md` (NDK, `ffmpeg/build.sh`, device tests), `Android/app/build.gradle.kts` (confirm the arm64-only APK)
- Create: `devlog/2026-12-29-android-m2.md`

- [ ] **Step 1:** Run `./gradlew :app:assembleDebug`. Then check that `unzip -l` lists only `lib/arm64-v8a/`, and record the APK size in the devlog.
- [ ] **Step 2:** Run all suites: `cd Reels && python3 -m unittest && bash test.sh`, `cd Android && PEER_PYTHON=python3.13 ./gradlew :core:test :app:testDebugUnitTest :app:assembleDebug :app:lintDebug :app:connectedDebugAndroidTest`. Expected: all pass.
- [ ] **Step 3:** Commit the docs and devlog together. Push, open a draft PR based on `feature/android-app`, replace `STATE.md` on main and release the claim.
