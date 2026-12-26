# Current state and project history

## Resume here · 2026-12-20

Active branch is `integration/social-studio-v0.2` in [draft PR #3](https://github.com/ProDataMan/AI-Director/pull/3). Use this branch instead of PR #1 or #2 for further work. Check Git history and open PRs first. The integration tree contains both original branch tips. Main was left unchanged. OBS is paused.

**Next task** — run SEATTLE.md with an updated iPhone and desktop, including the automatic three-look test and styled single return. Try a real screen recording, check beat and speed choices, inspect depth and surface fallback on Mac and test Resolve import. On the phone, attach a creative brief and a named reference recording, confirm both arrive (brief.json, reference.bin) and use **Preview instructions** before rendering. Keep OBS paused.

**Earlier acceptance still open** — run the v0.6 phone review checklist in SKILLS.md and R21–R25. Compare recommendations against manually chosen local shots. Verify a second project remembers posted exclusions. Confirm Directions.txt, markers and source handles in Resolve Free. Keep the free, offline path first. Avoid changes to OBS.

## Decisions and history

- Main at 85036c4 contained the vision and implementation plan. Separate PR #1 at 9429a2c added Swift libraries and OBS messages. The client still ignores replies. Keep it separate. Future request is live camera zoom and switching.
- 2026-12-19 · Owner chose this existing repo and prioritized Instagram creation. Initial Reels work added ReelPicker.swift, reel.py, test.sh and setup instructions. File transfer avoids tying the project to one editor or requiring Resolve Studio.
- 2026-12-19 · Added optional ranking, duplicate suppression, review UI and a v1 service. Key commits include ec41b13 for planner, 0523bcc for service and e6b4d5b for UI. Reused FFmpeg and the existing shot list. Kept Python for the testable desktop prototype and Swift for iOS. Model-neutral docs and executable tests carry context between sessions.

## Evidence

Linux, Python 3.12, FFmpeg, synthetic media only. bash test.sh passed six effects, 90 timeline frames and preview decoding. python3 -m unittest test_api passed duplicate filtering, ordering, 120 preview frames and invalid input checks. test_http passed HTTP recommendation, rendering, invalid plan and foreign origin checks. Inline JS passed node --check. YAML parsed and a sample Shot passed JSON Schema validation. Full OpenAPI conformance remains unchecked.

Browser automation could not launch because the Chromium binary was missing. No Swift compiler, iPhone library or Resolve instance was available. No personal footage was processed. No evidence yet of creative quality on real footage, correct HDR handling or successful Resolve relinking. Do not infer these from synthetic tests.

## Session log format

Append date and revision, goal and decision, affected files, test commands and results, unresolved risks, next acceptance criterion and exact starting files. Replace the resume paragraph when priorities change.

### Copy for each checkpoint

- Date, branch, base or implementation revision, status (complete / partial / blocked)
- Goal, acceptance criterion and relevant user decisions
- Changes, affected paths and rationale
- Checks run, results, failures and checks still pending
- Uncommitted work, blockers and any recovery steps
- Next action, starting file and observable success condition

## Development log

### 2026-12-19 · Cross-model checkpoints · complete

- Branch `feature/reels-handoff`, baseline `417dd4b`. The owner wants every model to preserve progress at cycle boundaries, including when context is running low.
- Expanded root AGENTS.md, added CLAUDE.md and GROK.md pointers and added this template. Keep one shared record to avoid conflicting model-specific histories.
- Compared the existing instructions and handoff with the branch and checked local document references. Documentation only. Runtime tests were not rerun. The prior device, browser and Resolve checks remain open.
- No application changes in this cycle. Resume R3 in director.py and index.html. Show the selected frame after trimming and reject requests outside the media folder.

### 2026-12-19 · R3 visual review and plan reload · implemented, browser check pending

- Branch feature/reels-handoff, base 51dfd87. PR #1 remains separate and OBS is paused. No merge requested.
- director.py and index.html add on-demand JPEG thumbnails and validated plan restore without reranking. Updated test_http.py, openapi.yaml, README.md, SPEC.md and SKILLS.md.
- Before and after changes, python3 -m unittest test_api test_http and bash test.sh passed on synthetic media. Expanded coverage includes two different video times, a still, invalid times, traversal, symlinks, missing files, unsupported media, duplicate ordering and defaults. Inline JS passed node --check and YAML parsed with four paths.
- Browser interaction and layout still unverified because the local Chromium executable is absent. Resume with SKILLS.md as described above. No source media or user plans committed.

### 2026-12-19 · Social Media Studio integration · cloud checks complete

- Started from c9b5ded and 9429a2c on integration/social-studio-v0.2. Merged histories at ad14448. Retained Swift status and Reels navigation in root README.md. No changes to live OBS. Work stayed in GitHub and cloud scratch.
- ea7e659 introduced stories.py, Start.command, server and browser changes, HTTP range playback, storyboard tests and .github/workflows/reels.yml. bf2a69a added Install.command, optional VisionLabels.swift, fallback tests and API v1.2. See SPEC.md and SKILLS.md for decisions and repeatable checks.
- Local baseline passed. Updated a stale heading assertion after renaming the UI. Final python3 -m unittest -v passed five tests, bash test.sh passed six effects and 90 frames. Three synthetic previews decoded. Node syntax and YAML parsing passed.
- [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50552557011) and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50552556832) passed for bf2a69a. Chrome covered narrow width, trim, keyboard reorder, switch persistence, three preview metadata loads and plan reload. Hosted macOS checked script syntax and executable modes, type-checked the iOS picker and returned a label array for synthetic JPEG input. This does not measure semantic accuracy.
- Mac Finder installation and launch, Safari, actual iPhone selection, real photos, HDR and Resolve import remain untested. No personal media, user devices or cloud AI credentials were used. No automatic publishing or scheduling. Resume at issue #4 or offline #5 above.

