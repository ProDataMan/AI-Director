# Linux studio preview

Use a private LAN and your own computer. The desktop runs the existing browser editor, Python render engine and FFmpeg. iPhone remains the primary selection client. No iCloud, paid API or outbound connection is required for editing after dependencies are installed. The Linux host does not run Apple Vision.

## Install

From Reels on Debian 13, or on Ubuntu 22.04+ and its derivatives such as Pop!_OS, with systemd run the following after reviewing the installer. It installs only the missing packages, starts Avahi and runs the Linux tests and doctor. When the system Python lacks TLS PSK on an Ubuntu base (22.04 ships 3.10), it asks before adding the free deadsnakes PPA for python3.13; `--yes` accepts. Launch with the Python it reports, for example `python3.13 studio.py laptop`. That Python cannot import the system dbus bindings, so optional Bluetooth discovery is unavailable there; Wi-Fi discovery works. For managed hosts use linux.yml with an Ansible inventory group named editors, then copy the same checkout onto each machine. Run the app as your regular user. Python 3.13+ with ssl.HAS_PSK is required for transfers.

```bash
bash install-linux.sh
ip -4 address
export LAN=192.168.1.20
```

Replace the example with the actual private IPv4 address of the Wi-Fi or Ethernet interface on your trusted LAN. Allow local mDNS discovery and the advertised temporary TCP port only on the trusted LAN. The service binds to that address. No internet port forwarding. Keep the terminal and key private. A person with the key and LAN access could submit a project or receive the selected file.

## Recommended laptop workflow

From Reels run `/usr/bin/python3 studio.py laptop`. This is an on-demand menu. No always-on host, Docker or queue daemon is required.

1. Choose **Receive and edit**. Enter the current laptop address on your trusted local network. Pair and approve the phone upload as described below. This menu uses Wi-Fi discovery. Once the laptop confirms receipt, the iPhone can disconnect. The laptop renders only this project with the silent Travel preset. Keep the terminal open and the laptop powered and awake.
2. After a shutdown or interruption, choose **Resume queue offline**. This processes pending jobs and restarts interrupted renders from the beginning. Completed jobs are skipped. Failed jobs require review. Incomplete render directories may remain. If the transfer stopped before receipt, repeat the upload instead.
3. Choose **Send finished video** now or in a later session. Pick a completed queue output or enter a finished Resolve export path. Enter the current local address and pair again. Choose **Quit** when finished. No peer listener remains between transfers.

## Transfer and edit

```bash
/usr/bin/python3 studio.py receive --address "$LAN" --ble
```

On iPhone choose Share full sources → Nearby computer. Select the Linux service, scan the displayed QR or enter the key and approve. For optional Bluetooth discovery enable Bluetooth on a BlueZ adapter supporting LE advertising and tap Scan for Linux over Bluetooth in the updated iOS app. The 12-second scan looks for the service direction and private IP address. Bluetooth never carries the key or media. A beacon is an untrusted hint. Verify your computer before pairing. Omit --ble for Wi-Fi discovery alone. Avahi must be running in either case.

An offer accepts one successful transfer. The new-connection window expires after 15 minutes. Control-C stops the process. Retry a partial transfer with the same files and a new key. The host keeps a private .cache in Inbox. Stop transfers before clearing it. Keep disk space for cache, project and renders.

```bash
export PROJECT="$HOME/Videos/AI Director/Inbox/Reel-REPLACE_ME"
/usr/bin/python3 studio.py edit "$PROJECT"
/usr/bin/python3 studio.py resolve "$PROJECT"
/usr/bin/python3 studio.py return --address "$LAN" --ble "/path/to/export.mp4"
```

Run each command separately. The editor uses loopback port 8765. Control-C stops it. The optional resolve command generates full-length DNxHR SQ and PCM intermediates plus Sources.fcpxml in a new job. Keep the intermediate directory, edit output and originals. Allow substantial extra space. Check color, orientation, timing and audio manually. Tagged HDR is declined by the conversion path. Resolve installation and GPU support are separate. On the phone choose Finished videos → Receive from computer and approve, then review locally.

## Queue and worker

```bash
/usr/bin/python3 studio.py queue "$PROJECT" --look adventure
/usr/bin/python3 studio.py work
/usr/bin/python3 studio.py receive --address "$LAN" --render --look travel
```

