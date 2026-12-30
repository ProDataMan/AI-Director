# Reel Director · iPhone first

[Seattle first test and troubleshooting](SEATTLE.md)

[Linux installation, Bluetooth discovery, wireless return and queue](LINUX.md)

[Android app: build, install and test](../skills/android/SKILL.md)

## Ubuntu and Mac editing dashboard

Run these commands from Reels on the editing laptop. On Ubuntu install local editing tools with `sudo apt install python3 ffmpeg`. For wireless setup see [Linux](LINUX.md). On Mac use the existing Install.command instructions below.

```bash
bash Dashboard.command --doctor
bash Dashboard.command
```

Open http://127.0.0.1:8765 if your browser does not launch. Stop any previous editor on that port first. Keep the terminal open and laptop awake. Use Control-C after jobs finish. No account or permanent service is required.

1. Under **iPhone transfer**, choose **Receive project** and pair as described below. The list refreshes after receipt. The dashboard scans Inbox/Reel-* under ~/Videos/AI Director on Linux or ~/Movies/AI Director on Mac. For an unpacked project or local folder run `bash Dashboard.command --project "/path/to/folder"`. Use trusted folders only. The optional `--root` changes the entire workspace.
2. Select a project. **Open editor** loads the phone sequence for manual changes and timeline creation. Save your edits before navigating back. Manual outputs go under Edits. Without shots.json use the editor first.
3. Batch rendering always uses the saved phone cuts. Choose Travel, Food, Adventure or Cinematic and enable camera audio if wanted. Start with one worker. Two workers need more RAM. Rendering also drains pending jobs across projects. Identical jobs reuse prior results.
4. Choose **Compare** for up to three exports. **Play together** starts muted playback. Click **Send to iPhone** beside the preferred export. You can also save the MP4. Batch outputs live under Portable. For Resolve use the original project in the editor.
5. Cancel stops a queued or running job. **Retry** requeues failed or cancelled work. **Run pending jobs** restarts waiting jobs including interrupted renders once their 60-second leases expire. Shot estimates exclude final encoding. Keep space for full sources, cached copies and outputs.
6. Check **System checks & troubleshooting** and download **Save report** for a local JSON summary. Review it before sharing. It includes system capabilities, load, space, looks, attempt counts and states. It excludes paths, media, identifiers and keys. Terminal logs can contain private data.

### Style an alternate cut

Start the dashboard once to create **References**, **Music** and **Styles** under your AI Director workspace. On Ubuntu the default is ~/Videos/AI Director. On Mac it is ~/Movies/AI Director.

1. Copy a local screen recording (MOV, MP4 or M4V) into References. Use a clip you have permission to analyze. Optionally add your own soundtrack to Music. Supported extensions are WAV, MP3, M4A, AAC and FLAC.
2. Click **Refresh projects**, select the received project and expand **Style an alternate cut**. Choose a clip, a saved JSON recipe or **Automatic**. Select music if desired. Styled exports are silent without music. They do not include camera or reference audio.
3. Enter an optional title. Animated words use FFmpeg with libass. On Mac, Behind a person and Perspective use Swift and Vision. Use a shot lasting at least one output second. Review the result for placement and occlusion. If detection fails, look for a stationary or animated fallback.
4. Click **Render styled cut**. Use Compare, Save MP4 or Send to iPhone on the Styled result. This is a single return. Leave the iPhone batch toggle off.
5. Refresh projects to use the extracted recipe with another sequence. Each render has a separate Styles folder with Social.mp4 and StyleEdit.json. A recording also produces Recipe.json and a reusable JSON copy under References. Rename that copy for easier selection.

**Creative direction from the iPhone.** In the editor, open **Creative direction** and type what you want, for example *Slow motion intro, put SEATTLE behind me, fade, end with @myhandle* (up to 500 characters). Optionally name and attach a screen recording from your library as a style reference. It must be a local video that is not one of your selected shots. Sharing sends the entire original recording, including sound and metadata. On the desktop, the received project fills **Creative direction** and offers **Attached phone recording** as the reference. Click **Preview instructions** to see what was recognized before rendering. Only listed cue words apply; anything else is ignored. A title is taken from quoted text, from words placed *behind* or *on* something, or from words after *title*. Beat sync needs a soundtrack unless the brief says silent.

