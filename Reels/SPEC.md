# Instagram Reels and Stories · specification 1.5

## Product intent

Help a creator turn a large set of travel, restaurant or action footage into a short vertical story. Reduce time spent searching and trimming. Preserve creative control over the hook, shot order, pacing, captions and effects. Prefer Swift for native Apple integration and free tools for finishing. Keep UI, model provider and editing engine replaceable.

## Current workflow and acceptance criteria

- R1 · The phone (iPhone, or Android per R67) is the primary creative client. On iPhone use local PhotoKit discovery and Vision scoring, automatic shot selection and sequencing, then editable review before any media leaves the device. The Mac is the finishing client. Preserve the standalone Mac tools as an optional fallback. No iCloud dependency, automatic cloud download or required desktop rescan.
- R2 · Recommend. Scan only the configured folder, ignoring subdirectories and symlinks. For supported videos, inspect the midpoint of up to five evenly spaced two-second windows. Score tiny grayscale center crops by edge detail, contrast and exposure. Select one window per file. Suppress near duplicates below six levels of mean absolute luminance difference. Lead with the highest score and restore filename order for the rest. Default cap is 15 shots, up to 30 seconds before edits. Short sources can yield less. This is deterministic, with no semantic understanding or cloud calls.
- R3 · Review. A browser client can change the source, order, source start, output length and effect, add or remove shots, and download shots.json. Review includes a source thumbnail and plan reload. Rescanning discards unsaved edits. No automatic render or post on recommendation.
- R4 · Render. Use the accepted array exactly in sequence. Produce a silent H.264 1080 × 1920 30 fps preview, individual rendered clips, shots.json and FCPXML 1.9. Use actual frame counts for offsets. Each render gets a new directory. Absolute media URLs bind the timeline to that location. Effects are baked only in the preview path for video. Native Resolve import remains unverified.
- R5 · Interchange. CLI and HTTP use the same service functions. Another client must be able to request a plan, edit it, render and locate outputs without importing Python. Preserve the original folder-to-timeline CLI.

## Interfaces and decisions

The system boundary is [OpenAPI v1](openapi.yaml). The host selects source and output directories at launch. Clients pass filenames only. POST JSON to /v1/recommend with {} or {"limit":10}. Return shots, supported files, unreadable files in skipped and allowed effects. POST {"shots":[{"file":"001.mov","start":1,"seconds":2,"effect":"cut"}]} to /v1/render. Read outputRoot/id/preview and outputRoot/id/timeline using the returned field values. The on-disk shots.json contains the bare array. Start is source seconds. Seconds is the output cap, rounded to frames. Slow plays at half speed and fast at four times. Tiles repeats a single image four times. Missing start, seconds and effect default to 0, 2 and cut.

Use additive optional fields for v1. Breaking changes require a new path, migration example and compatibility tests. Keep serialized plans stable across AI providers. Add provider-specific logic behind adapters and validate proposed shots before rendering. Never execute model-generated shell commands.

- planner.py owns selection policy. Inputs are filename, duration and timestamped 18 × 32 luminance buffers. Replace scoring independently of transport.
- director.py owns filesystem discovery, sampling, orchestration, CLI and synchronous local HTTP. Extract media and transport adapters as additional providers arrive. index.html consumes HTTP only.
- reel.py adapts plans to FFmpeg and FCPXML. Keep effects out of the UI. A future native Resolve adapter should consume the same plans and expose supported effects.
- ReelPicker.swift handles Apple selection. ReelDirector.xcodeproj contains an iOS 18 app target. Other mobile clients can export equivalent numbered files.

The service is single-user, unauthenticated, loopback-only and synchronous. Use trusted folders. It has no job queue, cancellation, quota, remote access or automatic cleanup of failed renders. Do not expose it to a network. Design authentication, scoped media IDs and limits before remote deployment. Local rendering can still involve iCloud if the owner selects a synced folder.

## Future milestones in priority order

