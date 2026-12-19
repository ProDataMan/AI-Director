# Reels · iPhone to Resolve
 
Start with [the project handoff](../AGENTS.md), [specification](SPEC.md) and [OpenAPI contract](openapi.yaml). For the review UI run `python3 director.py "$HOME/Movies/Selection" "$HOME/Movies/Cuts" serve` here and open http://127.0.0.1:8765. Use trusted media only. Click Recommend shots, review the list, then Render for Resolve.


Phone selection is manual. Desktop recommendations are optional. It keeps source media in your Files folder and builds a silent 1080 × 1920, 30 fps timeline of separately rendered shots. Keep media and output outside the repository.

## iPhone

1. In Xcode create a SwiftUI iOS app targeting iOS 16 or newer. Add ReelPicker.swift to the app target and replace ContentView() in WindowGroup with ReelPicker().
2. Run on your iPhone. Pick up to 25 shots in playback order and tap **Save sequence to Files**. Choose iCloud Drive and let the folder finish syncing.
3. Check the numbered files on your Mac. Photos become JPEGs and videos use the system's compatible representation. Keep originals for later grading. Large movies require temporary storage.

You can skip the phone build by making a folder on your Mac with numbered JPEG, PNG, MOV, MP4 or M4V files.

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
