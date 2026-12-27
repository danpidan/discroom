# Disc Room screenshots

Captured in demo mode on emulated Raspberry Pi OS with fictional albums.

**Classic** · [Library](library.png) · [Copy a CD](copy-details.png) · [Saved album](album.png) · [Settings in v0.3.15](settings.png)

**Red Light District** · [Library](red-light/library.png) · [Theme picker](red-light/settings.png) · [Now playing](red-light/now-playing.png)

To capture both themes at 1920 × 1080, run these commands from the project folder.

```sh
QT_SCALE_FACTOR=1.5 python3 tools/screenshots.py
QT_SCALE_FACTOR=1.5 python3 tools/screenshots.py --theme red-light --output docs/screenshots/red-light
```
