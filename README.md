# Disc Room

**A touchscreen CD player for Raspberry Pi.** Tap **Play** to listen now or **Copy** to save the album as lossless FLAC. Your library works offline.

[**v0.3.17**](https://github.com/danpidan/discroom/releases/tag/v0.3.17) · [Install](#install) · [Update](#update) · [OS Lite setup](docs/OS-LITE.md) · [Changelog](CHANGELOG.md)

![Disc Room showing six stored CDs, album filters, playback controls and a CD ready to copy](docs/screenshots/library.png)

**New in v0.3.17** — No cover art? [Red Light District](docs/screenshots/red-light/library.png) now shuffles ten neon dance scenes in **Now playing**. Each track keeps its picture when you pause or seek. Album covers always take priority.

Choose **Settings → Theme → Red Light District → Save** to try it. Classic stays the default.

[Theme picker](docs/screenshots/red-light/settings.png) · [Now playing](docs/screenshots/red-light/now-playing.png)

## Copy a CD

1. Insert an audio CD and tap **Copy**. Disc Room looks up track names and cover art online. You can also enter details by hand.
2. Check the artist and track titles. Pick one of 12 genre presets or type your own. For compilations, tick **Various artists / compilation**.
3. Tap **Save & Copy** at the top right. Disc Room verifies the FLAC encoding, adds the album to your library and ejects the CD.

**Touch tip** — Tap once to select a whole name. Type to replace it or tap again to move the cursor. **Shift** capitalises one letter.

[View the copy screen](docs/screenshots/copy-details.png) · [View a saved album](docs/screenshots/album.png)

## Play and organise

| Control | What it does |
| --- | --- |
| **Library** | Search for a song, filter by artist, genre or year, or sort by date added. |
| **Open album** | See track lengths and file sizes. Play, edit, queue or favourite an album. |
| **Shuffle all** | Play every saved track once, including music hidden by filters. |
| **Now playing** | See artwork and track details. Red Light District shuffles ten neon silhouettes for tracks without covers. Drag the timeline to seek. |
| **Drive used** | See the full CD count, free space and a 0–1 TB usage bar. |
| **Settings → Trash** | Restore deleted music or delete it permanently to free space. |

## Update

Finish any copy or edit, then tap **Settings → Software updates → Check for updates**.

- **Green tick** — You’re up to date.
- **Red cross** — Tap **Update app** to install the new release and restart.
- **Error without an icon** — Check your connection and the repository URL, `https://github.com/danpidan/discroom.git`.

**Roll back update** restores the previous app version. Your music and settings stay in place.

## Install

### 1. Connect the hardware

- **Raspberry Pi 4B**, power supply and microSD card (16 GB or larger).
- Landscape touchscreen or HDMI display, USB CD drive and writable external SSD or HDD.
- USB DAC with headphones or powered speakers.
- Wi-Fi or Ethernet for installation, album lookup and updates.

<details>
<summary>Hardware diagram, USB power and display scaling</summary>

![Disc Room hardware connections](https://github.com/user-attachments/assets/02073192-46ca-4ebd-a342-1c7c6c841f63)

Use a powered USB hub if the drives need extra power. The 1280 × 720 layout scales to 150% on unscaled displays of 1920 × 1080 or larger.

</details>

### 2. Prepare the Pi

For the tested setup, choose **Raspberry Pi OS Bookworm (32-bit desktop)** in [Raspberry Pi Imager](https://www.raspberrypi.com/software/). Set your login and network. Writing the image erases the selected card.

Update the Pi locally or over SSH.

```sh
sudo apt update
sudo apt full-upgrade -y
sudo reboot
```

### 3. Install Disc Room

After rebooting, sign in as your normal Pi user.

```sh
sudo apt install -y git
git clone --branch v0.3.17 --single-branch https://github.com/danpidan/discroom.git ~/discroom-git
cd ~/discroom-git
bash install.sh
```

**Desktop** — Run this in a terminal on the Pi’s display.

```sh
python3 ~/discroom-git/launch.py --fullscreen
```

**OS Lite** — Follow the [display, storage and autostart guide](docs/OS-LITE.md) for Bookworm Lite. This setup still needs a physical Pi test.

### 4. Set up your library

1. In [**Settings**](docs/screenshots/settings.png), tap **Keyboard** beside **Music drive mount folder**.
2. Enter the mount point (e.g. `/mnt/discroom-music`) and tap **Use folder**.
3. Select your DAC under **Audio output** and tap **Save**.

Disc Room creates `DiscRoom/Music` inside the [mounted drive](docs/OS-LITE.md#2-identify-the-music-partition). Switching drives leaves your existing music in place.

<details>
<summary>Quick fixes, shortcuts and demo mode</summary>

- **Drive disconnected** — Check cables and power. Run `lsblk -f` to find the mount point.
- **No sound** — Tap **Settings → Refresh audio outputs**, choose your DAC and save.
- **CD won’t play** — Direct playback needs mpv with CDDA support and is unverified on hardware. CD copying and FLAC playback are Pi-tested.
- **Full screen** — Press **F11** or select Disc Room on the taskbar and tap **Full screen**.
- **Power off** — Finish copying, tap **Settings → Shut Down** and wait for shutdown before disconnecting power.
- **Try the demo** — Run `python3 ~/discroom-git/discroom.py --demo` on the Pi desktop.

</details>