The analyzer samples the first two minutes. It estimates cut rhythm, dips to black, repeated quadrants and motion changes. Camera movement can look like a speed effect. It does not identify exact editing settings, download social posts or reuse reference imagery. Timing changes affect the derivative only. A nearby music attack can move a cut by up to six frames. The original marks and files stay intact.

For scripted use, run from Reels with an unused output directory. All flags are optional.

```bash
python3 style_recipe.py "/path/to/project" "/path/to/new-output" \
  --reference "/path/to/recording.mov" --music "/path/to/song.wav" \
  --title "Seattle" --mode pop
```

### Automatic Director review

Update both the iPhone app and desktop checkout. Before receiving a project choose **Auto-render three versions for iPhone review**. Turn on **Camera audio** below the projects list if you want sound. Leave it off for silent edits. Choose **Receive project** and send the full approved sequence as usual.

The laptop renders Travel, Adventure and Cinematic with one worker, independently of the manual look checkboxes. It opens a new return session with a fresh key when all three are ready. No desktop clicks are needed between upload and review. Keep the laptop awake with the lid open. The initial key does not grant access to completed videos.

On iPhone open **Finished videos → Receive from computer**. Enable **Receive all Director versions**. Scan the new QR within 15 minutes and approve the download. Tap Done, open each named version and use Save to Photos or Share on your favorite. All three full phone copies download before selection. Check free space first. Nothing posts automatically.

For a previously received project, check **Director effects for manual batches** and pick your looks. Expand **Director notes** in the queue. The editor applies cuts, fades, pixelation or tiling according to image changes, motion and look. It suggests a less busy title region and potential speed edits. The regions do not detect faces or read text. Retiming and titles remain manual to preserve your approved timing and avoid unwanted lettering.

Stopping pairing during rendering suppresses automatic delivery. Use job cancellation separately to stop renders. After interruption or expiry, use Compare → Send to iPhone for individual results with the batch toggle off. The persistent queue survives restarts. The live pairing and automatic return do not.

### Pair inside the dashboard

Use your own computer on a trusted private network. Keep both devices awake. On Linux, install the wireless tools described in LINUX.md, check TLS PSK in diagnostics and select the laptop’s LAN address. Bluetooth discovery is optional. On Mac, install Swift with Xcode and allow local networking. The first pairing may pause while the receiver compiles.

1. Click **Receive project**. On iPhone, open the approved project and choose **Share full sources → Nearby computer**. Scan the QR or manually enter the temporary key, check the computer and approve. After receipt, confirm the duration and sequence before rendering.
2. Under **Compare exports**, choose **Send to iPhone** on a completed batch render. Wait for the temporary phone copy. On the iPhone choose **Finished videos → Receive from computer**, pair with the new key and approve. Check for **Verified on iPhone** and play the video. The desktop master stays intact. Use Return.command or studio.py return for external Resolve exports.
3. **Stop pairing** ends a session. Closing the browser tab alone leaves the local server running. The dashboard stops a session after one success or 15 minutes, including transfer time. If interrupted, pair again with the same media to use available cached data. Keep the key private and avoid screen sharing. The local dashboard is shared across browsers on this computer. It has no separate user login.

If Linux discovery fails, check Avahi and confirm you selected the correct private interface. If there is no QR, use the manual key. If delivery preparation fails, check free storage, FFmpeg and the 4 GiB phone-copy limit. The command-line receiver and delivery tools remain available as alternatives. Do not start a second listener for the same operation.



## Start on the iPhone

