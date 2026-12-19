# AI Director · start here

This file is the model-independent entry point for any contributor, including Claude, Grok and ChatGPT. No previous conversation is required.

1. Check git status, current branch, recent commits and open PRs. Reels started on `feature/reels-handoff`. Use the branch containing these files or its merged successor. Preserve unrelated work.
2. Read [handoff and history](Reels/HANDOFF.md), [product and architecture spec](Reels/SPEC.md), [API](Reels/openapi.yaml) and [development skills](Reels/SKILLS.md). [Setup](Reels/README.md) covers phone and desktop. Root IMPLEMENTATION_PLAN.md describes earlier studio plans. It does not set current priority.
3. Start at the first unfinished acceptance criterion. Compare the docs with current code and run baseline tests. Record discrepancies. Continue useful work even when Apple hardware is unavailable.
4. Preserve source media, manual overrides and v1 consumers. Keep private media, local paths, credentials and conversation transcripts out of Git. Do not publish a Reel without explicit direction. Defer live OBS camera switching and zoom until the owner resumes that track.
5. With every change, update the relevant spec, tests and history. Record date, branch, rationale, files, commands, actual outcomes, limitations and the next reproducible step. Mark untested behavior explicitly. Update skills for reusable procedures. Check the final diff for private data.

Suggested restart prompt

> Read AGENTS.md and its linked documents on the active Reels branch. Inspect the latest diff, run available checks and implement the next unfinished Reels acceptance criterion. Update the handoff before stopping.