1. Expand visual review testing to Safari and rapid scrubbing. Verify the compiled picker and actual Resolve import on Apple hardware in parallel.
2. Refine the three editable storyboards with creator feedback, targeting 30 seconds when enough footage exists. Support an energetic hook, chronological travel and food highlights. Expose selection reasons. Compare against creator choices on consented footage. Never manufacture missing content.
3. Improve on-device Vision ranking with motion stability and subject-aware crops. Handle limited permission, unavailable iCloud assets and cancellation. Preserve the folder fallback.
4. Add source audio, beat timing, editable captions and Fusion templates. Prioritize text behind people via local person masks, distinct-shot panels, speed ramps and transitions. Verify free Resolve support before claiming it. Provide a manual fallback for poor masks.
5. Add Story-specific pacing and export presets. Keep publishing under explicit user control. Later resume the separate OBS track.

## Visual review contract · v1.1

POST /v1/thumbnail with file and optional start in seconds. Return one 180 × 320 JPEG before effects, with a ten-second subprocess timeout. Times must be numeric from 0 through 86400. Stills ignore valid times. No decodable frame produces HTTP 400. Refresh on source or start edits after a short debounce. Preserve previews on reorder.

POST /v1/restore with the same shots payload as render. Validate the full list against the local supported files and bounds, apply defaults, preserve duplicates and order, and return the recommendation response shape without scoring or rendering. This operation does not probe clip duration or decode media. The UI retains the previous plan on failure.

## Social Media Studio · v1.2 API

- R6 · POST /v1/stories with an empty JSON object or optional limit from 1 to 25 and vision boolean. Sample the collection once, then calculate three independently editable shot lists. Cinematic prioritizes detail and lower sample changes, up to three seconds per shot. High energy prioritizes frame differences and uses 1.2-second cuts. Food & travel starts with a tagged food shot where available, then follows filename order. Every initial plan has at most 900 frames. Short inputs may yield similar plans. Empty results cannot be rendered.
- R7 · The optional Swift Vision helper reads JPEG samples via stdin. The LabelProvider boundary in stories.py isolates strategy rules from the source of labels. Local labels override automatic tags. Integrations may supply labels.json without changing the renderer. Do not send personal media to cloud services by default. No cloud model connection is implemented.
- R8 · Render each plan through the existing render operation. GET /v1/preview/{id} streams the MP4 including single byte ranges for renders created by this server session. Disk files remain available after shutdown. The batch runs in series and stops at the first failure. The preview is silent and effects remain baked per shot.
- R9 · Start.command chooses a trusted source folder and starts the loopback service. Install.command requires Homebrew and asks before installing missing tools. Neither script is signed. Verify installation, launch and import on a real Mac before release.

## Phone approval and proximity transfer · v1.4

- R10 · An iOS 18+ client requests permission when the user searches. Honor limited access and a date interval. Consider up to 100 latest authorized images or videos, then exclude screenshots and screen recordings where the system supplies the subtype. Disable PhotoKit network access. For long videos compare up to three two-second candidate windows. Vision aesthetic score, utility penalty and favorite bonus rank each asset. Select up to 15, put the top result first, sort the rest chronologically and expose remaining candidates as unchecked alternatives. The duration control edits still holds and video lengths up to 60 seconds. Limit kept items to 25.
- R11 · The user explicitly approves the current ordered subset before packaging and chooses the nearby Mac via AirDrop. No custom wireless listener. No iCloud Drive staging. The system share sheet controls transport. Automatic proximity transfer without confirmation is outside this iteration. No private media should enter Git. A full-resolution asset failure aborts preparation rather than silently removing approved content.
- R12 · Transport-independent contract is one ZIP with a shots.json array and only the referenced files. Each file is a numbered JPEG or complete original MOV, MP4 or M4V. Never shorten a selected video for transfer. Use original PhotoKit playback for marking and the original video resource for copying. Preserve start as the source in point. Preserve the requested duration in seconds and use cut as default. Never transmit Photos library IDs. Mac POST /v1/handoff with {} checks the configured folder for a regular manifest up to 64 KiB, validates the complete plan through restore, and returns available plus plan data. Missing manifest returns available false. Invalid input cannot trigger recommendation. The desktop loads the saved edit first and asks before replacing it.
- R13 · Verify physical-device permission states, suggestions, keep switches, drag order, video trim boundaries, AirDrop cancellation and successful transfer, then compare output against phone selections to within one 30 fps frame. Local-only originals should work without an internet connection. Physical validation remains open.