1. For a development installation, open ReelDirector.xcodeproj in Xcode 16 or newer on a Mac with the iOS 18 SDK or later. Choose your signing team, use a unique bundle ID if required and run the ReelDirector target on your iPhone. This is source code for a development build. There is no TestFlight distribution yet.
2. Tap **New project**, name the draft and pick a date range. Enter a brief or leave it empty. Tap **Suggest a Reel** and allow full or limited Photos access. The app considers the latest 100 authorized items in the range, excludes screenshots and, on supported iOS 26 builds, screen recordings and requests local content only. For a long trip, narrow the dates.
3. Compare the three versions and review each sequence. Use the switches to drop or restore items, including alternatives below the suggestions. Tap **Edit** and drag to reorder. Tap a thumbnail for duration, video start and selection playback. Use Done to return. Re-scanning replaces the current list after confirmation. The app saves committed changes on this iPhone. **Undo** and **Redo** retain up to 50 revisions during the current editing session.
4. Tap **Play Reel** to review the approved sequence, then **Done**. Tap **Share full sources**, choose **AirDrop / Share Sheet**, then AirDrop from the system share sheet, then select the nearby Mac. Stay nearby with Wi-Fi and Bluetooth enabled until the transfer completes. No iCloud Drive folder, Photos sync or cloud AI account is needed. The app never chooses a recipient automatically. The share sheet also exposes other destinations. See below for resumable transfers.
5. Only kept items are packaged. Every selected video travels as the full original MOV, MP4 or M4V, including audio, metadata and material outside the marks. Previous Photos edits are bypassed so the marks refer to the original. Review the entire recording before sharing. If the local original is unavailable or unsupported the export stops. Photos remain JPEGs. A locally cached thumbnail does not guarantee full-resolution availability. If export stops, remove that item or choose a local original. Packaging needs temporary room for the copies and ZIP.

## Offline creative tools in v0.6

Try **Make a 30-second cinematic sushi and train Reel**. Choose the dates yourself. The local parser recognizes subject keywords, pacing words and a 5–90 second target. It uses Apple Vision image labels, visual quality, sampled frame changes and your project preferences. It does not resolve place names or identify people. Topics boost ranking rather than restricting results. Check the topic match count before trusting a suggestion. Dates limit the search to the newest 100 eligible items. A scan may take time.

- **Cinematic** favors detail, leads with a strong image and follows with longer chronological shots.
- **High energy** favors changing frames and short cuts. Frame change is a heuristic and can also pick camera shake.
- **Story** keeps the selected shots in capture order.

Choose Automatic or pick a profile for travel, food, road trips, snow sports, nightlife, pets or restaurant promotion. Switch versions without rescanning. Each version remembers order, keep switches, timing and effect choices. Rescanning replaces all versions. A maximum of 25 kept items and available source length may make the result shorter than requested. Similar items stay available as unchecked alternatives. Each keep switch nudges the project’s label preferences for the next scan. Reset preferences to clear this influence.

Tap an effect name beneath a kept item to change its suggestion or choose Cut to remove it. **Share full sources** packages only the active cut and includes directions.json. On the Mac, render the approved sequence. Look for Directions.txt and markers in Reel.fcpxml. The cues are instructions for manual editing. They do not invoke paid effects or modify the originals. The text list remains available if Resolve ignores markers.

**Caption and publishing** provides local caption and hashtag templates using the project name and style. Edit after copying. The planned date is a personal note shown in the project list. Marking a selection as posted stores its IDs on this phone so future scans can skip those items. Each project has one posted snapshot. Duplicate a project to track a separate post. There is no Instagram connection, publishing job or remote calendar.

## Drafts and playback

Use **Projects** to return to your library. Tap a title to reopen, or use the copy icon to try another edit. Order, hidden alternatives, marks, dates and preview choices are stored as local references. Removing the app removes local drafts. Deleting a source or changing Photos permissions can make an item unavailable. Restore access and tap **Retry missing items**, or deselect the missing item. An unavailable selected item blocks preview and sharing to avoid a partial edit. Drafts do not sync between phones.