### 2026-12-19 · iPhone-primary design correction · cloud implementation complete

- Branch integration/social-studio-v0.2 from 02e8193. Owner clarified that discovery, suggestions, ordering, deselection and clip timing belong on the phone before near-device wireless transfer. Previous manual picker and desktop-first assumptions are superseded.
- 7b2b167 adds the iOS 18 Xcode app, PhotoKit and Vision ranking, review and trim controls and selected-media sharing. e3ef2cf adds PackageWriter.swift, CheckPackage.swift, Mac handoff import, browser coverage and automatic loading without rescoring. The system share sheet supports AirDrop with explicit recipient selection. This is not a background proximity service.
- Updated root README.md and AGENTS.md, Reels README.md, SPEC.md, SKILLS.md and openapi.yaml v1.3. Keep the fallback desktop app and API portable.
- Five local unittest cases passed, bash test.sh decoded all six effects, YAML parsed with seven endpoints. [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50553340957) built the full app for iOS Simulator, checked the Swift ZIP against Python using placeholder files, and ran the browser test including saved-plan startup. [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50553340907) passed. No MacBook or camera roll access was used.
- Remaining risks include physical Photos access, real trim accuracy, memory and disk pressure, AirDrop cancellation, unsigned device deployment and Resolve import. The iPhone currently scans the latest 100 authorized items in a range. Edits are in memory until shared. No hardware claims. Follow R13 next.

### 2026-12-19 · Non-destructive phone marks and Resolve handles

- integration/social-studio-v0.2, base cc91a53. The owner requires all selected videos in full. This supersedes pre-transfer trimming. The user selects a range for playback, not a shortened file.
- 5b5fe6c switched the picker and transfer to the original asset timeline and local PhotoKit video resources. The hosted Apple job built the app and tested a nonzero in point across the archive boundary. Original footage, audio and metadata outside the chosen range are shared. Allow more disk space.
- reel.py now links Reel.fcpxml to the full source for videos and keeps the old rendered timeline in Preview.fcpxml. Updated AGENTS.md, spec, setup, skills and API v1.4. Local python3 -m unittest -v passed six tests including test_handles.py with two nonzero selections on a six-second 60 fps source and audio. bash test.sh passed. YAML parsed.
- Next use SKILLS.md with real local footage. Signed iOS deployment, actual AirDrop, variable frame rates, nonzero timecode, portrait orientation, speed effects and Resolve handle extension still need device validation. Do not delete or move the extracted source folder after rendering.

### 2026-12-19 · v0.4 iPhone drafts, timeline and playback

