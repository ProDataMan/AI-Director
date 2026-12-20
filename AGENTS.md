# AI Director · start here

This file is the model-independent entry point for any contributor, including Claude, Grok and ChatGPT. No previous conversation is required.

1. Check git status, current branch, recent commits and open PRs. Social Media Studio v0.2 combines the Reels and Swift branches on `integration/social-studio-v0.2` in PR #3. Use this integration branch until merged. Use the branch containing these files or its merged successor. Preserve unrelated work.
2. Read [handoff and history](Reels/HANDOFF.md), [product and architecture spec](Reels/SPEC.md), [API](Reels/openapi.yaml) and [development skills](Reels/SKILLS.md). [Setup](Reels/README.md) covers phone and desktop. Root IMPLEMENTATION_PLAN.md describes earlier studio plans. It does not set current priority.
3. Start at the first unfinished acceptance criterion. Compare the docs with current code and run baseline tests. Record discrepancies. Continue useful work even when Apple hardware is unavailable.
4. Preserve source media, manual overrides and v1 consumers. Keep private media, local paths, credentials and conversation transcripts out of Git. Do not publish a Reel without explicit direction. Defer live OBS camera switching and zoom until the owner resumes that track.
5. With every change, update the relevant spec, tests and history. Record date, branch, rationale, files, commands, actual outcomes, limitations and the next reproducible step. Mark untested behavior explicitly. Update skills for reusable procedures. Check the final diff for private data.

Suggested restart prompt

> Read AGENTS.md and its linked documents on the active Reels branch. Inspect the latest diff, run available checks and implement the next unfinished Reels acceptance criterion. Update the handoff before stopping.

## Cost preference

Implement free options first. Preserve offline operation and use standard public-repository runners, native frameworks and free Resolve features. Do not enroll in paid services or consume paid API credits without a new user decision.

## Primary workflow

The iPhone discovers, recommends and sequences local Photos assets. The user reviews, reorders, deselects and sets non-destructive in/out points on the iPhone. Always transfer the entire original of every selected video. Preserve edit timing separately and link Reel.fcpxml to the full sources so Resolve can access both handles. Preserve the approved edit through nearby wireless transfer without iCloud. The Mac finishes the approved plan. Do not move primary selection back to the desktop.

## Required checkpoint for every development cycle

These instructions apply to every model and human contributor. A cycle ends when you finish a task, pause, hit a blocker, change models or hand work to another contributor. A chat summary alone does not preserve the work.

- **Before starting**, read the latest Resume here entry and check it against the branch and recent diff. Identify the acceptance criterion and any constraints that still apply.
- **During work**, save a checkpoint after each meaningful milestone and before context or token limits become tight. If interrupted, mark the entry partial or blocked. Record unfinished edits and failing tests while the details are available.
- **Before stopping**, refresh Resume here in [Reels/HANDOFF.md](Reels/HANDOFF.md) with the current branch, state and first concrete next action. Append a dated entry using its template. Preserve previous entries. Reconcile concurrent updates before saving.
- **Keep knowledge current.** Update SPEC.md for changed requirements and decisions, openapi.yaml for interface changes, SKILLS.md for reusable procedures and README.md for setup changes. Keep these files under Reels. Record only project-relevant decisions and evidence. Exclude raw chats, personal media, secrets and private reasoning.
- **Persist and verify.** Include the handoff with the work on the active branch. When authorized, commit and push, then verify that the remote branch contains the checkpoint. Use the last implementation commit or base revision in the entry to avoid a self-referencing commit. If write access is unavailable, save a local patch or provide the exact handoff entry and identify what remains unpublished.
- **Report** the branch, checkpoint commit or link, checks run, unresolved items and next action. Do not claim a remote save until verified. A successor should be able to resume from the repository alone.