Use **Edit** to drag shots. Tap a thumbnail to adjust timing and **Done** to commit it as one undo step. Closing the trim sheet without Done discards that pending adjustment. Reorder, switches and project fields save immediately. Undo history resets on reopening.

**Play Reel** shows a 9:16 review with a playhead across kept photos and videos. Drag the slider and release to seek. Use the previous and next buttons to jump between shots. Mute and black fades affect local playback only. Use the preview settings in the editor to save your preference. Stills use review thumbnails and local videos load at each cut, so quality and timing can differ from the final render. A pause during loading is possible.

## Finish on the Mac

1. Double-click the received ZIP in Downloads. Locate the folder containing shots.json. Keep that file with the numbered clips.
2. In the repository's Reels folder open Start.command. If dependencies are missing, Install.command can install Python and FFmpeg with your approval when Homebrew is present. Scripts are unsigned. The Python command below is an alternative for trusted checkouts.
3. Select the extracted folder containing shots.json. Check the loaded shot count, order and durations. Click **Render for Resolve**. Do not regenerate suggestions unless you want to replace the phone edit. Use **Open plan** to reload a saved file.
4. Find the render in Movies/AI Director. Import Reel.fcpxml into Resolve Free and compare against preview.mp4. Keep both the extracted sources and render folder in place. The desktop preview is silent. Stop the server with Control-C.

## Optional standalone Mac workflow

1. Extract the full main branch ZIP. In Finder open Reels and double-click Start.command. The launcher is an unsigned shell script. Review it before use. If the Mac blocks it, use the Python command below from a trusted checkout. Keep the other files in place.
2. The launcher requires Python 3.9 or newer and FFmpeg with ffprobe and libx264. If missing and Homebrew is already installed, Install.command offers to install dependencies before starting. No installation happens just by downloading.
3. Choose a folder containing a small mix of local JPEG, PNG, MOV, MP4 or M4V files. For this first test use SDR and include one moving clip over three seconds. Convert HEIC photos to JPEG. The app skips subfolders. Pick only media you are comfortable processing.
4. Click **Create three storyboards**. Switch between the three buttons, edit one shot and check that your edits survive switching. Press **Render all three previews**. Scroll down to play the silent results. Each separate output folder in Movies/AI Director contains preview.mp4, shots.json and Reel.fcpxml.
5. Import the preferred Reel.fcpxml into DaVinci Resolve Free. Compare the number of shots, portrait crop, timing and any offline files with the preview. Leave both source and output folders in place. Stop the local server with Control-C in its Terminal window when finished.

**Optional local labeling.** Check the Apple Vision box before creating storyboards on a Mac with Swift and the macOS SDK. This sends a vertical JPEG sample per candidate to a local Swift process. No external AI account is used. Predictions can miss food. A labels.json file in the source directory can supply or override tags, for example `{"002.mov":["sushi"]}`. A source without matching food tags uses filename order for Food & travel. Save each edited list before rescanning. The browser keeps one active collection of plans in memory.

## Developer setup

Start with [the project handoff](../AGENTS.md), [specification](SPEC.md) and [OpenAPI contract](openapi.yaml). For the review UI run `python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" serve` here and open http://127.0.0.1:8765. Use trusted media only. Click Recommend shots, review the list, then Render for Resolve.


## Mac

Install Python 3.9+ and FFmpeg with libx264 and ffprobe. From the Reels directory run the following, substituting the synced source folder and a new output path.

```sh
bash test.sh
python3 reel.py "$HOME/Movies/Selection" "$HOME/Movies/Cut01"
```

Import **Reel.fcpxml** for finishing. It links directly to the extracted full video sources, so you can extend a cut or add a dissolve with frames outside your selection. Keep the extracted media AND render folder in place, since the links are absolute. Verify the in point and both handles in Resolve. The primary timeline retains source audio where present. Stills use rendered clips.

**Preview.fcpxml** uses short silent renders to match preview.mp4, including baked effects. Use it only as a reference. Video effects such as pixelation and tiles must be recreated on the original-linked timeline. Legacy packages that already contain shortened files require a new transfer to recover handles.