- Base c209351 on integration/social-studio-v0.2. Owner requested resumable projects, a non-destructive timeline and full iPhone playback. The Mac can validate Resolve independently. GitHub-hosted runners were used, with no access to personal devices or media.
- 16555e1 added Draft.swift, CheckDraft.swift, DirectorApp.swift project library, ReelPicker.swift editor, Playback.swift, project membership and Apple CI. Metadata saves locally. Undo is session-only. 8faf940 bounded the source cache, handled player end notifications and added resolve_fixture.py, ResolveCheck.command and test_resolve_fixture.py. README.md, SKILLS.md and SPEC.md describe checks and limitations.
- Local python3 -m unittest passed seven tests and bash test.sh passed six effects. Cloud tests do not prove phone playback, on-device permission recovery or Resolve import. Local Mac users should update from the latest integration branch before running the fixture. No live Mac process was started.
- Verified 8faf940 with [Reels workflow](https://github.com/ProDataMan/AI-Director/actions/runs/50566208486) and [Swift workflow](https://github.com/ProDataMan/AI-Director/actions/runs/50566208420). Both passed, including the simulator build, draft round trip, Python, Chrome and ZIP interoperability checks. Proceed to physical checks listed above.

### 2026-12-19 · Free iPhone creative tools

- Base 3aa9d7c on integration/social-studio-v0.2. Owner wants free options first. No paid cloud models, private media, distribution enrollment, third-party subscriptions or Studio-only automation. Standard public repository runners only.
- Creative.swift, Draft.swift, CheckDraft.swift and project membership add keyword matching, duration, labeling profiles, three independent mark sets, manual feedback, shot notes, template copy, date planning and posted exclusions. ReelPicker.swift, DirectorApp.swift and Transfer.swift expose the workflow and export anonymous shot-number cues. reel.py and test_directions.py preserve cues on reorder. Local preferences and prompts stay on the phone.
- Initial builds exposed Swift inference timeouts in ranking and a fixture. Replaced both chains with explicitly typed loops. 979dc52 passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50574309612) and Swift builds. Local python3 -m unittest ran eight passing tests, bash test.sh passed all six effects. c144149 added a hosted-only simulator smoke check. Runtime behavior, creative quality on real content and Resolve import are separate checks.
- Scope limits include 100 recent eligible items in the chosen dates, coarse topic matches, up to three video frames, approximate visual similarity and manual posting notes. There is no person recognition, place resolution, remote posting, scheduling service or automatic Fusion rendering. Effects remain suggestions.
- c144149 and a22fba4 launched the simulator editor but the direct Photos scan stalled before the first item. The alternate SDK exposed an unavailable screen recording subtype. 0705af1 gated it by SDK and runtime. Real PhotoKit permission behavior remains an explicit acceptance test.
- 716418c injected synthetic color stills at the planning boundary in simulator-only code. [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50576581069) and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50576581054) both passed. Logs confirmed three options saved, selected option restored and preview requested. The simulator did not test Photos discovery, physical playback, semantic accuracy, AirDrop or Resolve. No personal media or API keys were used.

### 2026-12-19 · v0.7 partial checkpoint

- integration/social-studio-v0.2 from 24a104a. Nearby.swift, Receiver.swift, Receive.command, SendView.swift, Transfer.swift, ReelPicker.swift, plist and project settings add approved foreground transfer alongside AirDrop. Portrait.swift exports two still layers. audio_tools.py adds onset CSV and optional local subtitle generation.
- Local python3 -m unittest passed 10 tests including a stub subtitle CLI. bash test.sh decoded six edits. Hosted macOS at 89596ab generated both PNGs and reached the third transfer after waiting for a nonzero port. The identical resend check failed. Canonicalize JSON key order on both fixtures and phone to keep hashes stable. Recheck CI including Xcode before device testing.
- No real phone, Wi-Fi, physical playback, Resolve, person-edge quality or Whisper model validation. No paid features or OBS changes. See README and R26–R28. Next verify hosted tests and run the device checklist.

- 65b6705 passed identical resend but unexpectedly accepted the wrong key on hosted macOS. Disable session resumption and tickets, require mutual proof before sharing any project details, and repeat the negative test. Prefer AirDrop pending verification.

### 2026-12-19 · v0.7 verified code checkpoint

- On integration/social-studio-v0.2, 55ed93c passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50590855666) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50590855651). The previous wrong-key failure was fixed in the tested flow. The cause was not independently isolated. Both sides now require fresh session proofs and disable TLS resumption. Keep both ends on the same revision.
- Verified hosted macOS receiver resume from seeded partial bytes, changed timing, identical resend and wrong-key rejection. Synthetic image produced both PNGs. Xcode simulator build, injected planner smoke, archive importer, Python, effect renders and browser checks passed. No changes to HTTP v1.
- Next run the README physical iPhone test with non-sensitive local assets. Verify Bonjour discovery, wrong key and actual interruption on Wi-Fi with both devices awake. AirDrop remains the fallback. Check full audio and handles in Resolve Free. Still outstanding are real speech accuracy, real subject edges and video subject tracking. No unattended background transfers.

### 2026-12-19 · v0.8 implementation
- Base de93cd3 on integration/social-studio-v0.2. Baseline 10 tests and six effects passed. Receiver QR and optional iPhone VisionKit scanning retain explicit approval. Portrait.swift gains ordered PNG sequences, moving titles and smoothed vertical follow. Check hosted tests, add desktop render commands and verify device behavior later.

- 065c98d failed terminal QR raster validation. 2dd2747 uses RGBA bytes and passed the hosted receiver and Xcode build. Finish.command, finish.py and test_finish.py add montage, music, separate collage, subtitles, moving title, vertical crop and foreground movie creation. Local synthetic tests cover frame counts, audio, ASS, timing and original preservation. No HTTP changes. Verify latest CI before device acceptance. This is a development preview.