- R14 · For iPhone cuts use start plus seconds as the exclusive out point. A second out field would drift during edits. Preserve both values in shots.json. Show available head and tail durations. The user must be aware that full original content and metadata are included. Do not silently fall back to shorter copies.
- R15 · Reel.fcpxml declares full source video duration, absolute URL and source-relative in points. The sequence is 30 fps and uses frame-rounded edits. Preview.fcpxml is the old rendered reference timeline. Check actual Resolve handling of rotation, variable frame rate, embedded timecode and retiming before release. The initial implementation assumes zero-based source timecode.

## iPhone editor v0.4 · HTTP API remains 1.4

- R16 · Each named ReelDraft has an independent UUID, modification date, search dates, mute and fade preferences and an ordered list of Mark values. A Mark contains a device-local Photos ID, keep flag, start and seconds. Persist JSON atomically in Application Support/Reels, excluded from backups. Do not transfer private draft IDs. Duplicates copy decisions only. Preserve unreadable files and warn rather than overwriting them.
- R17 · Save committed edits, including a completed trim, on change and when leaving the editor. Preserve unchecked shots. A reversible stack retains up to 50 recent edits for the open project. New edits clear redo. Missing selected sources must not silently disappear. Permit retry or explicit deselection. Reopening must not rerun selection.
- R18 · Build the timeline from kept marks in display order. A segment owns the half-open interval from its cumulative offset to its end. Convert a global playhead to a source position by adding elapsed segment time to the original in point. Playback and packaging must use the same order and timing. The underlying assets are immutable.
- R19 · Display full-screen vertical playback, pause, replay, previous and next, seek on release, original audio mute and optional fades through black. These are local review preferences. Neither the preview controls nor draft history change the AirDrop or Resolve contract. Review uses in-memory photo thumbnails and on-demand AVPlayer items. It is not a frame-accurate render.
- R20 · Provide a reproducible two-source Resolve test fixture using synthetic media with visible handles. File validation on CI is separate from import and editing on a physical Mac.

## Local creative planning v0.6

The user prioritizes free features. Preserve a working path without paid APIs, subscriptions, Studio-only filters, cloud inference or personal media in CI. Existing hardware and local tools are assumed. No new HTTP endpoints are required. The project format adds optional fields so v0.4 drafts can open without generated versions.

- R21 · For each candidate, Apple Vision classifies up to three sampled frames and the aesthetic request supplies quality. Brief uses lowercased keywords, simple plurals, profile synonyms, pace and explicit second targets. Prefer relevant frames with favorite and utility adjustments. Do not claim full conversational or geographic understanding. Automatic profiles use label counts, with travel as the fallback.
- R22 · Planner is Foundation-only. Score candidates separately for Cinematic, High energy and Story. Suppress near duplicates by comparing 16 by 16 pixel samples. Do not delete alternatives. Preserve the target as an upper bound before manual changes. The active cut lives in marks and the other two are snapshots keyed by style. Switching exchanges them. Rescanning replaces all cuts. A no-media scan preserves the previous edit.
- R23 · Creative directions are manual hints. The optional directions.json sidecar is an array with one-based shot, timeline offset in seconds, seconds and suggestion. Never include Photos IDs, prompt or caption in it. Match through the original shots.json filename when assembling the desktop timeline, deriving offsets from the new cut. Ignore missing or malformed hints. Emit source-relative markers plus a time-coded Directions.txt fallback for non-cut hints. Preserve the original-linked and rendered timelines.
- R24 · Learn from explicit inclusion changes only. Bound each local label weight to plus or minus 0.2 and its aggregate influence to 0.4. Reset on request. Copyable text uses a local template. Store optional planned date and one posted selection per project. Duplicating clears the copy’s planned date and posted record. No external posting.
- R25 · CI uses standard hosted runners. Test with synthetic material only. Physical classification accuracy, source availability and Resolve marker interpretation require real-device validation.

