# Current state and project history

## Resume here · 2026-12-19

Active branch is `integration/social-studio-v0.2` in [draft PR #3](https://github.com/ProDataMan/AI-Director/pull/3). Use this branch instead of PR #1 or #2 for further work. Check Git history and open PRs first. The integration tree contains both original branch tips. Main was left unchanged. OBS is paused.

**Next task** — validate R10–R13 on an iPhone and nearby Mac before desktop-only work. Start with ReelDirector.xcodeproj and the iPhone-first checklist in SKILLS.md. Use local assets, review and trim on the phone, AirDrop the ZIP, extract it, and compare the approved shot list with the Mac and Resolve preview. No iCloud requirement. If physical hardware is unavailable, build resumable local drafts for the iPhone review screen and test the order and timing contract.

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
