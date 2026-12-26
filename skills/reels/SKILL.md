---
name: reels
description: Build, test and hand off the Reels iPhone, Mac and desktop tools in AI Director.
---

# Reels development skills

Use these procedures directly from any coding assistant or terminal. No vendor-specific memory, plugins or API keys are required.

## Reproduce a baseline

From `Reels/` with Python 3.9+, FFmpeg, ffprobe and libx264 on PATH, run the following. Stop the local service first because the HTTP test binds port 8765.

```sh
bash test.sh
python3 -m unittest -v test_api test_http
```

Use synthetic footage for CI. For real tests keep inputs and output outside Git. Inspect frame counts with ffprobe when timing changes. A successful decode alone cannot certify a timeline.

## Exercise a new client

```sh
python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" recommend > /tmp/reels-plan.json
python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" render < /tmp/reels-plan.json
python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" serve
```

Inspect the recommended plan before rendering. For HTTP send application/json to the loopback URL in openapi.yaml. The browser runs on the same desktop. A phone cannot reach the Mac via its own loopback address. Use the AirDrop package for the handoff.

## Replace a ranker or add an effect

Keep ranking deterministic for fixtures. Verify the strongest opener, duplicate suppression, empty input and manual ordering. For effects update reel.py, the schema enum, duration expectations in test.sh and the setup guide. Verify the returned effects list populates all clients. Check actual frames and preview playback. Never assume that rendered effects become editable Fusion nodes.

## Verify Apple and Resolve integration

Follow README.md. Select a portrait movie, a landscape movie and a photo. Check export order and orientation. Compare the preview with the imported Resolve timeline at every cut. Record OS, Xcode, Resolve edition, frame rate, output duration and any offline clips. Keep test media and identifying paths out of the report.

## Transfer work

Read AGENTS.md at the repo root and run `bash scripts/resume.sh`. Review branch differences before editing. At checkpoint add a devlog entry and replace STATE.md on main with verified outcomes and the smallest next task. Give the next model the branch URL and entry point.

## Test visual review

Run python3 -m unittest -v test_http from Reels. For manual verification, open the UI at desktop width and at 375 px. Use Tab and arrow keys to change the start of a moving shot. Check the last selected frame wins during rapid edits. Reorder with the move buttons and verify no new recommendation request. Save, reopen and compare duplicate entries and timing. Attempt a plan referring to missing media and verify current edits survive.

## Three-cut regression checks

Run python3 -m unittest -v and bash test.sh from Reels. With Playwright and Chrome installed run python3 browser_check.py with port 8765 free. The Reels workflow also exercises the iOS view with the simulator SDK and checks the Swift Vision helper on a hosted Mac. Check both Reels and Swift runs for the latest code commit. Never treat a compiler pass as an iPhone export or Resolve import test.

To add a label source, adapt it to LabelProvider, preserve manual overrides, define offline fallback and test a fixture with distinct openers. Check that switching variants retains manual changes and that no recommendation request occurs during render. Keep model names and keys out of saved shots.

## iPhone-first acceptance procedure

Follow README.md. Test limited access before full access. Use a short date range containing two stills, a video with visible time marks and an unavailable asset. Deselect one still and move the other to the front. Set the still hold to 3.5 seconds and trim the video from 1 second to 2.25 seconds. Keep Wi-Fi and Bluetooth on, with the internet disconnected. Verify cancel, retry, ZIP contents, local-only behavior and that the Mac initially shows two shots with durations 3.5 and 1.25 seconds. Inspect the transferred video separately and confirm it still includes material before and after the marks. Confirm the timeline starts at 1 second, then extend both edges in Resolve. Check a dissolve between two shots. Use python3 -m unittest test_handles for the generated timeline regression. Use synthetic material for CI. CheckPackage.swift verifies the archive layout with dummy bytes only. Do not claim real transport or media testing from that check.

## Project persistence and playback

From Reels on a Swift host run `swiftc Creative.swift Draft.swift CheckDraft.swift -o /tmp/check-draft && /tmp/check-draft`. On iOS create a draft, keep a 2 s still, uncheck one item, mark seconds 8–15 of a video and commit. Confirm total 9 s, undo and redo reorder, duplicate, modify the copy and restart. Both drafts must retain independent edits. Revoke access to one selected source and verify retry and blocked sharing. Restore access and compare seek at 3.5 s to the original movie at 9.5 s. Test pause, mute, fade, replay, last frame, interruption and consent before AirDrop. A simulator build alone does not verify this sequence.

Run python3 -m unittest test_resolve_fixture on any supported host. On the Mac use ResolveCheck.command and record actual observations for the 30 and 60 fps clips. Do not change the iOS branch from a parallel Mac session.

## Creative planning checks