### 2026-12-19 · v0.8 verified development checkpoint

- 00b5b69 on integration/social-studio-v0.2 passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50592207576) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50592207526). Local python3 -m unittest ran 14 passing tests. bash test.sh passed all six effects. The hosted simulator exercised the injected planner path. Mac Vision wrote synthetic layers. Linux FFmpeg separately verified encoding using stand-in layers. Five-shot transition output preserved 75 frames and source bytes.
- Next test QR readability, actual Wi-Fi transfer and Photos on the iPhone, then Finish.command file dialogs, combined Vision and FFmpeg on real footage, subtitle timing and Resolve Free import. No physical devices were operated. Music onset matching and word timing are estimates. Automated tests do not measure tracking quality. Preserve the original-linked edit and keep OBS paused.

### 2026-12-19 · v0.9 implementation checkpoint

- From 03b8f5d on integration/social-studio-v0.2. Local baseline passed 14 tests and six effects. social.py, director.py and index.html add optional local delivery copies and covers using rendered shots. test_social.py passed two tests locally. browser_check.py adds a mobile-width export and download test. Check hosted results and API documentation before closing. Real-device checks remain open.

- d33b321 passed hosted browser checks, including mobile width and a cover download. Local full suite passed 16 tests and six effects. Replaced the per-input zoom increment with a centered output-frame curve and added a pixel-difference assertion. Both test_social cases passed after the fix. API 1.5, README, SKILLS and R34–R37 document scope. Check latest hosted jobs before final handoff.

### 2026-12-19 · v0.9 verified checkpoint

- On integration/social-studio-v0.2, 3ceecb6 passed [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50594952644) and [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50594952914) including browser, Xcode and injected simulator checks. Local python3 -m unittest passed all 16 tests, bash test.sh decoded 90 frames for six effects, node syntax and OpenAPI YAML checks passed. No personal media, secrets or uploads. Main unchanged.
- First physical task remains the README phone project test followed by the v0.9 acceptance in SKILLS.md. Validate actual Wi-Fi, HDR, lip sync, real cover quality and Resolve on the Mac. No automatic Instagram posting or story splitting. Speed effects use rendered 30 fps frames. Separate music, portrait and caption tools still live in Finish.command.

### 2026-12-19 · v0.10 in progress

- Base 2206cd0 on integration/social-studio-v0.2. Baseline 16 tests and six effects passed. Return.command, phone_export.py and the Swift clients add one-file foreground Mac return with local playback, sharing and optional Photos save. Verify hosted loopback and Xcode, add export tests, complete Resolve handoff and check real hardware later.

- b8bda15 passed hosted authenticated return and Xcode compilation. Local test_return passed the MOV, silent ProRes and transition boundary checks. Resolve.command and resolve_edit.py add Sources, Dissolves, Cuts.csv, SRT export and a ProRes 4444 titles track. Tested actual alpha before and during the cue. phone_export.py preserves compatible H.264 video when possible. Recheck full CI and Resolve Free compatibility on a real Mac.

### 2026-12-19 · v0.10 verified development checkpoint

- faff6dd on integration/social-studio-v0.2 passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50595982415) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50595982561). Local python3 -m unittest passed 20 tests and bash test.sh decoded 90 frames across six effects. Hosted checks included Xcode build, planner simulator smoke, Chrome and local authenticated transfer in both directions. Negative key, seeded resume, duplicate, corrupt partial and exact copy checks exercised the return code. No paid services, live devices or personal media used.
- Read R38–R42, README and the v0.10 device checklist. Resolve import, manual rendering, real Wi-Fi discovery, camera scan, phone playback, Photos permission and sharing remain unverified. A simulator planner launch does not exercise the new return UI. Resolve.command and Return.command are separate Mac launchers. HTTP v1.5 unchanged. Main remains unchanged.

### 2026-12-19 · Linux core checkpoint

- From 0eb6604 on integration/social-studio-v0.2. Baseline 20 tests and six edits passed. Linux transport, queue and optional BlueZ discovery with iOS scan added. Python 3.13 local TLS round trip, wrong key and queue tests passed. Await hosted builds. Physical Bluetooth and phone interoperability untested.

- Added Debian setup, Ansible host dependencies, isolated Docker Compose worker and full-length DNxHR/PCM intermediate generation. Four Linux-specific tests passed on Python 3.13. Added hosted Swift-to-Python protocol check, pending CI.

### 2026-12-19 · v0.11 verified software checkpoint

