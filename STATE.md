# AI Director · current state

Replaced at every checkpoint, on main only. History is in [devlog/](devlog/). Workflow and claims rules: [AGENTS.md](AGENTS.md).

**Updated:** 2026-12-29 by Claude (Opus 5.5, Pop!_OS 22.04 laptop)

## Where things stand

- **main** has everything through PR #10 (Ubuntu installer, `__pycache__` ignore). PR #10 merged without the `apple` job, with the owner's approval: GitHub's macOS runners never picked it up.
- **Owner decision 2026-12-29: a full Android app.**
  - The phone makes basic videos on its own.
  - A "DaVinci server" (AI Director with Resolve beside it) does advanced edits.
  - The server becomes installable from a Linux container.
  - Design: [docs/superpowers/specs/2026-12-29-android-app-design.md](docs/superpowers/specs/2026-12-29-android-app-design.md). Milestones:
    1. M1: send and receive;
    2. M2: on-phone render with Media3 and LGPL FFmpeg;
    3. M3: container server;
    4. M4: suggestions;
    5. M5: parity and release.
- **Open PR:** #11 (draft, `feature/android-app`) is Android M1, following [the plan](docs/superpowers/plans/2026-12-29-android-m1-send-receive.md).
  - It is a Kotlin app in `Android/`, speaking the unchanged v1 protocol with Bouncy Castle TLS-PSK.
  - A fresh reviewer read the whole branch, and every Critical and Important finding was fixed. Seven minors are deferred and listed in the PR.
  - See [devlog/2026-12-29-android-m1.md](devlog/2026-12-29-android-m1.md).
- **Laptop tools are installed under `~`, without sudo:** JDK 21, Android SDK 37, Gradle 9.9.4. See [skills/android/SKILL.md](skills/android/SKILL.md).
- **The `apple` CI job is still unconfirmed on main.** It is cancelled unstarted ("not acquired by Runner"); re-run it before suspecting code.
- **OBS:** paused. Don't change live camera switching or zoom.

## Verified vs not

- **Verified, Android M1:**
  - 47 core tests, including interop against the real `linux_peer.py` under Python 3.13: upload, wrong key, resume, return, review;
  - 12 app tests;
  - build and lint;
  - Android CI on GitHub (run 52484657809, 46 core tests at the time, 0 skipped).
- **Not verified:**
  - the Android app on a physical phone, and the phone → laptop → Resolve check;
  - Android CI after the review fixes (it runs on push);
  - everything previously listed for iPhone and Mac hardware.

## Next action

1. **Owner, with an Android phone:** follow the end-to-end check in [skills/android/SKILL.md](skills/android/SKILL.md).
   - **Success:** the laptop inbox holds byte-identical originals, and Resolve shows the full sources with the phone's in/out points. The returned video plays in Finished videos.
   - Then mark PR #11 ready and merge when Reels, Swift and Android CI pass.
2. **Then:** write the M2 plan (on-phone render). It starts from the design doc's section "Role of each video engine" and needs the Android NDK installed.

Still open: [Reels/SEATTLE.md](Reels/SEATTLE.md) with iPhone and Mac, the v0.6 phone checklist in [skills/reels/SKILL.md](skills/reels/SKILL.md), and R21–R25 in [Reels/SPEC.md](Reels/SPEC.md).

## Blockers

Physical Android, iPhone, Mac and Resolve testing need the owner's hardware.

## Claims

| Task | Branch | Who | Claimed (UTC) | Expires (UTC) |
|---|---|---|---|---|
| Android M2 plan (on-phone render) | feature/android-m2 | Claude (Opus 5.5, laptop) | 2026-12-29 09:24 | 2026-12-29 13:24 |
