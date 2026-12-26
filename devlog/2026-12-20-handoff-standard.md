# 2026-12-20 · Merge to main and adopt the shared handoff layout · complete

- Branch `chore/handoff-standard` from main 9392bdc; Claude (Opus 5.5), cloud session started from the phone.
- Owner asked to merge all finished branches into main and make handoff files consistent across AI-Director, SwiftVendingManagementServer, CAREN-Act and Ohana_Belltown, so work moves cleanly between phone and laptop and between models.
- Merged by fast-forwarding `integration/social-studio-v0.2` and `main` to 9392bdc, the commit CI had already passed on. GitHub closed PRs #1, #2, #3 and #7 as merged.
- Layout changes: AGENTS.md rewritten around the shared workflow (claims, single-commit checkpoints, STATE.md on main only); new STATE.md; `Reels/HANDOFF.md` moved verbatim to `devlog/2026-12-19-reels-history.md`; `Reels/SKILLS.md` moved to `skills/reels/SKILL.md` with front matter; new `GEMINI.md`, `scripts/resume.sh`; CLAUDE.md and GROK.md reduced to pointers; README links updated; workflows skip runs when only STATE.md or devlog/ change.
- Checks: `bash scripts/resume.sh` ran in this checkout; workflow YAML parsed. No application code changed. Reels and Swift CI run on push.
- Next: see STATE.md.