For a six-second source with start 1.5 and seconds 2, the selected range is [1.5, 3.5). The full file retains 1.5 seconds before and 2.5 after the selection. The source out point is exclusive. At either end of a recording the available handle may be zero.

## Changing the sequence

By default each file gets two seconds in filename order, with a fade on the first shot. Copy the generated shots.json into the source folder to customize the next render. Only listed shots are used. For example, for a photo followed by two excerpts of a movie, use this array.

```json
[
  {"file":"001.jpg","effect":"pixel","seconds":1},
  {"file":"002.mov","start":1,"seconds":2,"effect":"slow"},
  {"file":"002.mov","start":3,"seconds":1,"effect":"tiles"}
]
```

Start is source time in seconds. Seconds specifies the maximum output duration per shot. Short sources end early. Options are cut, fade, pixel, tiles (four copies), slow (half speed) and fast (4×). Use high-frame-rate video for slow motion. No audio, AI ranking, HDR tone mapping, subject isolation, captioning or Fusion integration yet.

The smoke test generates synthetic footage, exercises all six options, checks timeline offsets and duration, and decodes the preview. The iOS view and Resolve import still need hardware and application testing.

### Review or reopen a cut

Select **Recommend shots** or **Open plan** and choose a saved shots.json from the same media collection. Both the array download and a recommendation object with a shots field are accepted. Opening a valid plan replaces unsaved edits. Missing filenames leave the existing list intact. A matching name does not guarantee the original media is unchanged.

The thumbnail shows the vertical source crop at Start before effects. Change Source or Start to refresh it. Stills ignore Start. If a preview fails, check that the file is readable and the time is inside the video. Use **Save plan** before switching collections.


## Standalone Resolve test while parked

With the Mac dependencies installed, double-click ResolveCheck.command. It creates a new synthetic test under Movies/AI Director and opens its checklist. No phone, personal media or live service is needed. In Resolve Free import Reel.fcpxml from that output. Expect a four-second edit from two six-second originals. Try a 12-frame dissolve, then extend each edge in a duplicate timeline. Look for the red head and blue tail bars. Keep the source folder next to the render folder. The command tests files only and does not control Resolve.

For independent Mac development use a separate checkout or worktree based on the latest main branch. Record device findings in a dated devlog/ entry and update STATE.md on main. Avoid simultaneous edits to the same branch.

## Physical iPhone test · free Personal Team

Use a parked setup. Download the main branch or check it out. Open Reels/ReelDirector.xcodeproj in an Xcode version supporting your phone's installed OS. The phone needs iOS 18 or later. Connect it unlocked by USB, trust the Mac and let Xcode finish pairing. Sign in under Xcode → Settings → Apple Accounts. Under the blue project → Targets → ReelDirector → Signing & Capabilities choose automatic signing and your Personal Team. If required, choose a unique bundle identifier and keep it stable for future installs. Keep signing changes local.

Enable Settings → Privacy & Security → Developer Mode on iPhone after pairing, restart and confirm. Select the iPhone as run destination and press Command-R. If prompted to trust your own developer identity, check Settings → General → VPN & Device Management. Personal Team profiles last seven days. Run again with the same identity to renew. Avoid deleting the app while it holds your only drafts.

Start with two locally stored photos and one 10-second video. Grant limited access to those three, set a matching date range, suggest a Reel and include all three manually if needed. Reorder, deselect and restore, then choose a video start at 2 seconds and length of 4 seconds. Play, close and reopen. Check order, marks and playback. Confirm the Mac receives the entire recording with audio and shows a four-second timeline selection.

## Nearby computer · experimental foreground transfer

Run `bash Receive.command` in Reels on the Mac. Keep both devices awake on the same trusted local network and allow local network access. On iPhone select **Share full sources → Nearby computer**. Use **Scan desktop QR code** and grant camera access, or enter the temporary key shown by the Mac, including any final equals signs. Tap your Mac and approve. Never share the key. Anyone with the key and network access could submit files while the receiver runs. Control-C stops it and a restart creates a new key. Forget key clears the phone field.