- 41bdf5c on integration/social-studio-v0.2 passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50599091991) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50599091945). Python 3.13 ran 24 tests locally with no skips. Six effects decoded. Hosted Apple client checked both transfer directions against the Python adapter on loopback. Linux TLS tests, Chrome, Xcode and synthetic simulator passed. Setup script syntax and YAML parsing checked.
- See LINUX.md and R43–R46. Actual BlueZ advertising, iPhone scan, LAN transfer, Debian provisioning, container build, Ansible execution and Resolve import remain untested. Docker and Ansible were unavailable here. No unattended discovery, Bluetooth bulk transfer, Linux segmentation replacement or paid services. API unchanged. Main unchanged.

### 2026-12-20 · On-demand laptop workflow

- From 472b774 on integration/social-studio-v0.2. Owner prioritizes intermittent laptop sessions at home and on the road. studio.py laptop adds one-project receive and render, offline queue recovery and later return. No startup service. Existing advanced commands remain available. LINUX.md, R47 and SKILLS.md cover use.
- Python 3.13 unittest test_linux passed four baseline and five revised tests. Recovery uses a mocked renderer and checks no peer calls. Existing queue test renders synthetic footage. Real network changes, sleep and physical phone tests are outstanding. No changes to the HTTP contract.

### 2026-12-20 · Preserve server and serverless options

- Base 77a1104 on integration/social-studio-v0.2. Owner clarified that intermittent laptop use is the current priority and Linux servers remain a long-term target. SPEC R48–R53, LINUX and SKILLS record temporary clusters and serverless container jobs as alternatives. No provider chosen, infrastructure created, media uploaded or runtime changed.
- Keep the current physical laptop acceptance task. First future distributed step is a portable job manifest and local two-worker simulation with synthetic assets. The existing local file lock serializes jobs and cannot provide distributed scheduling.

### 2026-12-20 · Local portable worker prototype

- Base dba59b5 on integration/social-studio-v0.2. portable.py and studio.py add versioned content-addressed jobs, two local render slots and three-look laptop mode. See R54, LINUX and SKILLS. The API remains unchanged.
- Python 3.13 unittest ran 27 passing tests, bash test.sh passed six effects. test_portable compared two sequential and parallel synthetic looks with audio and identical video hashes after removing the original fixture. Full run times 9.55 and 5.03 seconds respectively. Cancellation and simulated lease retries passed. Laptop recovery test rerun after menu changes.
- No real wireless tests, cloud spending or deployment. Local SQLite only. Hard stops can leave orphan files. Single long edits are not divided into segments. No cloud cost projections yet.

### 2026-12-20 · Portable worker lease fencing · implementation, checks pending

- Branch integration/social-studio-v0.2, base 4dcec93. The portable manifest and two-worker prototype were already present at the branch tip despite the older handoff. Preserve laptop mode and no cloud deployment.
- 46a01ec fences renewal, publication and failure updates by current token, running state and unexpired lease. ea2cbaa adds a regression for expiry and replacement. An expired worker must not revive its ownership or publish a late result.
- GitHub file inspection and commits succeeded. Local git clone failed DNS resolution; no baseline or runtime tests were executed in this session. Check hosted CI and run python3 -m unittest test_portable before claiming validation. Physical laptop/iPhone and Resolve tests remain open. No private media, paid services or OBS changes.
- Next inspect CI for the regression, add a deterministic late-publication test and then test abrupt coordinator loss and orphan cleanup. Keep the physical acceptance in LINUX.md pending.

## Seattle physical test priority — stationary depth typography
User prioritizes automatic titles/captions between moving people and original background. Portrait.swift now accepts optional stationary mode and uses VNSequenceRequestHandler for video frames; finish.py exposes --stationary. Test on Mac with `python3 finish.py portrait /path/to/clip.mov DepthTest --title JAPAN --seconds 3 --stationary` (fresh output folder). Inspect Behind.mp4 for fixed screen-space lettering, moving occlusion, hair/hand edges and full reveal. Not compiled or physically tested in this session. Next integrate automatic person-shot selection and depth compositing into full montage, then caption timing and optional scene tracking; do not claim those are implemented. Preserve Linux renderer and wireless return. Prioritize this over cloud work.

## Reference-driven editing and environmental typography
See CREATIVE-REFERENCES.md for user-approved direction: billboard/name replacement, wall graffiti, road credits, reference links and user-imported screen recordings, reusable creative recipes. Specification only; not implemented. Seattle MVP remains first priority. Next implement local reference analysis and planar still compositor after automatic depth montage. Keep references analysis-only and preserve local-first/portable worker architecture.

## Automatic depth montage prototype
PersonScore.swift samples midpoint person coverage; finish.py montage --depth-title TITLE selects one eligible shot and composites up to three seconds into DepthMontage.mp4, preserving original Montage.mp4 and mapping its audio. Depth.json records result or no eligible person. Finish.command exposes Automatic depth title. Untested on Mac; verify Swift compilation, frame counts/audio sync, still/video selection, crop, occlusion and no-person fallback. Midpoint coverage is not motion or identity tracking. Next integrate receiver/return and prompt title metadata, then reference analysis and planar tracking. No claim of physical acceptance.

