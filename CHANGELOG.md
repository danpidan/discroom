# Version 0.3.17

- Red Light District shuffles ten neon dance scenes in Now Playing for CDs
  and saved tracks without artwork. A real cover always takes priority.
- Each scene plays once per round. Pausing, seeking or reopening Now Playing
  keeps the same picture for the current track. Classic stays unchanged.

# Version 0.3.16

- Choose Classic or Red Light District in Settings → Theme. Tap to preview,
  then Save to keep your choice or Cancel to go back. Classic remains the default.
- Switching just the theme keeps playback and the queue running.
- Red Light District adds neon controls and Amsterdam canal scenes for
  albums without artwork. Existing album covers stay unchanged.

# Version 0.3.15

- Show the total number of stored CDs beside drive usage. The count covers
  the full library, even when searching or browsing Favourites.
- Show a green tick when Disc Room is up to date and a red cross when a newer
  release is available. A failed check clears the previous result.

# Version 0.3.14

- Tap an album or track field once to highlight the entire value. Type to
  replace it, or tap again to place the cursor for a smaller correction.
- Added an apostrophe key beside L on all touchscreen keyboards.

# Version 0.3.13

- Choose from 12 genre presets when copying a CD or editing a saved album.
  You can still type a custom genre.
- Moved Save & Copy and Save details to the top right, away from the keyboard.
  Pressing Enter in an album field no longer starts a copy.
- Shift now capitalises just the next letter on every touchscreen keyboard.
- Widened the album scrollbar and added a gold highlight while dragging it.

# Version 0.3.12

- Added a frosted background behind selection panels, dialogs and notifications.
  Closing a nested panel brings the previous one back into focus.
- Notifications with only an OK button, including Copy complete, close after
  10 seconds. Tap OK to dismiss one sooner. Confirmations for deleting music,
  restarting or shutting down still wait for an answer.

# Version 0.3.11

- All genres now has large buttons, ten choices per page and a highlighted
  selection. Clear the genre without changing your other filters.
- The player shows elapsed time on the left and the current track's full
  length on the right. CD track lengths come from the disc's track list,
  so the right clock stays fixed while the drive reads ahead.
- Tapping or dragging the CD timeline seeks within the current track.
  The CD panel still shows the whole disc's playing time.

# Version 0.3.10

- All artists now opens a touchscreen picker with large, single-tap buttons.
  Browse ten artists per page with Previous and Next. The picker reopens on
  the selected artist's page and highlights the current choice.
- All artists clears just the artist filter. Cancel keeps the selection.
- Long names are shortened on buttons while filtering uses the full artist name.
  Artist and year pickers reuse one page of buttons for larger libraries.

# Version 0.3.9

- Replaced the popup lists for All years and Recently added with large buttons
  for touchscreen selection. Each choice applies in one tap, and Cancel keeps
  the current selection.
- The year picker shows up to 20 years per page. All years stays within reach
  on every page. The picker also explains when no albums have a year.
- Kept 150% Full HD scaling and the existing artist and genre menus.

# Version 0.3.8

- Disc Room automatically scales text, buttons, keyboards and playback controls
  to 150% on unscaled displays of 1920 × 1080 or larger. Smaller displays and
  existing Qt scale settings keep their current scale.
- Album covers render from the original artwork at the display's pixel density.
- More compact library cards keep the first row of Open album buttons in view.
- Added tests for scaling, startup arguments and album button visibility.
  No new Pi dependencies are required.

# Version 0.3.7

- Added a Keyboard button beside Music drive mount folder in Settings, so a
  touchscreen can enter paths such as /mnt/discroom-music without a USB keyboard.
- The separate folder editor includes slash, underscore, hyphen, spaces, Shift,
  Backspace and Clear, with large keys and controls that fit the Pi screen.
- Use folder updates the Settings draft; Save still checks the mounted drive
  before applying it. Cancel leaves the original folder unchanged.
- Physical keyboards and Choose mounted drive remain available. No new Pi
  dependencies are required.
- All 156 automated tests passed in emulated Raspberry Pi OS Bookworm ARM64,
  including six new touchscreen Settings checks and a 1280 x 720 layout check.

# Version 0.3.6

- Added an optional Now playing screen with full album artwork, track and album
  details, playback status, and a return to the existing library view.
- Reuses saved or embedded covers for stored music and loads matched CD artwork
  in the background. Missing artwork has a placeholder.
- The screen follows queued and shuffled tracks and shares the existing
  playback controls, volume and adjustable timeline.
- All 150 automated tests passed in emulated Raspberry Pi OS Bookworm ARM64,
  plus real mpv playback checks for track changes, pause, navigation and seeking.
- No new Pi dependencies are required.

# Version 0.3.5

- Pressing Space on a selected track-title cell now opens its editor without
  replacing the existing title. Spaces still type normally while editing.
- The touchscreen keyboard reopens when tapping an already focused field
  after hiding it, including album details, track details and CD-copy details.