Look in ~/Movies/AI Director/Inbox for a new Reel folder. Use that folder directly in Start.command, skipping ZIP extraction. If interrupted, select the Mac and approve again. The phone stages all selected sources each attempt. The Mac keeps a hidden .cache of complete and partial media and saves a separate folder for every successful send. Budget disk space on both devices. To remove cached copies, stop the receiver and remove only Inbox/.cache in Finder (Command-Shift-period reveals hidden files). Published project folders remain. No automatic background send.

## Offline finishing experiments

From Reels use fresh output paths. These commands leave the input untouched.

```sh
swift Portrait.swift "/path/to/photo.jpg" PortraitOutput "ROAD TRIP"
python3 audio_tools.py "/path/to/song.wav" MusicOutput
python3 audio_tools.py "/path/to/spoken.mov" SpeechOutput --model "/path/to/ggml-base.en.bin"
```

For a still, import Behind.png as a finished title card or use transparent Subject.png above an editable Resolve title and the original still. Inspect hair and hands. Vision may miss people. Audio requires FFmpeg and a source with audio. Beats.csv lists possible attacks in seconds from source start. The optional subtitle mode requires whisper-cli already on PATH and a local whisper.cpp model. Review Captions.srt before importing. Use a final audio mix for timeline-relative captions. The silent desktop preview cannot supply speech.

## v0.8 · Mac finishing

Open Finish.command in Reels or run `bash Finish.command`. Use Python 3.9+, FFmpeg with libx264, ffprobe and the Mac Swift toolchain. For caption burn-in the FFmpeg build also needs the ass filter. Each run creates a new folder under Movies/AI Director. Start.command remains the way to generate the editable Resolve timeline. Keep the original iPhone folder.

- **Montage** renders a silent vertical alternate cut with transitions. Extra source frames outside the phone selection may be visible for 0.2 seconds. Review them before sharing. When neither side has enough material, the edit stays a straight cut.
- **Music sync** adds a local track starting at zero and can shorten each nonfinal shot by up to 0.2 seconds to hit a detected attack. It uses the chosen music alone. Short tracks end in silence. Check Edit.json against your original marks.
- **Photo collage** also creates a separate three-second grid with staggered fades using the first two to four approved photos. Unused positions are black.
- **Moving title** takes a video and a range up to 15 seconds. Start with three seconds. Allow space for temporary PNG sequences, potentially several GB. Behind.mp4 animates a title behind detected people. Subject.mov is a ProRes 4444 foreground for layering over titles in Resolve. Vertical.mp4 separately follows the horizontal center of the visible group. All three retain the selected audio if present.
- **Animated captions** takes an SRT file and matching edited video. Pop.ass uses estimated word times from each subtitle interval. Captioned.mp4 contains burned-in highlights. If libass is unavailable the ASS file remains. Proofread the words and timing.

These optional outputs are separate media files. They do not automatically change the Resolve timeline or the iPhone edit. Equivalent commands from Reels with fresh output directories follow.

```sh
python3 finish.py montage "/path/to/Reel-folder" RoadCut --music "/path/to/song.wav" --tiles
python3 finish.py portrait "/path/to/clip.mov" People --start 2 --seconds 3 --title "WEST COAST"
python3 finish.py captions "/path/to/Captions.srt" Titles --video "/path/to/edit.mp4"
```

Keep the Mac terminal private. Both the QR and the text contain the temporary key. Increase terminal width if the QR wraps, or use manual entry. Scanning alone never starts a send.

## v0.9 · Create a social video on the Mac

Run Start.command and choose the received folder with shots.json. Confirm your approved edit in the dashboard. Scroll to **Instagram export**. Choose Travel, Food, Adventure or Cinematic, then pick Reel or Story. Both are 1080 × 1920 H.264 at 30 fps. Story uses more compression. Check the duration yourself before sharing. The tool does not split stories, upload or publish.