Queue snapshots approved marks and references the existing sources. Keep them unchanged. Work drains pending jobs and exits. Receive with --render drains all pending jobs after a successful upload. Social renders default to silent. Job files in Queue end in pending, running, done or failed. Review failed jobs before requeueing. A local file lock permits one current worker. Stop any older v0.11 workers before upgrading. No automatic posting or unattended phone access.

For the optional Docker Compose worker keep inputs under the same absolute root. Build requires network access. The running worker has no network. Run discovery and transfer directly on the host.

```bash
export STUDIO_ROOT="$HOME/Videos/AI Director"
export STUDIO_UID="$(id -u)" STUDIO_GID="$(id -g)"
docker compose build worker
docker compose run --rm worker
```

The root contains private media. Never commit it. The worker needs write access to that folder. The browser editor, direct transfer, Docker and Ansible are independent installation choices.

## Server deployment remains supported

The laptop is the current default. A Linux server can also run the existing single-worker queue. The Compose worker drains a local queue and exits. Do not scale replicas against the same local lock. Temporary clusters and serverless container jobs are planned alternatives under [SPEC.md R48–R53](SPEC.md#linux-server-and-elastic-rendering-roadmap). Neither is enabled.

## Optional local parallel renders

In the laptop menu choose **5 Receive three looks** for one approved upload and three silent versions (Travel, Adventure and Cinematic). Two local workers drain the portable queue, including earlier pending jobs. The order and marks stay fixed. **3 Send finished video** lists completed copies by look. **2 Resume queue offline** also checks portable jobs, with one worker. Wait at least 60 seconds after a crash before resuming so the previous lease expires.

For a folder already on disk use the CLI from Reels.

```bash
/usr/bin/python3 portable.py submit "$PROJECT" --looks travel adventure cinematic --audio
/usr/bin/python3 portable.py work --workers 2
/usr/bin/python3 portable.py status
/usr/bin/python3 portable.py cancel JOB_ID
/usr/bin/python3 portable.py sweep
```

Omit --audio for silent copies. Submit prints IDs and exits. Run cancel from a second terminal using a full ID. Status shows output paths and failures. Workers stop when no pending work remains. If the coordinator is killed, its renderer stops within a few seconds. The next `work` run cleans up leftover scratch and progress files; `portable.py sweep` does the same on demand. Run one coordinator invocation at a time on a local filesystem. The default store is ~/Videos/AI Director/Portable. Use --root before the command to override it.

Staging retains a full private copy of each distinct source. Allow additional disk for simultaneous renders. The job JSON omits local paths but media can contain personal metadata. Staged sources in the object store and completed results are never removed automatically; the sweep only clears leftovers from interrupted workers. Keep your original project for Resolve. This mode saves social videos, covers, manifests and checksums only. Normal laptop editing remains available for editable timelines. Identical submissions reuse an existing record including failed or cancelled ones. To retry a terminal failure use a fresh root after resolving the cause.

## Ubuntu first run

For editing alone install python3 and ffmpeg from Ubuntu packages. Run `bash Dashboard.command --doctor` and confirm ffmpeg, ffprobe and libx264. See [dashboard controls](README.md#ubuntu-and-mac-editing-dashboard). Use `bash Dashboard.command --project "/path/to/project"` for an extracted project, or run `bash Dashboard.command` and choose **Receive project**. This shows the Portable queue. The older single-look queue stays in the laptop menu.

The optional install-linux.sh also installs LAN and Bluetooth dependencies and enables Avahi on systemd hosts. If /usr/bin/python3 lacks TLS PSK, local editing still works. Use a PSK-capable Python 3.13+ for studio.py transfers and run its test_linux.Peer checks first. Do not replace system Python or disable encryption. Use the same interpreter for diagnostics. Receive and return use independent keys. Choose the LAN address in the dashboard for each session. The optional Bluetooth checkbox advertises discovery hints only. The phone still transfers media over the LAN. With a custom interpreter use `python3.13 dashboard.py` and check that Avahi, qrencode and optional BlueZ bindings are available to it.

## Automatic render and return

The [automatic review workflow](README.md#automatic-director-review) needs a PSK-capable interpreter and two separate pairings. Keep the laptop on the same trusted LAN. The three looks use the local Portable queue and one worker. The second listener starts after rendering and closes on verification, expiry or stop. No cloud infrastructure is used.