- Pressing Return in Edit track saves the details instead of cancelling.
- Correcting a validation error and saving preserves album-artist propagation
  without prematurely changing the original metadata.
- Genre filters group capitalization and whitespace variants, ignore blank
  tags, and retain the selected genre after a library refresh. Classic Rock
  remains distinct from ClassicRock, and filtering does not rewrite tags.
- Added six interface regressions. All 134 tests passed in an emulated Raspberry
  Pi running Bookworm ARM64, together with real FLAC saves and fresh scans for
  album, artist, genre and track names containing spaces.
- No new Pi dependencies are required.

# Version 0.3.4

- Added Shuffle all to play every stored track once in a random order across
  the entire library, including albums hidden by search or filters.
- Album track lists show each FLAC file's size alongside its duration.
- Added a music-drive usage bar at the top, with a fixed decimal 0–1 TB scale,
  used/free space labels and a disconnected state. Usage includes all files on
  the selected music partition, including Trash.
- Added Pi desktop to minimize the app while playback/copying continues, plus
  a Full screen / Windowed button. F11 toggles full screen; Escape leaves it.
  Select Disc Room on the desktop taskbar and press Full screen to return.
- Enlarged home-screen navigation, album, CD and playback buttons to at least
  72 pixels high, while retaining the separate touchscreen keyboard layout.
- The song timeline supports tapping anywhere and dragging, with elapsed-time
  preview, keyboard controls and protection against stale playback updates.
- Stored playback uses a temporary playlist file so large shuffled libraries
  do not exceed the operating system's command-line limit.
- Added library, storage, window and playback regression coverage, and Linux
  CI checks. The app still uses its existing Pi dependencies.

# Version 0.3.3

- Added Restart Pi and Shut Down buttons to Settings, each with a confirmation
  that defaults to No. Demo mode never makes system power requests.
- Refuses either action during a CD copy or music-library edit. After confirmation,
  stops new drive checks, waits for active workers, saves settings and stops audio.
- Requests a normal systemd restart/shutdown without sudo, forced shutdown or
  interactive password prompts. If saving settings or the system request fails,
  the app stays open and its controls/checks are restored.
- Settings describes when to disconnect power after shutdown.

# Version 0.3.2

- Automatically scans the library when the music drive first becomes available
  after startup or is reconnected, instead of requiring Refresh library.
- Defers this scan while another scan, a CD copy or a music-library edit is busy.
  An available drive is not repeatedly scanned on every storage check.
- Clears unavailable albums and filters when the drive disconnects and rejects
  scan results if the drive is no longer mounted.
- Uses the existing five-second storage timer and background scan worker. This
  release does not change how the operating system mounts the HDD.

# Version 0.3.1

- Removed the Import ripped test track button from Settings and its test-only
  import code. The empty-library message now explains how to copy a CD.
- Updated setup instructions to use normal album playback and CD copying.
- Existing music, including any previously imported test album, is preserved.

# Version 0.3.0

- Added Git release updates at Settings → Software updates, with the source
  preconfigured for https://github.com/danpidan/discroom.git.
- Added separate staged release directories, import/syntax/version checks,
  a supervised restart, startup readiness check and fallback to the old app.
- Added manual rollback and a terminal updater for remote development.
- Added a prepared Git repository, a one-time GitHub authentication/push helper,
  a release helper and hardware-free CI checks.
- Full-screen preference now survives application restarts.
- See DEVELOPMENT.md for setup, Git authentication and remote SSH editing.

# Version 0.2.0

- Reworked mpv controls to wait for matching replies when events arrive first.
  Requests run in a worker thread, so the interface stays responsive. Old-session
  requests are cancelled when stopping or switching playback.
- Volume has larger minus/plus controls, a wider slider, an actual percentage
  display and a saved preference. Playback starts with the chosen software level.
- Stopping an old playback process to select another track no longer produces a
  DAC warning. Actual playback failures still show an error.
- Previous, Next, Play and Pause use readable text instead of unsupported media
  glyphs. Normal buttons are at least 58 pixels high, and interface text is larger.
- Album controls now use a three-column grid with larger track rows. Playing a
  selected track starts there in the full album queue, preserving navigation.
- Added editing of stored album artist/title, year, genre and track title/artist,
  plus a simpler editor for one selected track. Files retain their current paths.
  Edits are prepared with original backups and rollback on commit failure.
- Added album/track deletion with confirmation. Files move into an app-owned
  Trash folder; whole-album deletion includes its cover when no other album
  shares the folder. Settings → Trash can restore or permanently delete an item.
- Trash restores refuse to replace existing music, and operations are restricted
  to the mounted app library. Music outside DiscRoom/Music is not managed.
- Settings content scrolls while Save/Cancel stay visible, and the CD controls
  use a more compact arrangement for landscape screens.

Checks: 38 hardware-free regression tests, Python compilation and shell syntax.
Control protocol tests use in-memory transport fixtures; editing/ripping tests
use mock FLAC/drive operations. This workspace cannot run Qt or the actual DAC,
so the new layout and audible volume changes need a test on your Pi.