Use **Create video and cover** to preview the finished copy. **Save video** and **Save cover** download the results. The job folder in Movies/AI Director also contains Social.mp4, Cover.jpg, Social.json, the regular silent preview and the editable Reel.fcpxml. The social effects are baked into the separate delivery copy. Resolve still links to full source videos. **Render for Resolve** skips social processing.

- An optional opening zoom uses the best scored frame from inside the cut. It adds 0.5 to 1.2 seconds before the unchanged sequence. Review the automatically chosen cover for faces and expressions.
- Brightness correction is a bounded estimate per shot. Each look adds its own color treatment. Check HDR footage visually before use.
- Half speed and the fast–slow–fast ramp apply to unmodified video cuts. Slow motion repeats frames from the 30 fps preview. Select original speed for camera audio. Remove per-shot fast or slow effects before enabling it. Audio is off by default. Photos, opening cards and clips without audio get silence.
- Enter an optional location and date yourself. The animated label requires FFmpeg with the ass filter. Leave the fields empty if unavailable. Labels may reveal private information.
- The shot list save button stores edits only. Social.json records delivery settings and cover choice after rendering. Use Finish.command separately for music sync, collages, foreground movies and captions.

Alternate clients can include the optional social object in POST /v1/render. See openapi.yaml. For example, submit a local filename already available in the selected folder.

```json
{"shots":[{"file":"001.mov","start":2,"seconds":4,"effect":"cut"}],"social":{"look":"travel","format":"reel","hook":true,"location":"Seattle","audio":true}}
```

## v0.10 · Resolve edit and wireless return

Use the same main revision on both devices. Rebuild ReelDirector on iPhone for the new **Finished videos** screen. Mac launchers are unsigned shell scripts in Reels. Run them with bash from that folder if necessary. Python 3.9+, FFmpeg, ffprobe and Swift are required. These tools run outside Resolve. No Studio scripting plug-in or cloud storage is required.

### Prepare the timeline

1. On the Mac, run **Resolve.command → Prepare edit**. Choose the received folder with shots.json and the numbered originals. Alternatively use **Render for Resolve** in the existing dashboard. Keep the source and output folders in place.
2. Set up a 1080 × 1920 project at 30 fps in Resolve Free. Import **Sources.fcpxml** as a timeline to adjust the original videos and photos. Compare with the silent preview.mp4. **Reel.fcpxml** is the fallback with baked stills. **Preview.fcpxml** links to silent effect renders.
3. When available, import **Dissolves.fcpxml** as a separate timeline. It requests 12-frame cross dissolves only at eligible cuts. Inspect the extra frames for unwanted material. Check Cuts.csv for available lead and tail seconds and skipped transitions. If Resolve ignores an effect, use Sources.fcpxml and apply it at the indicated cut. Check portrait rotation, levels, timecodes, audio and markers. The import variants are experimental until confirmed on your Mac.
4. For editable subtitles, fill in the Caption column in Cuts.csv. Keep every row in order and save as comma-separated UTF-8 beside Sources.fcpxml. Run **Resolve.command → Captions from Cuts.csv**. Place the SRT at timeline start on a subtitle track. The timing matches the original handoff. Adjust after any subsequent trims.
5. For highlighted words, use **Resolve.command → Transparent titles from SRT** with that SRT or a timeline-relative transcript ending within five minutes. Requires the FFmpeg ass filter. Place Titles.mov at timeline start above your footage and mute the corresponding subtitle track to avoid doubling. The transparent ProRes 4444 movie contains baked words with estimated timings. Edit the SRT and regenerate to revise. Allow substantial free disk space.
6. Export the approved edit using Deliver as one finished Rec.709 SDR file. Prefer MP4, H.264, 1080 × 1920, 30 fps and AAC stereo. Review this file before transfer. Resolve import, creative adjustments and final render are manual.

### Send the finished movie back

