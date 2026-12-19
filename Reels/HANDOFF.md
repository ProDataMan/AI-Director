# Current state and project history

## Resume here · 2026-12-19

Active branch is feature/reels-handoff in ProDataMan/AI-Director. First inspect git log and the current PR. This document describes a prototype, not a released app.

**Next task** — finish R3 browser validation using the visual review checklist in SKILLS.md. Verify latest-frame refresh, plan reload, keyboard and narrow screens in index.html. Then implement three storyboard options from one scan in planner.py with tests for distinct ordering, duration and creator overrides. Apple device and Resolve verification remain pending.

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