## v0.7 · foreground transfer and offline finishing

- R26 · Keep AirDrop. Find _reeldirector._tcp via Bonjour and require explicit project and recipient confirmation. Use Network.framework TLS PSK with a temporary random 128-bit key. No key persistence. No unattended sending. Photos are JPEG derivatives. Videos remain full original resources. The user may cancel or resubmit.
- R27 · Length-prefix JSON with a four-byte unsigned big-endian count capped at 65536. Inventory contains name, size and SHA-256 digest for each file. Receiver returns a JSON byte offset per file, then consumes that many fewer raw bytes. Store partial data in up to 1 MiB blocks. Verify the complete hash before copying, validate shot references and publish by folder rename. Return JSON string saved only after publication. A repeat avoids identical payload bytes but creates another snapshot. A lost acknowledgement may leave an extra project. Delete corrupt cache entries on hash mismatch and retry manually.
- R28 · Optional Mac tools produce a person cutout and behind-person title for one still, audio attack timestamps and local whisper.cpp SRT. No video tracking, automatic retiming or cloud inference. CLI only. HTTP v1 unchanged.

- R29 · Before inventory, both peers send fresh 32-byte nonces and exchange CryptoKit HMAC-SHA256 proofs over a role byte (sender 0, receiver 1), sender nonce and receiver nonce. Use HKDF-SHA256 with ReelDirector-v1-session info and 32-byte output from the session key. Close on mismatch. Disable TLS session tickets and resumption.

## v0.8 · optional local derivatives

- R30 · QR encodes ReelDirector-v1 followed by a colon and the existing 16-byte key in Base64. Request camera access only on demand. Preserve manual entry, receiver selection, explicit approval and R29.
- R31 · Read cut-only phone shots in order. Never overwrite inputs. Edit.json stores fps 30 and cuts containing file, source start, frames, timeline offset, lead and tail in frames. Snap only earlier by at most six frames to a local audio attack. Leave the last duration alone. For adjacent selections at least 12 frames each, prefer six frames of incoming lead, then outgoing tail, then hard cut. A still can always supply extra frames. A crossfade consumes exactly the extra frames. These choices affect Montage.mp4 only. The original-linked timeline stays independent.
- R32 · Reuse Vision segmentation over a PNG sequence. Follow the weighted horizontal center of all people, blend 14 percent toward each new measurement and hold the previous center if the mask is empty. A separate vertical render fits 1080 by 1920. Deliver alpha and animated title derivatives. Limit work to 15 seconds at 30 fps and 1920 pixels per side before cropping. No identity tracking or automatic posting.
- R33 · Optional two-to-four-photo collage and SRT to highlighted ASS with optional video burn-in. Highlight timing is evenly divided inside each cue. All additions are local CLI adapters. Existing v1 HTTP contract and editable timelines unchanged.

## v0.9 · Local social export

- R34 · POST /v1/render without social retains the existing contract. With social, validate settings and produce an additional Social.mp4, Cover.jpg and Social.json. Session-scoped GET /v1/social/{id} supports ranges. GET /v1/cover/{id} returns a JPEG. Do not accept arbitrary output paths. Never post to Instagram.
- R35 · Score three samples per rendered shot at 22, 50 and 78 percent, collapsing duplicate frame indexes. Use the existing 18 by 32 luma scorer. Record a one-based cover shot and zero-based frame within it. A hook adds a centered zoom for 24 travel, 30 food, 15 adventure or 36 cinematic frames. No reordering.
- R36 · Encode vertical 1080 by 1920 H.264 at 30 fps, CRF 17 Reel or 21 Story. Both use fast-start. Apply preset contrast, warmth and saturation with optional per-shot luma compensation capped at 0.065. Optional labels use only manually entered text and dates. No automatic GPS extraction.
- R37 · Plain video cuts support doubled duration or a duration-preserving sinusoidal time curve from 12 frames upward. No invented intermediate motion. Normal speed can opt into trimmed audio using the original in point, stereo 48 kHz with silence padding, AAC encoding and no audio outside the selected duration. Reject original audio with speed effects. Social derivatives do not rewrite phone marks, the original preview or the Resolve timeline.