Run the draft check above and python3 -m unittest test_directions. Compare all three versions, override a transition, reorder items, switch twice and reopen. Test a brief with no known labels. Confirm unchecked alternatives remain recoverable and the date range still applies. Mark a test copy posted, rescan a different project and clear the record. Confirm that directions.json and the generated marker list contain no Photos IDs. Check original handle access after marker import.

The simulator check is restricted to disposable standard GitHub-hosted runners. It injects generated color images into the planning stage without opening Photos. A pass does not verify PhotoKit permissions, Vision label quality or full playback. Keep new features local and free unless the owner specifically changes priorities.

## v0.7 acceptance

Run the README physical test. Compare the same source video after AirDrop and Nearby with shasum -a 256. Interrupt a large send halfway, verify no incomplete Reel folder and retry. Resubmit after changing only marks and confirm the transferred byte count excludes unchanged video. Restart the receiver, reject the old key and approve with the new one. Check denied Local Network access and AirDrop fallback. Keep private paths and keys out of logs.

On a Mac run `swiftc Nearby.swift PackageWriter.swift Receiver.swift -o /tmp/receiver && /tmp/receiver --test`. The test seeds a partial cache and uses a local socket. It does not simulate Wi-Fi loss. Run the README finishing examples on consented material. Inspect transparency and title occlusion, compare attacks to a click track and check SRT timing against actual speech.

## v0.8 acceptance

Run python3 -m unittest test_finish and bash -n Finish.command. Check FFmpeg has the ass filter for caption burn-in. The Linux container test substitutes frames for Vision and verifies audio, frame counts and alpha codec. The separate macOS test actually invokes Vision on synthetic images. Real motion needs a parked Mac test. Select a three-second pan with a person and inspect the edges, movement, title occlusion, audio and crop. Try a second subject entering. Review six-frame transitions for unwanted material. Test QR scan, denial and manual entry, expired key and explicit approval. Keep QR images out of logs.

## v0.9 acceptance

Run python3 -m unittest test_social then python3 -m unittest and bash test.sh. Use browser_check.py with Chrome and Playwright on CI. Check the 375-pixel layout, downloaded JPEG, optional audio, centered hook motion and unmodified shot JSON. Verify openapi.yaml parses and declares both new GET paths. Use the README example against an approved local folder. Check that an empty social object opts in and omission preserves old jobs.

When parked, test a vertical phone clip with speech and a photo. Verify the selected in point, lip sync after a silent hook, full source handles in Resolve, color on HDR footage, and legibility near the edges. Inspect the auto cover. Compare a silent speed-ramp export. Keep real footage out of Git.

## v0.10 acceptance

Run python3 -m unittest test_return test_resolve_fixture, then the full suite and bash test.sh. The Swift receiver --test in v0.7 also exercises the reverse direction on loopback with synthetic bytes. Verify rejection of mismatched keys before bytes arrive, removal of a bad partial, continuation from a seeded block, duplicate avoidance and exact clean copy. Never log the real session key.

When parked, run ResolveCheck.command and compare the two cameras at 30/60 fps. Import Sources and Dissolves separately. Expect a four-second edit and a single centered transition from 1.8 to 2.2 seconds. Check missing media, tone continuity, frame handles, still orientation on a mixed project, subtitle alignment and title transparency. Export a stereo SDR MP4, run Return.command and confirm the iPhone copy plays with matching duration and audio before saving. Cancel mid-transfer and retry. Test QR, manual key, local network denial, Photos denial, duplicate send, share sheet and local deletion. Verify no original was removed. Record versions and results without personal paths.

## Linux acceptance

Read LINUX.md. Run /usr/bin/python3.13 -m unittest and bash test.sh in Reels. Confirm no TLS tests skipped. The hosted Mac job builds CheckLinux.swift and runs check_peer.py using loopback, without a physical radio. Inspect CI before claiming interoperability. Verify both discovery modes independently on real devices, deny Bluetooth and retry Avahi, interrupt and resume both directions. Compare a full-length SDR intermediate against source audio and handles. Validate install-linux.sh, linux.yml and compose.yaml on a disposable Debian 13 host before production deployment.

Run /usr/bin/python3.13 -m unittest test_linux.Laptop for offline recovery. Test studio.py laptop across two network locations with different addresses, disconnect after receipt and reconnect only for return. Verify sleep and interruption behavior on hardware.

## Distributed rendering acceptance plan

Before selecting a cloud provider, simulate two workers locally with separate scratch directories, a shared job coordinator and synthetic footage. Submit duplicate jobs, stop one worker mid-render, cancel another and verify one committed result per successful job, bounded retries, no leaked capacity and retrieval after the submitting client disconnects. Compare frame counts, audio alignment, transition boundaries, wall time and projected full cost against one laptop. No cloud deployment is authorized by this checklist.

