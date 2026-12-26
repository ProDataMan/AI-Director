# 2026-12-26 · Pin Swift CI runner and point setup docs at main · complete (PR #9)

- Branch `fix/swift-ci-runner` from main 2bebac7; Claude (Opus 5.5), laptop session. The owner asked for the AI Director bugs to be fixed.
- CI: Swift `build-and-test` runs on `macos-latest` were cancelled twice today without starting a step (push runs for 4356129 and 2bebac7). The job is now pinned to `macos-15`, the same image as the Reels apple job, with a 20-minute cap. The PR run then queued just as long on `macos-15` as well, so the cancellations are most likely GitHub macOS capacity, not the label. The pin is kept for a consistent toolchain.
- Docs: Reels/SEATTLE.md and Reels/README.md still told testers to use the retired `integration/social-studio-v0.2` branch or ZIP. They now say main. README pointed device findings to a MAC_VALIDATION.md that does not exist; it now points to devlog/ and STATE.md. SEATTLE.md gained a **Creative brief check** section with a pass condition, matching STATE.md's next action.
- Checks: workflow YAML parsed; PR CI ran. No application code changed.
- Next: run Reels/SEATTLE.md on the owner's iPhone and Mac.