## Intelligent placement and perspective prototype
Portrait.swift now samples masks across the selected segment, scores four fixed horizontal title bands by coverage variation and readability, and supports normalized clockwise convex quad corners via Core Image perspective transform before foreground compositing. finish.py portrait --quad exposes fixed planar placement. Example: `python3 finish.py portrait clip.mov PlaneTest --title HELLO --seconds 3 --quad 0.1,0.2,0.8,0.3,0.9,0.6,0.1,0.5`. Still test: `swift Portrait.swift photo.jpg PlaneStill HELLO quad:0.1,0.2,0.8,0.3,0.9,0.6,0.1,0.5`. Untested on macOS; validate coordinate orientation, alpha, geometry and masks. Quad is fixed in screen coordinates, not tracked; title band is approximate, not glyph-level. Next implement tracked corner keyframes, automatic surface detection and synthetic geometry tests. User prioritizes these over reference analysis.

### 2026-12-20 · Reconciled creative branch history

- integration/social-studio-v0.2 at bcd55fe supersedes 4dcec93. Reviewed lease regression, depth montage, reference design and fixed quad work. The earlier Resume here entry had fallen behind the appended creative priorities.
- Added planes.py, test_planes.py, billboard.json, finish.py --track, Portrait.swift per-frame warping and a hosted two-frame smoke check. Local test_portable and test_finish baseline passed seven cases. Geometry covers interpolation, hold, collapsed intermediate shapes and malformed input. Manual corner motion only. No physical Mac or iPhone testing. No HTTP changes. Verify hosted workflow and real mask quality before declaring visual acceptance.

- 04c41d0 passed [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50603987233) including synthetic two-frame Swift warp, Xcode and simulator, plus [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50603987318). Five local placement and finishing tests passed. Inspect alignment and occlusion on real footage next.

### 2026-12-20 · Automatic surface placement checkpoint

- Base 71402f9 on integration/social-studio-v0.2. Five baseline geometry and finishing tests passed. New Surfaces.swift and surfaces.py detect and associate Vision rectangles. Finish.command and finish.py expose optional automatic placement. Test the hosted moving sign in check_surface.py and verify real footage separately.

- 0b40ec0 passed [Reels](https://github.com/ProDataMan/AI-Director/actions/runs/50605876386) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50605876387). Hosted macOS detected a moving synthetic rectangle within coordinate tolerances and produced the fourth composited frame. Xcode, simulator and browser passed. Seven local placement and finishing tests passed. See R56. Real masking quality, target identity and long camera moves remain unverified. OBS paused.

### 2026-12-20 · Surface review checkpoint

- From ad29ca7 on integration/social-studio-v0.2. Finish.command and finish.py expose the local visual picker in surface_picker.py and surface_picker.html. surfaces.py follows an explicit initial target, checks motion consistency and bridges up to five missing frames with stable motion. Nine local finishing, plane and surface tests passed including a competing rectangle and loopback approval. Check Chrome workflow for the new UI. Real sign identity and occlusion quality remain pending.

- ee832ee passed [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50606659394) and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50606659410), including Chrome selection and scrubbing, synthetic moving sign, Xcode and simulator. See R57. Desktop-only picker. No real-world tracking or visual quality claims.

### 2026-12-20 · Environmental lettering checkpoint

- Base 37fa21d on integration/social-studio-v0.2. Nine targeted baseline tests passed. Portrait.swift, finish.py and Finish.command add road credits, paint wear, graffiti and selectable billboard cards. Billboard uses an opaque plane rather than inpainting. check_surface.py exercises three looks on hosted Mac. Verify CI, real footage and the Seattle setup path before claiming acceptance.

- Seattle test package adds SeattleCheck.command and SEATTLE.md. Finish.command now exposes Stationary title and Depth montage. Launcher syntax checked with bash -n. The combined preflight, dialogs, physical signing, local permissions, wireless pairing and Resolve remain unverified on the target hardware. No cloud resources.

- 609575d passed [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50607527587) and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50607527604). Local Python 3.13 passed 34 tests and bash test.sh decoded six effects. Seven Python checks used by SeattleCheck passed separately. Hosted Mac rendered all three styles on synthetic frames. See R58.