## v0.10 · Resolve editing and local return

- R38 · Mac Return.command stages one explicitly selected completed master in a temporary directory. Limit phone copy to 4 GiB. Keep originals and the existing phone upload protocol unchanged. New Bonjour service _reelreturn._tcp uses the existing session authentication with a separate random key. The sender closes after one acknowledged return or a 15-minute offer window. No directory browsing or transmitted paths.
- R39 · After approval and R29 authentication, the phone sends framed JSON string return-v1. Mac sends a framed size and SHA-256 digest object. Phone validates bounds and digest syntax, sends framed resume offset, reads remaining binary in blocks up to 1 MiB, verifies and publishes by rename. A verified duplicate returns the full offset. Phone sends framed verified string after local validation. An interrupted return can resume identical bytes. Delete mismatched partial data. A lost acknowledgement can leave a valid local file.
- R40 · Use Application Support/Finished with backup exclusion. Filter the list by completed MP4 files. Play, share, discard partials, delete and add to Photos are user actions. The local transfer has no Photos permission dependency. Photos access for saving is add-only and initiated by a button. Foreground only.
- R41 · Preserve standard Reel and Preview FCPXML and add Sources.fcpxml with separate still resources, original videos and markers. Add Dissolves.fcpxml only for eligible pairs of plain cuts at least 12 frames each. Allow six 30 fps frames on either side, treating stills as extensible. Keep the clean edit unchanged. Export Cuts.csv and Resolve.txt. Resolve interpretation requires a physical test.
- R42 · Optional captions use the clean XML clip offsets and durations, skipping blank caption cells. Preserve SRT as the text source. Separate ProRes 4444 titles support an SRT of up to five minutes from timeline zero. No new HTTP endpoint or remote file selection. The existing render job folder carries additional files.

## v0.11 · Portable studio

- R43 · Preserve iPhone selection and the existing v1.5 HTTP contract. Run shared director, FFmpeg and browser UI locally. Queue snapshots shot metadata and a look, references local files, claims pending jobs by rename, and records output IDs or failure. No cloud job broker.
- R44 · Linux uses the existing authenticated Nearby and return protocols over TLS PSK, one successful transaction per invocation. Avahi advertises the service port. Keep user approval and never publish a key in discovery metadata. Private IPv4 LAN only.
- R45 · Optional BlueZ service data UUID 701507c3-a9f0-4a41-913a-840825cb4300 indicates upload. Last digit 1 indicates return. Payload is four private IPv4 octets followed by two network-order port bytes. Only scan on user action. Require independent QR or key authentication. No Bluetooth-only file transfer.
- R46 · Linux Resolve compatibility generates full SDR DNxHR SQ MOV with PCM audio and preserves separate phone marks. Reject duration drift above 100 ms. Keep Apple-specific segmentation separate. Isolate the optional Compose render worker from networking.

## On-demand laptop mode

- R47 · The primary Linux target is an intermittently powered laptop. Require a local network only during explicit transfers. Never require a permanent server. Render the new receipt independently and offer earlier completed outputs in subsequent sessions. Local queue ownership uses a single exclusive process lock. Restart interrupted jobs on explicit offline resume. Do not automatically retry failures or delete source media.

## Linux server and elastic rendering roadmap