Run python3 -m unittest test_portable for local worker acceptance. Compare identical input manifests, actual rendered checksums, audio duration, frame counts and elapsed time. Cancellation uses a running subprocess. Expiry and retry exhaustion use simulated timestamps. test_late_worker_cannot_publish_or_fail covers late publication deterministically, test_sweep_keeps_live_and_referenced_files covers orphan cleanup, and test_coordinator_loss_stops_renderer_and_recovers SIGKILLs a real coordinator (REEL_TEST_HOLD keeps its renderer alive; test-only) and checks the renderer stops and the job finishes cleanly. It uses `ps`, so it runs on Linux and Mac. Verify option 5 and later option 3 manually. Before remote work test source remapping and cost controls. Do not upload private objects.

Run python3 -m unittest test_planes test_finish test_portable. Run the README billboard example on Mac. Check top-left orientation, foreground occlusion, frame 45 and final hold. CI only checks synthetic file creation for the Swift warp. Real sign alignment requires footage.

Run python3 -m unittest test_planes test_surfaces test_finish and bash -n Finish.command. On Mac run python3 check_surface.py from Reels. This checks Vision coordinates and a four-frame synthetic compositor output. Inspect a moving sign, crossing person, blank wall and cut on real clips. Check Tracking.json before accepting alignment. Preserve originals and choose a new output path for every trial.

For R57 run python3 -m unittest test_surfaces test_planes test_finish and bash -n Finish.command. browser_check.py adds local Chrome checks of numbered selection, scrub and approval. On Mac test overlapping candidates, a real crossing pedestrian, a shot cut, and Cancel. Check that a lost selection cannot render and inspect amber estimates for drift. Do not record private preview links.

On Mac follow SEATTLE.md first. Run bash SeattleCheck.command to check installed tools, synthetic geometry, alpha/audio packaging and local Swift loopback. The launcher opens Xcode after success. Test Stationary title on the shortest practical clip before adding more controls. Check real hair, hands, SDR color, audio, title legibility, road alignment and billboard boundaries. The synthetic style checks verify file differences only. Record setup and render times separately.

## Dashboard regression

Stop other loopback editors on port 8765. From Reels run `bash Dashboard.command --doctor`, `python3 -m unittest test_dashboard test_portable` and `python3 browser_check.py` with Playwright and Chrome. The fixture tests cancel/retry, two looks, original bytes, media range reads, audio, cover and report privacy. Separately run test_linux.Peer with TLS PSK. A passing browser test does not verify LAN permissions, GPU capabilities, physical signing or Resolve. For device tests record only sanitized outcomes in HANDOFF.md.

## Wireless dashboard checks

From Reels run `python3.13 -m unittest test_pairing test_linux.Peer test_dashboard` with ssl.HAS_PSK and FFmpeg. test_pairing redirects the listener to loopback and substitutes service advertisement. It exercises real TLS, cancellation, new keys, upload, staging and digest-verified return. It does not test QR recognition, Avahi, Bluetooth or Apple hardware. Never capture the dashboard pairing pane in issue screenshots. Run the SEATTLE.md alternate route and test expiration separately with the laptop awake. An idle tab is not proof that the service stopped.

## Director and batch delivery regression

Run `python3.13 -m unittest test_creative_plan test_pairing test_portable` with FFmpeg and TLS PSK. Confirm receipt selects the helper-reported folder, return uses a different key, and the three hashes verify. On Mac compile Nearby.swift and CheckLinux.swift to /tmp/check-linux and run check_peer.py under a PSK-capable Python. This tests Swift against Python including cached and new batch items. Keep manual single returns in the suite. Inspect title bands and speed suggestions on representative footage before tuning thresholds.

## Styled export regression

Run `python3.13 -m unittest test_style_recipe test_finish test_dashboard` with FFmpeg, libass and port 8765 free. Verify repeatability by applying Recipe.json with the same soundtrack to the same sources. Compare StyleEdit.json and decoded frame counts. Check the References listing rejects symlinks and action requests reject arbitrary paths. Run browser_check.py in hosted Chrome. On Mac test both title modes and inspect Depth.json, Placement.json and Tracking.json when present. A fallback is not evidence of successful plane tracking. Test camera pans and static shots before tuning motion thresholds.

## Creative brief regression

Run `python3.13 -m unittest test_brief test_style_recipe test_dashboard`. When changing brief.py, add the new phrasing to test_brief.py with both a positive case and an ordinary sentence that must not trigger it; titles are burned into video, so false positives matter more than misses. Check negations (e.g. "do not sync"). Use **Preview instructions** in the dashboard or `curl -s -H 'Origin: http://127.0.0.1:8765' -H 'Content-Type: application/json' -d '{"brief":"…"}' http://127.0.0.1:8765/desk/interpret` against a running dashboard. Phone attachment of brief.json and reference.bin needs a physical iPhone; hosted checks cover only the package format.