1. Run **Return.command** on the Mac and choose one finished movie. It also accepts Social.mp4 and other local MOV, M4V or MP4 exports. Wait for preparation to complete. Keep the Terminal open and private. The original is untouched.
2. Keep both devices awake on the same trusted local network. On iPhone open **Reel projects → Finished videos → Receive from computer**. Allow Local Network access. Scan the temporary QR or enter its key, select the Mac, then confirm **Receive video**. This key is separate from Receive.command. The offer ends after one verified return, 15 minutes or Control-C.
3. Tap **Done** and select the video to play it. The app stores a verified copy locally outside device backups. Keep your Mac master. **Share** opens the system share sheet. **Save to Photos** is optional and may sync through your own iCloud Photos settings. Neither step is required for transfer. Swipe a local copy to delete it. Uninstalling the app removes local videos.
4. Retry a failed transfer by selecting the Mac again. Restart Return.command and pair again if the offer expired. Identical staged files resume from the last complete block. Different encodes may have different hashes. Discard interrupted downloads from Finished videos to free space.

The phone copy is limited to 4 GiB. Compatible H.264 can pass through without video re-encoding. Other SDR sources are converted to H.264 up to 1920 pixels on the long side and 60 fps. The first audio stream, if present, becomes AAC stereo. For multi-track work export a stereo mix. HDR tagged as PQ or HLG needs an SDR export. No video is automatically published.

## Place text on a moving billboard

On Mac, from Reels, try a continuous three-second shot with a person crossing a sign. Replace the sample coordinates in a copy of billboard.json with the sign corners on your footage.

```sh
python3 finish.py portrait clip.mov SignTest --title "SEATTLE" --seconds 3 --track billboard.json
```

Use a new output folder. Frame zero is the start of the selected range after conversion to 30 fps. Frame 45 is 1.5 seconds later. List each corner as x,y from 0 to 1 measured from the top left. Order the corners top left, top right, bottom right, bottom left. Add keys when motion changes. The final position holds through the end. Use separate clips at cuts. Review Behind.mp4 and reuse Placement.json for revisions. These are manual keyframes. Automatic surface tracking remains pending.

## Automatic surface titles on Mac

Open Finish.command and select **Surface title**. Choose a short SDR video, title, start and duration. Start with a continuous three-second shot where a high-contrast rectangular sign is already visible. Or run this from Reels with a new output folder.

```sh
python3 finish.py portrait clip.mov SignAuto --auto-surface --title "SEATTLE" --seconds 3
```

Review Behind.mp4. Tracking.json reports surface or stationary mode. If Vision finds a consistent rectangle, Placement.json contains the detected corners. Edit the corners and rerun with --track in a fresh folder to correct a drift. The largest clear rectangle might be a window or screen instead of the intended billboard. The effect adds lettering over the existing surface and masks people in front. It does not erase existing text.

If detection fails, up to two missing frames can be bridged, or up to five after stable movement. Longer gaps, ambiguous matches or large brightness jumps cause a stationary behind-person title for the entire clip. Split footage at cuts. Use --quad or --track for unbounded walls, roads or a specific target.

## Pick and review a specific surface

On the Mac choose **Finish.command → Pick a surface**. Or run this in Reels with a new output folder.

```sh
python3 finish.py portrait clip.mov SignReview --title "SEATTLE" --seconds 3 --pick-surface
```

The local browser shows the first frame. Click inside a detected rectangle or select a numbered button for overlapping shapes. Scrub to check the outline against the sign. Green indicates a detection and amber indicates an estimated position. The preview shows geometry only. Select **Render selected surface** to create the title, then check Behind.mp4. Tracking.json records the one-based selection. Placement.json can be adjusted and reused with --track.

If the selected surface cannot be followed, rendering stays disabled for that surface. Try another target, shorten the clip, change its start or use manual corners. Choose **Cancel** to release the preview immediately. Closing the browser alone leaves the session open for up to ten minutes. The preview runs only on the desktop loopback interface. Do not share its temporary address.
