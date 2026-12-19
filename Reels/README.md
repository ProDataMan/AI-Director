# Reel Director · iPhone first

## Start on the iPhone

1. For the first installation only, open ReelDirector.xcodeproj in Xcode 16 or newer on a Mac with the iOS 18 SDK or later. Choose your signing team, use a unique bundle ID if required and run the ReelDirector target on your iPhone. This is source code for a development build. There is no TestFlight distribution yet.
2. Pick a date range, tap **Suggest a Reel** and allow access to all or a limited selection in Photos. The app considers the latest 100 authorized items in the range, excludes screenshots and screen recordings and requests local content only. For a long trip, narrow the dates.
3. Review the suggested opening shot and the remaining shots in chronological order. Use the switches to drop or restore items, including alternatives below the suggestions. Tap **Edit** and drag to reorder. Tap a thumbnail for duration, video start and selection playback. Use Done to return. Re-scanning replaces the current list after confirmation. Keep the app open because edits are in memory.
4. Tap **Prepare for AirDrop**, choose AirDrop from the system share sheet, then select the nearby Mac. Stay nearby with Wi-Fi and Bluetooth enabled until the transfer completes. No iCloud Drive folder, Photos sync or cloud AI account is needed. The app never chooses a recipient automatically. The share sheet also exposes other destinations. Use AirDrop for this workflow.
5. Only kept shots are packaged. The ZIP contains numbered JPEGs and trimmed MOV files plus shots.json. A video may retain its selected audio. Check the content before sharing. A locally cached thumbnail does not guarantee full-resolution availability. If export stops, remove that item or choose a local original. Packaging needs temporary room for the copies and ZIP.

## Finish on the Mac

1. Double-click the received ZIP in Downloads. Locate the folder containing shots.json. Keep that file with the numbered clips.
2. In the repository's Reels folder open Start.command. If dependencies are missing, Install.command can install Python and FFmpeg with your approval when Homebrew is present. Scripts are unsigned. The Python command below is an alternative for trusted checkouts.
3. Select the extracted folder containing shots.json. Check the loaded shot count, order and durations. Click **Render for Resolve**. Do not regenerate suggestions unless you want to replace the phone edit. Use **Open plan** to reload a saved file.
4. Find the render in Movies/AI Director. Import Reel.fcpxml into Resolve Free and compare against preview.mp4. Keep the render folder in place. The desktop preview is silent. Stop the server with Control-C.

## Optional standalone Mac workflow

1. Extract the full integration branch ZIP. In Finder open Reels and double-click Start.command. The launcher is an unsigned shell script. Review it before use. If the Mac blocks it, use the Python command below from a trusted checkout. Keep the other files in place.
2. The launcher requires Python 3.9 or newer and FFmpeg with ffprobe and libx264. If missing and Homebrew is already installed, Install.command offers to install dependencies before starting. No installation happens just by downloading.
3. Choose a folder containing a small mix of local JPEG, PNG, MOV, MP4 or M4V files. For this first test use SDR and include one moving clip over three seconds. Convert HEIC photos to JPEG. The app skips subfolders. Pick only media you are comfortable processing.
4. Click **Create three storyboards**. Switch between the three buttons, edit one shot and check that your edits survive switching. Press **Render all three previews**. Scroll down to play the silent results. Each separate output folder in Movies/AI Director contains preview.mp4, shots.json and Reel.fcpxml.
5. Import the preferred Reel.fcpxml into DaVinci Resolve Free. Compare the number of shots, portrait crop, timing and any offline files with the preview. Leave the output folder in place. Stop the local server with Control-C in its Terminal window when finished.

**Optional local labeling.** Check the Apple Vision box before creating storyboards on a Mac with Swift and the macOS SDK. This sends a vertical JPEG sample per candidate to a local Swift process. No external AI account is used. Predictions can miss food. A labels.json file in the source directory can supply or override tags, for example `{"002.mov":["sushi"]}`. A source without matching food tags uses filename order for Food & travel. Save each edited list before rescanning. The browser keeps one active collection of plans in memory.

## Developer setup

Start with [the project handoff](../AGENTS.md), [specification](SPEC.md) and [OpenAPI contract](openapi.yaml). For the review UI run `python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" serve` here and open http://127.0.0.1:8765. Use trusted media only. Click Recommend shots, review the list, then Render for Resolve.


## Mac

Install Python 3.9+ and FFmpeg with libx264 and ffprobe. From the Reels directory run the following, substituting the synced source folder and a new output path.

```sh
bash test.sh
python3 reel.py "$HOME/Movies/Selection" "$HOME/Movies/Cut01"
```

Watch preview.mp4 and import Reel.fcpxml as a timeline in Resolve. Keep the output directory in place because media URLs are absolute. Check the imported cuts against the preview. Each clip can be moved independently. Effects, timing and center cropping are baked into the individual shots. Regenerate into a new directory to change those settings.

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