- R48 · Retain Linux server support as a first-class deployment target alongside the offline laptop. Keep editing logic independent of the UI, scheduler and storage provider. The local filesystem queue and single-worker lock remain local adapters. They cannot coordinate a cluster.
- R49 · Evaluate two remote execution adapters using the same versioned render job. One provisions temporary Linux workers and tears them down. The other submits managed serverless container jobs that scale to zero. Both must work without keeping the phone or laptop connected after verified staging. Compare total upload, queue, startup, render and retrieval time and total cost on identical synthetic projects. Keep the local path available even if cloud access fails.
- R50 · A portable job references immutable media by logical ID and digest, approved shot order and non-destructive marks, preset, engine version and output requirements. Resolve paths on each worker. Never send workstation paths, pairing keys or Photos identifiers. Stage a source once per authorized project. Preserve full originals locally. Keep editable timeline references remappable on download.
- R51 · Parallelize independent projects and creative variants first. If a single long edit needs acceleration, partition at validated boundaries with sufficient transition handles, maintain frame and audio continuity and verify the assembled output. Multiple workers alone do not accelerate a sequential encode. Keep interactive Resolve finishing on the workstation.
- R52 · Use durable job state, expiring worker leases, bounded retries and a single verified result per job ID. Enforce worker, runtime and spending limits. Stop compute on completion, failure, timeout or cancellation. Reconcile orphaned resources independently of workers. Keep verified results available for later retrieval under an explicit retention policy. Track storage and network charges separately.
- R53 · Cloud execution is opt-in and unimplemented. Do not provision resources, upload private footage or incur charges without explicit approval. Never route a local job to the cloud automatically. Use synthetic data for the first distributed test.

## R54 · Portable jobs v1, local prototype

Use a SHA-256 ID over canonical JSON including version, engine, ordered content digests, extensions, marks, look, audio flag and fixed output profile. Copy each distinct source once into the local object store. Run only trusted local jobs. SQLite coordinates independent look renders using 60-second renewable leases, unique attempt tokens, two total attempts and one-hour attempt limits. Cancellation revokes ownership. Only a matching token with a running, unexpired lease can publish the verified result directory or record a failure; the result rename happens inside the same write transaction. Work uses separate scratch directories named `.work-<token>-…` and process groups. Each renderer watches its coordinator and kills its own process group, including FFmpeg, if the coordinator disappears. Interrupted attempts restart after expiration on the next run. Every `work` run first sweeps files a hard stop left behind: result folders not referenced by any job, plus progress files and scratch folders whose token has no live lease, and legacy or staging `tmp*` folders older than two hours. The sweep holds the write lock, never follows symlinks and never touches the object store or a live lease. `portable.py sweep` runs it on demand. SQL uses single-quoted literals so strict SQLite builds accept every statement. This is a local adapter, not a network database. No provider, cluster or automatic remote routing is enabled.

## R55 · Perspective title keyframes

Portrait accepts either a fixed quad or version 1 JSON at 30 fps with keys containing frame and quad. Start at zero. Require increasing clip-relative indexes and convex clockwise normalized corners at every rendered frame. Linearly interpolate corresponding points, then hold the final pose. Center the title in the mapped surface before foreground occlusion. Keep original media unchanged. Preserve chosen geometry as Placement.json. No semantic surface detection or scene-cut handling yet.

## R56 · Automatic rectangular surface placement

Opt in with --auto-surface. Mac Vision supplies up to 12 rectangles per extracted frame and a 16 by 16 luminance sample. Rank the opening candidates by normalized area times confidence. Associate subsequent candidates by maximum corresponding corner distance, bounded area change and confidence. Reject ambiguous divergent matches and likely cuts. Require first and last observations and at least 80 percent coverage. Interpolate short gaps with R55 validation under R57. On rejection, record a reason in Tracking.json and use stationary placement throughout. Successful geometry is saved as a reusable v1 placement. No identity tracking, sign recognition, background restoration or cloud processing. HTTP unchanged.

## R57 · Explicit surface review and obstruction handling

The --pick-surface mode exposes only the extracted segment and precomputed geometry through a short-lived loopback session. Require a valid explicit choice before compositing. Reject invalid tracks without silently substituting another target. Automatic mode retains stationary fallback. Require three consecutive observed positions with prediction error below 0.012 normalized units before using constant-velocity extrapolation to rank matches. Limit prediction error to 0.035 and allow up to five consecutive missing frames only with stable motion, two otherwise. Preserve the 80 percent observation rule, first and last observations and geometric validation. No claim of semantic identity tracking. No changes to the public v1 HTTP API.

## R58 · Environmental lettering and Seattle test

