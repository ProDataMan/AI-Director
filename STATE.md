# AI Director · current state

Replaced at every checkpoint, on main only. History is in [devlog/](devlog/). Workflow and claims rules: [AGENTS.md](AGENTS.md).

**Updated:** 2026-12-29 by Claude (Opus 5.5, Pop!_OS 22.04 laptop)

## Where things stand

- **main** contains all work: PRs #1 (Swift and OBS foundation), #2 (Reels planner and handoff), #3 (Social Media Studio v0.2 integration), #7 (R66 creative briefs, OpenAPI 1.10) and #8 (portable queue: orphan renderers stop, hard-stop cleanup via `portable.py sweep`, strict-SQLite publish) merged. PR #8 targeted `integration/social-studio-v0.2` (merged there at 609f18e) and was then merged into main; that branch is fast-forwarded to main and should not be used as a PR base again. Reels and Swift CI passed on PR #8's final commit 4356129 (PR runs 51995065990, 51995066066). See [devlog/2026-12-26-portable-orphan-cleanup-review.md](devlog/2026-12-26-portable-orphan-cleanup-review.md).
- PR #9 merged: Swift CI pinned to `macos-15` (`macos-latest` jobs were being cancelled unstarted), and Reels/SEATTLE.md and README now point testers at main with a new creative-brief check. See [devlog/2026-12-26-ci-runner-and-setup-docs.md](devlog/2026-12-26-ci-runner-and-setup-docs.md).
- GitHub macOS runners queued for 15+ minutes on 2026-12-26 and 2026-12-28; a cancelled job with zero steps is a capacity problem, so re-run it before suspecting the code.
- PR #10 merged (eddfe36): `Reels/install-linux.sh` installs only missing packages and, on Ubuntu 22.04 bases, offers Python 3.13 from the deadsnakes PPA for TLS PSK; `__pycache__` ignored. Run on the owner's Pop!_OS 22.04 laptop: `bash test.sh` passed, `python3 -m unittest` 46 OK (3 skipped), `python3.13 -m unittest test_linux.Peer` OK. CI: reels, linux-peer, Swift build-and-test passed; the `apple` job was cancelled unstarted three times ("not acquired by Runner of type hosted", macOS arm64 capacity) and the owner approved merging without it. See [devlog/2026-12-28-ubuntu-laptop-setup.md](devlog/2026-12-28-ubuntu-laptop-setup.md).
- **Open PRs:** none.
- **Laptop dev:** use `python3.13 studio.py laptop` for wireless transfers (system Python 3.10 has no PSK). Bluetooth discovery is unavailable under that Python; Wi-Fi works. Tests need port 8765 free.
- **OBS:** paused. Don't change live camera switching or zoom.

## Verified vs not

- Verified in CI: portable queue lease fencing, sweep and coordinator-loss recovery, Python tests, `test.sh` renders, Apple build and simulator scan, Linux peer, browser checks, brief-parsing regressions.
- Not yet verified on hardware: portable queue on macOS and after a real power loss, Swift phone UI on a real iPhone, Photos reference staging and transfer, real Wi-Fi/AirDrop, HDR, Mac depth and surface modes, Resolve import and relinking, creative quality on real footage.

## Next action

First, with Apple CI available again: confirm the `apple` job passes on main (re-run the latest Reels run on main if it was cancelled unstarted).

Then, with hardware: Run [Reels/SEATTLE.md](Reels/SEATTLE.md) with an updated iPhone and Mac: the automatic three-look test, a styled single return, a real screen recording, and a creative brief with a named reference attached (confirm `brief.json` and `reference.bin` arrive and use **Preview instructions** before rendering). Then test Resolve import.
**Success:** a received project whose dashboard preview matches the typed brief, and a styled render with the expected title and ending handle.

Still open from earlier: the v0.6 phone review checklist in [skills/reels/SKILL.md](skills/reels/SKILL.md) and R21–R25 in [Reels/SPEC.md](Reels/SPEC.md).

## Blockers

Physical iPhone, Mac and Resolve testing need the owner's hardware.

## Claims

| Task | Branch | Who | Claimed (UTC) | Expires (UTC) |
|---|---|---|---|---|
| Android app and server container design | feature/android-app | Claude (Opus 5.5, laptop) | 2026-12-29 07:58 | 2026-12-29 11:58 |
