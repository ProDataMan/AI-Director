# Seattle first test

Use the latest main branch on a parked Mac and iPhone. Budget 30–60 minutes if Xcode already supports the phone and local tools are installed. Allow more time for downloads or troubleshooting. Test the short route first. No cloud, server, Linux machine or Resolve installation is needed for this route.

## Before connecting the phone

1. Download and extract the main branch ZIP (or pull main in an existing checkout). In Terminal type `cd ` and drag the extracted Reels folder into the window, then press Return.
2. Run `bash SeattleCheck.command`. This checks Python, Swift, FFmpeg, the iPhone SDK, a synthetic sign and loopback transfer. It opens ReelDirector.xcodeproj after success. No personal footage is used. If Python or FFmpeg is missing, see Install.command in README. Xcode must be installed and initialized. The Apple simulator and wireless checks on GitHub cannot verify local signing or your network.
3. For a quick Mac-only visual check use `bash Finish.command`, choose Stationary title, and select a local SDR video. Enter SEATTLE, 0 and 3. Review Behind.mp4. If no video is available, use `bash ResolveCheck.command` to generate sample clips without people.

## Short round trip

1. Follow README → Physical iPhone test. Sign with your Personal Team. Pair by USB, enable Developer Mode and run on the phone. Keep the bundle ID stable.
2. Use a local 8–10 second vertical SDR clip with audio. Ideally hold the camera steady and have a person walk across an uncluttered background. Include two photos in the same date range. Grant limited access, suggest a Reel, verify inclusion and order, set the video start to 2 seconds and duration to 4 seconds, then reopen the project.
3. On a trusted shared Wi-Fi network run `bash Receive.command`. On the phone choose Share full sources → Nearby computer. Scan the temporary key and approve. Check that the Mac received the full clip and the marks in shots.json. If discovery fails, use AirDrop and unzip the project locally. Keep the originals.
4. Run `bash Finish.command` → Stationary title. Select the received movie, type SEATTLE and choose start 2 and length 3. Verify hair and hands pass in front of the letters and check audio. This isolated test renders one range. For the full project try Depth montage on the folder containing shots.json. That mode chooses an eligible shot and produces a silent montage. If it finds no person, inspect Depth.json.
5. Run `bash Return.command` and select Behind.mp4. Use Finished videos → Receive from computer on iPhone with the new pairing code. Review playback. Keep the result in the app if Photos sync is unwanted. AirDrop is also a fallback. Nothing publishes automatically.

## Next tests

- For road credits choose a forward-facing road clip, **Road credits**, and enter `SEATTLE|WASHINGTON`. The default trapezoid is fixed. Use custom --quad or --track when the road is elsewhere.
- For graffiti or billboard cards choose a clear rectangular sign visible throughout. Select its outline and scrub before approving. Billboard uses a solid replacement panel. Enter `SEATTLE|NEXT STOP` for two cards. These effects do not reconstruct hidden background detail.
- For Resolve run `bash ResolveCheck.command` first. Verify the four-second timeline, tones and extra frames before importing your project. See README for the full workflow.
- Record the first failed step, OS versions and exact error. Exclude pairing keys, personal paths and footage from issue reports.

## Optional dashboard check on Ubuntu or Mac

As an alternative to steps 3–5, run `bash Dashboard.command` from Reels. On Linux choose the private LAN address. Click Receive project and pair from Nearby computer. Check the thumbnail, duration and order in Open editor. Return to Dashboard and choose Travel and Food with camera audio. Compare both exports and click Send to iPhone on one. Use the new QR with Finished videos → Receive from computer. Confirm verification, then play the result. Try Stop pairing and confirm the key disappears. Capture the local report if rendering fails. Record platform, seconds to render, audio sync and whether the received video plays on the phone. Keep any personal paths or pairing secrets out of Git.

## Automatic three-look test

Use the updated phone build. Before receiving, check Auto-render three versions and Camera audio. Upload a short approved project. Wait for the fresh return QR without clicking the desktop. In Finished videos → Receive from computer enable Receive all Director versions and scan it. Check Travel, Adventure and Cinematic, audio, shot order, title suggestions on the desktop and playback. Save only your preferred version. For single returns turn the batch toggle off. Record any wrong label, stale key, missing frame or audio drift.

## Creative brief check

Use the updated phone build. In the editor open **Creative direction** and type a short brief, for example *Slow motion intro, put SEATTLE behind me, fade, end with @myhandle*. Attach a named screen recording from your library as the reference. It must be a local video that is not one of the selected shots. Share full sources to the Mac as usual. On the desktop confirm the project shows the typed brief under **Creative direction** and offers **Attached phone recording**, and that the received folder contains brief.json and reference.bin. Click **Preview instructions** and check the recognized cues before rendering. **Pass:** the preview matches the brief and the styled render shows the expected title and ending handle. Record any cue that was ignored or misread.

## Styled cut check

Use a reference recording with two obvious cuts. Follow README → Style an alternate cut. Try an animated title, then replay the generated JSON on another project. Verify the output duration, music attacks, title position and that no reference images or audio appear. Check single return to iPhone. On Mac compare Behind a person and Perspective using a clear subject and a rectangular sign. Record detection failures and fallback type without committing media.