Keep plain text as the default. Road credits move downward through a fixed road trapezoid unless a placement is supplied. Graffiti uses slanted outlined lettering and a colored shadow. Both paint styles combine deterministic wear with scene luminance. Billboard replaces the selected plane with opaque alternating cards and requires user-chosen geometry. Separate cards or credit lines with a vertical bar. Preserve foreground occlusion, originals, Lettering.json settings and Placement.json geometry where applicable. No background reconstruction or automatic road recognition. New launcher shortcuts also expose stationary placement and depth montage. No HTTP changes.

## R59 · Local editing dashboard

Offer a loopback-only Ubuntu and Mac interface over registered project IDs, the existing v1 editor and the persistent Portable queue. Preserve the single-folder service. Read the approved cuts without modifying originals. Batch one to four looks with one or two workers. Report per-shot progress separately from final encoding. Compare up to three completed exports. Retry explicitly after cancellation or failure. Keep pairing, delivery, Apple-only effects and Resolve separate. No persistent server or cloud deployment.

Report capabilities independently for local editing and Linux transport. Export a diagnostic summary without project identifiers, paths, credentials or footage. On iPhone show upload coverage including cached bytes and wait for the receiver acknowledgement before reporting success. Preserve transfer outcomes during discovery updates.

## R60 · Dashboard reception

Supersedes R59 separation of pairing. Keep the browser service on loopback. Require explicit start through same-origin JSON, one active session, a private LAN selection on Linux, optional BLE hints, native Swift on Mac, QR with manual fallback, stop and 900-second expiry. Keep keys out of URLs, diagnostics, browser storage and terminal messages. Only a current local session can show the key. Preserve the existing authenticated protocol and use Inbox/Reel-* for full sources and approved cuts. Refresh the dashboard after success. Keep standalone CLI compatibility.

## R61 · Dashboard return

Resolve a single completed Portable result token server-side. Reject arbitrary paths and symlinked exports. Stage a temporary phone copy using phone_export.py. Use a fresh pairing, report success only after the phone acknowledges verification and remove the staged copy on normal exit. Preserve the master. Support stop during preparation. Keep the existing external Resolve return commands. No unattended upload or publication.

## R62 · Scene-directed edits

Opt in per manual batch or via automatic receipt. Derive deterministic cues locally from up to six small grayscale vertical samples per approved range. Choose effects using inter-shot luminance change, movement, still type, duration and look. Keep order and marks. Store per-shot cues and decisions in a directed-1 manifest that participates in job identity. Keep social-1 available. Recommend title bands from low texture, slow motion on high motion and time-lapse on sustained mild motion. No semantic or face analysis. Never retime the approved sequence automatically. Treat generated manifests as local trusted data.

## R63 · Receive, render and review

Bind automatic work to the exact completed upload reported by the authenticated helper. Use only its Travel, Adventure and Cinematic job IDs and one worker. Stage phone copies after all three succeed. Launch a separate temporary return with fresh credentials. Each pairing has its own 900-second window. Never reuse the upload key. Review is an explicit opt-in on both sides. Retain single-file return-v1.

After normal authentication a review client sends the framed string review-v1. The server sends one framed JSON array of 1–4 objects containing look and movie (size and digest), followed in order by the standard offset, raw suffix and verified acknowledgement exchange per file. No paths cross the connection. Client validates metadata, verifies each file independently, resumes by digest and records the look locally. Download all versions before choosing which to save or share. On timeout, cancellation or restart retain completed jobs for individual return. No remote publication. Automatic sessions do not survive server restarts.

## R64 · Styled derivative

Expose an opt-in style action for approved phone cuts, independent of automatic batches. Retain source order, originals, phone marks and existing Resolve timelines. Sample motion and texture on the approved range. In automatic mode use slow playback for active video and a sinusoidal speed ramp otherwise. Sample existing frames without optical flow. Apply fades and pixelation on incoming shots. At 30 fps, align interior cut boundaries to detected soundtrack attacks within six frames subject to the retiming bounds. Use the chosen soundtrack only. Animated typography uses the low-texture band on the opening shot. Mac depth and tracked perspective modes reuse Vision and preserve available tracking reports. Verify frame count before marking a styled export ready. Expose verified results via compare and single return. A style render is a foreground task without queue retry.