- 2026-12-20 · R59 on integration/social-studio-v0.2, base 0597e21, implementation 18ea949. Ubuntu first with a shared Mac browser UI. Dashboard.command, dashboard.py/html, director.py and index.html connect registered projects to manual editing and Portable batch comparison. portable.py and reel.py expose shot progress. install-linux.sh separates editing from TLS requirements. Nearby.swift and SendView.swift show upload coverage including cached data and preserve status. README, LINUX, SEATTLE, SKILLS, SPEC and OpenAPI 1.6 describe controls and constraints.
- Reels local Python 3.13 ran 35 tests twice including test_dashboard.py. bash test.sh passed with six edits and a decoded preview. SQLite ResourceWarnings appeared during tests. Launcher syntax, doctor, missing tools, invalid projects, empty Inbox, OpenAPI YAML and local references checked. Hosted Chrome passed browser_check.py including editor handoff, render, comparison and narrow-screen diagnostics. Linux peer and [Swift](https://github.com/ProDataMan/AI-Director/actions/runs/50610552357) passed.
- No target hardware access. Validate physical LAN, Bluetooth discovery, phone progress, real footage and Resolve separately. The dashboard only handles local editing. Use existing receiver and return tools. No cloud deployment or merge.
- [Reels checks](https://github.com/ProDataMan/AI-Director/actions/runs/50610552405) also passed the hosted Xcode build, Swift peer interoperability and simulator scan steps. The simulator scan does not exercise the transfer progress UI.

- 2026-12-20 · R60–R61 on integration/social-studio-v0.2, base ff23b8c, implementation 643aae2. Added pairing.py, dashboard.py/html and director.py POST controls over linux_peer.py and Receiver.swift. One temporary pairing for receive or one verified completed Portable export per session. Standard CLI workflows remain available for external masters. Dashboard now supersedes R59’s separate receiver and return steps for batch renders. README, LINUX, SEATTLE, SPEC, SKILLS and OpenAPI 1.7 describe setup and behavior.
- Python 3.13 ran 36 tests successfully including test_dashboard and test_pairing. bash test.sh decoded six edits. Local test_pairing substituted loopback and service advertising, used real TLS, changed keys after cancellation, transferred a synthetic clip plus marks and checked the staged return digest. Extra manual checks rejected invalid tokens and verified accelerated expiry with a simulated worker. Node syntax and OpenAPI YAML parsed. Hosted Chrome browser_check.py, Linux peer and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50611623351) passed.
- Physical discovery, QR scan, local-network permissions, 15-minute wall-clock interruption and Resolve remain unverified. Stop pairing explicitly before leaving the machine. Closing a tab does not stop the server. Do not expose the loopback UI or share keys or screenshots. No paid services or cloud deployment.
- [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50611623370) passed on Linux and hosted Mac including Swift receiver tests, Xcode, cross-platform peer interoperability and simulator scanning. The hosted Mac does not validate physical QR recognition or the live dashboard listener on a real LAN.

- 2026-12-20 · R62–R63 on integration/social-studio-v0.2, base 243cf1c, implementation 412d6cc. creative_plan.py and portable.py add local motion, luma and low-texture recommendations and scoped directed jobs. dashboard.py/html, pairing.py, linux_peer.py, Receiver.swift, Nearby.swift and SendView.swift opt into upload → three jobs → fresh review session. Choose a favorite on iPhone after all three downloads. No paid APIs, cloud resources or publication. Retain the single-return path and untouched approved timing. README, SEATTLE, LINUX, SKILLS, SPEC and OpenAPI 1.8 document behavior.
- Python 3.13 ran 37 tests successfully, including test_creative_plan and the expanded test_pairing loopback scenario. bash test.sh decoded six edits. Separate generated still + movie with audio gave Adventure cut/pixel and Food tiles/fade. The unrelated Travel job stayed pending. Node syntax, YAML parsing, Chrome, Linux peer and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50612783343) passed. Local service discovery was substituted in the TLS test.
- Manual limitations include on-device pairing, real titles and motion judgment, free space for three phone copies, 15-minute transfer windows, and no automatic recovery of a pairing after reboot. Title band and speed are suggestions, not baked-in edits. Physical test and Resolve remain open.
- [Reels workflow](https://github.com/ProDataMan/AI-Director/actions/runs/50612783368) passed all jobs including Xcode, simulator scan and CheckLinux.swift against check_peer.py with a cached item and a new batch download. This does not establish real LAN performance or on-device review quality.

- 2026-12-20 · R64–R65 on integration/social-studio-v0.2. Base 82840c8, implementation cb3b66f. New style_recipe.py renders opt-in retimed derivatives and extracts reusable 10 Hz recording cues. finish.py adds tracked surface selection to the montage compositor. dashboard.py/html and director.py expose the local library, a style action, persistent finished cuts and single return. README, SPEC, SKILLS, SEATTLE and OpenAPI 1.9 cover use and constraints. The approved phone plan and automatic three-look flow remain unchanged.
- Python 3.13 ran 39 local tests including test_style_recipe and test_dashboard. bash test.sh decoded six edits. Seven focused style/finish tests reran after final motion and tracking adjustments. A separate synthetic 0.9 s attack moved the first boundary to frame 27. ffprobe reported H.264 57 frames / 1.9 s, AAC 1.92 s. Node syntax and OpenAPI YAML parsed. Hosted Chrome browser_check.py exercised styled rendering. Linux peer and [Swift CI](https://github.com/ProDataMan/AI-Director/actions/runs/50615083585) passed.
- Local reference files only. No iOS recording importer or social API. Motion, dips and repeated quadrants are estimates. Styled output uses supplied music or silence. Mac-only occlusion and perspective require real footage validation. Verify title legibility, fallback and physical return before claiming device readiness. No cloud or paid services.
- [Reels CI](https://github.com/ProDataMan/AI-Director/actions/runs/50615083650) passed all jobs on cb3b66f including hosted Mac, Xcode and simulator scan. No physical phone, live LAN or Resolve tests.

- 2026-12-20 · R66 checkpoint on `feature/reels-brief-checkpoint` from base 9529490 (integration/social-studio-v0.2) · complete for cloud scope. 9529490 added phone references and creative briefs (ReelPicker.swift, Transfer.swift, Draft.swift, brief.py, style_recipe.py, dashboard, receivers) but had no spec, API or handoff entry. Its hosted Reels CI run 50617356254 had passed.
- Baseline before changes: Python 3.13 `python3 -m unittest` ran 41 tests OK and `bash test.sh` decoded six edits. Probing brief.parse found two defects that would reach rendered video: unquoted words after show/put/write became burned-in titles ("Show off the food" → "off the food", "show me some speed ramps" → "me some speed ramps"), and "do not sync" enabled beat sync. brief.py now takes unquoted titles after put/write/show only before a `behind`/`on` placement (title/text keywords unchanged) and treats not/don't/without/never/no before sync as a negation. test_brief.py adds both regressions; both failed on the old brief.py and pass now.
- Added SPEC R66, OpenAPI 1.10 (`/desk/interpret`, project `brief`/`attached`, action `brief`, `reference: attached`, `mode: auto`), README phone and desktop usage and a SKILLS brief regression procedure. After changes 43 tests passed, test.sh passed, OpenAPI YAML parsed with 17 paths, and a headless dashboard answered `/desk/interpret` with the corrected cues and returned 403 without the loopback Origin.
- Not verified: Swift phone UI, Photos reference staging and transfer on a device, Mac-only depth/surface modes chosen by `mode: auto`, and creative quality of brief-directed renders. Rule matching is keyword-based English only; phrasings outside the listed cues are ignored, and some ordinary words (start, first, sign) still set opening-only or surface mode. No private media, paid services or OBS changes.
- Next: merge the draft PR, then run SEATTLE.md on hardware including a brief with a reference attached. Starting file: Reels/SEATTLE.md; success is a received project whose dashboard preview matches the typed brief and a styled render with the expected title and ending handle.

- 2026-12-20 · Portable worker fencing follow-ups on `feature/portable-orphan-cleanup` from base 7f722bc · complete for cloud scope. Closes the open Next items from the 2026-12-20 lease fencing entry (late-publication test, abrupt coordinator loss, orphan cleanup).
- Found and fixed: (1) the renderer ran in its own session, so SIGKILL of the coordinator left it rendering unowned while another worker reclaimed the job; `_render` now watches its parent and kills its own process group (with FFmpeg) when the coordinator disappears. (2) Hard stops left work folders, progress files and half-published results forever; `sweep()` now runs before every `work` and as `portable.py sweep`, under the write lock, deleting only files with no live lease and no job reference. Scratch folders are now `.work-<token>-…` so ownership is checkable. (3) Publication used `state="done"`/`"running"`; Python 3.13's `setconfig(SQLITE_DBCONFIG_DQS_DML, False)` showed it fails with `no such column: "done"` on strict SQLite builds. Single quotes now. Publication and failure updates moved into `publish()`/`release()`; publication still renames inside its fenced transaction.
- Checks (Linux, Python 3.13, SQLite 3.53.1, synthetic media): 46 tests and test.sh pass; test_portable stable over three repeats; no stray `_render` processes afterwards. New tests: late publication at the expiry boundary and after reclaim, sweep keep/delete rules, and a real SIGKILL of a coordinator subprocess (REEL_TEST_HOLD test seam). Disabling the watchdog makes the coordinator-loss test fail with the orphan renderer still listed.
- Not verified: macOS (relies on reparenting changing getppid, standard on macOS), a real laptop power loss, and the dashboard's two-worker path under a crash. Python 3.9+ compatibility kept (no 3.10+ APIs added). No private media, paid services or OBS changes.
- Next: unchanged — merge the draft PR, then SEATTLE.md on hardware. Remaining cloud items in this area are source remapping and cost controls, which are only needed before remote workers.