## R65 · Local reference style

Register regular files by opaque ID under References and Music. Accept recorded video or a version 1 JSON recipe. Analyze at 10 Hz up to 120 seconds. Estimate boundaries from luminance deltas, dips, repeated quadrants and motion variability. Recipe fields are version 1, fps 30, and 1–400 segments with frames (1–3600), effect (cut, fade, pixel, tiles) and motion (normal, slow, ramp). Pixel is available for authored recipes. Cycle segments through the ordered shots. Confine target durations to half through twice the approved frame count. Preserve distinct source and output lengths in StyleEdit.json. Never execute recipe text or mix in reference media. Screen capture import currently uses local desktop files. No platform API, link scraping or automatic posting.

## R66 · Phone creative direction

The iPhone editor's Creative direction section stores an optional brief of up to 500 characters and one optional reference recording per draft (`ReelDraft.editBrief`, `ReelDraft.referenceID`). Named references live in a local library on the phone. A reference must be a local Photos video that is not one of the selected shots; network download is disabled and staging fails with a clear message otherwise. Transfer adds `brief.json` (`{"text": …}`, at most 64 KiB) and `reference.bin` (the entire original resource including sound and metadata) beside the shots. Receivers accept 2–29 package items and exclude both files from the shot manifest check. Packages without them are unchanged.

The desktop reads the brief with fixed local rules in brief.py. No model, network call or filter text is derived from it. Recognized cues are title (quoted text, words placed `behind …`/`on …` after put/write/show, or words after title/text), mode (depth for "behind me/us/people/the person", surface for billboard/perspective/road/wall/sign, otherwise pop), motion (normal, slow, fast for time-lapse/speed up, ramp), opening-only, effect (cut, pixel, tiles, fade), grade (cinematic or vivid), beat sync unless negated, mute and a trailing @handle. Unquoted words after put/write/show without a placement are never a title, so ordinary sentences are not burned into the video. `/desk/interpret` returns the parsed cues for preview. The style action accepts `brief`, `reference: attached` for the phone recording and `mode: auto`, which takes the brief's mode on Mac and animated words elsewhere. Beat sync without music and without mute is rejected. Applied cues are written to Direction.json; an @handle becomes a closing caption in the last 1.8 seconds. Unrecognized words are ignored.

## Android client · R67–R70

Design: [docs/superpowers/specs/2026-12-29-android-app-design.md](../docs/superpowers/specs/2026-12-29-android-app-design.md).

- R67 · Android is a second phone client in `Android/` (Kotlin, Compose, minSdk 29). It sends the same package as `Transfer.stage`: entire originals named `001`–`025` (`mp4`, `mov` or `m4v`; other containers are refused, never transcoded), photos as JPEG (non-JPEG converted at quality 95), `shots.json` with sorted keys and effect `cut`, `directions.json` always, `brief.json` only when non-empty, optional `reference.bin`. It uses the unchanged v1 protocol: `_reeldirector._tcp` and `_reelreturn._tcp` discovery with manual private-IPv4 fallback, TLS 1.2 PSK `TLS_PSK_WITH_AES_128_GCM_SHA256` with identity `ReelDirector-v1` (Bouncy Castle), the HKDF/HMAC session proof, resumable upload acknowledged by `saved`, `return-v1` and `review-v1`. Sockets bind to Wi-Fi only. The key is held in memory only. M1 picks through the system photo picker and needs no media permission. Interop is tested on CI against the real `linux_peer.py`. Physical-phone validation is open.
- R68 · Planned (M2). On-phone basic render with Media3 Transformer; bundled LGPL-only FFmpeg (arm64-v8a, hardware H.264 via MediaCodec) for probing, the `reel.py` pixel/tiles/slow/fast effects and fallback.
- R69 · Planned (M3). Linux container server with host networking, the host's Avahi over D-Bus, the studio root mounted at the same absolute path and Resolve installed natively. Published to GitHub Container Registry.
- R70 · Planned (M5). Signed release APK on GitHub Releases from an `android-v*` tag; the owner holds the keystore.
