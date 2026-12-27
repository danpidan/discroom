"""Disc Room's touchscreen colours and original Amsterdam night artwork."""
from pathlib import Path
import random
from string import Template
from zipfile import BadZipFile, ZipFile

from PyQt5.QtCore import QPointF, QRect, QRectF, Qt
from PyQt5.QtGui import (QColor, QFont, QIcon, QLinearGradient, QPainter,
                         QPainterPath, QPen, QPixmap, QRadialGradient)
from PyQt5.QtWidgets import QApplication, QLabel, QWidget


THEMES = {"classic": "Classic", "red-light": "Red Light District"}
DANCER_PACK = Path(__file__).resolve().parent / "assets" / "red-light-dancers.zip"
DANCER_SCENES = (
    "neon-windows.jpg", "moonlit-bridge.jpg", "disco-halo.jpg",
    "scarlet-rain.jpg", "rooftop-disco.jpg", "tulip-twist.jpg",
    "scarlet-cabaret.jpg", "neon-lounge-silhouette.jpg",
    "neon-hair-sweep.jpg", "moonlit-arch.jpg",
)

# Geometry is shared so switching themes keeps every touch target in place.
_BASE = Template("""
QWidget { background: $base; color: $text; font-family: 'DejaVu Sans'; font-size: 17px; }
QLabel { background: transparent; }
QLabel#brand { color: $accent; font-size: 23px; font-weight: bold; }
QLabel#cdCount { color: $accent; font-weight: bold; }
QLabel#playState { color: $accent; font-size: 18px; font-weight: bold; }
QLabel#playArtist { color: $artist; font-size: 24px; }
QLabel#playAlbum { color: $muted; font-size: 20px; }
QLabel#playInfo { color: $muted; }
QFrame#panel { background: $panel; border: 1px solid $edge; border-radius: 16px; }
QPushButton { background: $button; border: 1px solid $outline; border-radius: 12px; padding: 10px 14px; min-height: 32px; font-size: 18px; }
QPushButton:hover, QPushButton:checked { background: $active; border-color: $accent; }
QPushButton:disabled { color: $disabled; border-color: $faint; }
QPushButton#primary, QPushButton#filterChoice:checked { background: $primary; color: $onPrimary; border-color: $accent; }
QPushButton#primary { font-weight: bold; }
QPushButton[homeControl="true"] { min-height: 50px; font-size: 20px; padding: 10px 16px; }
QPushButton#themeChoice:checked { border: 2px solid $accent; font-weight: bold; }
QLineEdit, QComboBox { background: $field; border: 1px solid $fieldEdge; border-radius: 10px; padding: 10px; min-height: 24px; }
QLineEdit:focus { border-color: $accent; }
MetadataField, QTableWidget QLineEdit { selection-background-color: $accent; selection-color: $ink; }
QComboBox QAbstractItemView { selection-background-color: $choice; }
QScrollArea { border: none; }
QScrollBar:vertical { background: $well; width: 14px; }
QScrollBar::handle:vertical { background: $handle; min-height: 35px; border-radius: 6px; }
QScrollBar#albums::handle:vertical:pressed { background: $accent; }
QTableWidget, QListWidget { background: $well; border: 1px solid $grid; gridline-color: $grid; selection-background-color: $selected; }
QHeaderView::section { background: $header; color: $accent; padding: 10px; border: none; }
QTableWidget::item { padding: 6px; }
QProgressBar { border: 1px solid $handle; border-radius: 8px; text-align: center; min-height: 28px; }
QProgressBar::chunk { background: $progress; border-radius: 6px; }
QSlider::groove:horizontal { height: 8px; background: $track; border-radius: 4px; }
QSlider::handle:horizontal { background: $accent; width: 30px; margin: -10px 0; border-radius: 15px; }
QCheckBox { spacing: 12px; padding: 8px; }
QCheckBox::indicator { width: 24px; height: 24px; }
""")

STYLE = _BASE.substitute(
    base="#0d1522", text="#eef1f7", accent="#f4be68", artist="#cdd6e4", muted="#aebbd0",
    panel="#182332", edge="#2b394d", button="#1c2839", outline="#35435a", active="#354055",
    disabled="#788496", faint="#253247", primary="#f4be68", onPrimary="#171a22", ink="#171a22",
    field="#1b2636", fieldEdge="#3a4860", choice="#475268", well="#152030", handle="#47556b",
    grid="#33415a", selected="#43516b", header="#233047", progress="#c28f46", track="#465165")

RED_LIGHT_STYLE = _BASE.substitute(
    base="#100b12", text="#fff5f6", accent="#ff647b", artist="#ffdee5", muted="#d9bfcf",
    panel="qlineargradient(x1:0,y1:0,x2:0.8,y2:1,stop:0 #321221,stop:1 #1b111e)",
    edge="#743047", button="#281925", outline="#573047", active="#57152d",
    disabled="#ac899b", faint="#432636", ink="#1a0710", onPrimary="#ffffff",
    primary="qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #d60b36,stop:1 #ac062c)",
    field="#20141f", fieldEdge="#613046", choice="#80203f", well="#180f19", handle="#99506a",
    grid="#552338", selected="#821839", header="#381626", progress="#f91b46", track="#5b3549") + """
QPushButton#primary:pressed, QPushButton#filterChoice:pressed { background: #8b0029; }
QPushButton#primary:disabled { background: #40202e; border-color: #582736; color: #c89baa; }
QPushButton:checked { background: #66142e; border-color: #ff3657; }
QPushButton:pressed { background: #781736; }
QLineEdit { selection-background-color: #ff647b; selection-color: #1a0710; }
QSlider::sub-page:horizontal { background: #f8214c; border-radius: 4px; }
QSlider::handle:horizontal { background: #ff365a; border: 2px solid #ff99a3; border-radius: 14px; width: 24px; }
QProgressBar { border-color: #814058; }
QCheckBox::indicator:unchecked { background: #241520; border: 2px solid #ab7488; border-radius: 5px; width: 20px; height: 20px; }
QLabel#albumArtist, QLabel#notice { color: #dbc1cf; }
QLabel#cdHeading { color: #ff647b; }
"""


def theme_name(config):
    return "red-light" if config.get("theme") == "red-light" else "classic"


def apply_theme(name):
    app = QApplication.instance()
    style = RED_LIGHT_STYLE if name == "red-light" else STYLE
    app.setProperty("discRoomTheme", name)
    if app.styleSheet() != style:
        app.setStyleSheet(style)


def red_light():
    return QApplication.instance().property("discRoomTheme") == "red-light"


def theme_icon(name, selected):
    """Show the colour and an independent tick for the active option."""
    pixmap = QPixmap(56, 56)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("#ff365a" if name == "red-light" else "#f4be68"))
    painter.drawEllipse(2, 2, 52, 52)
    if selected:
        painter.setPen(QPen(QColor("#190d18"), 6, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(15, 28, 24, 37)
        painter.drawLine(24, 37, 41, 19)
    painter.end()
    return QIcon(pixmap)


def _neon(painter, path):
    # A few translucent strokes give a static tube glow without a blur effect.
    for width, colour in ((10, "#14ff0033"), (6, "#40ff0026"), (3, "#f21d3b"), (1.15, "#fff0d8")):
        painter.setPen(QPen(QColor(colour), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(path)


class Wordmark(QLabel):
    def __init__(self):
        super().__init__("DISC  ROOM")
        self.setObjectName("brand")

    def paintEvent(self, event):
        if not red_light():
            return super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(0, self.height() / 2)
        font = QFont("DejaVu Sans", 18, QFont.Bold)
        font.setPixelSize(22)
        letters = QPainterPath()
        letters.addText(0, 0, font, "DISC ROOM")
        bounds = letters.boundingRect()
        painter.save()
        painter.scale((self.width() - 12) / bounds.width(), 1.15)
        painter.translate(5 - bounds.left(), -6 - bounds.center().y())
        _neon(painter, letters)
        painter.restore()
        font.setPixelSize(10)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 2.5)
        painter.setFont(font)
        painter.setPen(QColor("#ff94a1"))
        painter.drawText(QRectF(0, 9, self.width(), 18), Qt.AlignCenter, "AMSTERDAM")


class CanalSign(QWidget):
    """An illuminated row of canal houses in the CD panel's existing gap."""
    def paintEvent(self, event):
        if not red_light() or self.height() < 28:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        scale = min(self.width() / 220, self.height() / 66)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(scale, scale)
        path = QPainterPath()
        path.moveTo(-104, 19)
        path.lineTo(104, 19)
        for i, height in enumerate((22, 30, 23, 36, 25, 29, 21)):
            x = i * 24 - 82
            _gable(path, x, 19 - height, 20, 19, i % 3)
            for dx in (6, 14):
                path.moveTo(x + dx, 7)
                path.lineTo(x + dx, 12)
        _neon(painter, path)


def _gable(path, x, y, width, base, kind):
    """Draw a triangular, stepped or bell-shaped gable."""
    path.moveTo(x, base)
    path.lineTo(x, y)
    if kind == 0:
        path.lineTo(x + width * .5, y - width * .55)
    elif kind == 1:
        for step in (1, 2, 3, 2, 1):
            path.lineTo(path.currentPosition().x(), y - step * width * .15)
            path.lineTo(path.currentPosition().x() + width * .2, y - step * width * .15)
    else:
        path.cubicTo(x + width * .42, y, x + width * .12, y - width * .5, x + width * .5, y - width * .5)
        path.cubicTo(x + width * .88, y - width * .5, x + width * .58, y, x + width, y)
    path.lineTo(x + width, y)
    path.lineTo(x + width, base)


class DancerArtwork:
    """Shuffle once per round, decoding only the current Now Playing picture."""
    def __init__(self):
        self.remaining = []
        self.last = None
        self.track = None
        self.picture = None

    def set_track(self, track):
        if track == self.track:
            return False
        self.track = track
        self.picture = None
        return True

    def current(self):
        if self.track is None or self.picture is not None:
            return self.picture
        if not self.remaining:
            self.remaining = list(DANCER_SCENES)
            random.shuffle(self.remaining)
            # Avoid the previous round's final scene on the first new track.
            if self.remaining[-1] == self.last:
                self.remaining.reverse()
        name = self.remaining.pop()
        self.picture = QPixmap()
        try:
            with ZipFile(DANCER_PACK) as pack:
                self.picture.loadFromData(pack.read(name), "JPEG")
        except (OSError, KeyError, BadZipFile, RuntimeError):
            pass  # Missing or unreadable artwork falls back to the canal.
        if not self.picture.isNull():
            self.last = name
        return self.picture


def paint_canal(painter, rect, seed, initials, dancers=None):
    scene = dancers.current() if dancers else None
    alignment = Qt.AlignLeft | Qt.AlignBottom
    if scene is not None and not scene.isNull():
        painter.save()
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        # Keep the whole pose visible for square artwork on wide screens.
        square = scene.width() == scene.height()
        mode = Qt.KeepAspectRatio if square else Qt.KeepAspectRatioByExpanding
        target = QRect(rect.topLeft(), scene.size().scaled(rect.size(), mode))
        target.moveCenter(rect.center())
        if square and target.width() < rect.width():
            # Continue the colours at the edges without repeating the lights.
            left, right = QRect(rect), QRect(rect)
            left.setRight(target.left() - 1)
            right.setLeft(target.right() + 1)
            painter.drawPixmap(left, scene, QRect(0, 0, 1, scene.height()))
            painter.drawPixmap(right, scene, QRect(scene.width() - 1, 0, 1, scene.height()))
        painter.drawPixmap(target, scene)
        painter.restore()
        if dancers.last == "neon-hair-sweep.jpg":
            # The left shoe occupies the usual initials position.
            alignment = Qt.AlignLeft | Qt.AlignTop
    else:
        _paint_skyline(painter, rect, seed)
    painter.setPen(QColor("#fff8fa"))
    font = QFont("DejaVu Sans", 28, QFont.Bold)
    font.setPixelSize(max(22, min(rect.width(), rect.height()) // 5))
    painter.setFont(font)
    painter.drawText(rect.adjusted(16, 9, -12, -9), alignment, initials)


def _paint_skyline(painter, rect, seed):
    """Original, deterministic cover for albums without downloaded artwork."""
    painter.save()
    painter.scale(rect.width() / 360, rect.height() / 160)
    # Vary the view per album. Keep the moon round on different aspect ratios.
    sky, glow, lamp = (("#35122f", "#ff3459", "#ff9577"),
                       ("#241945", "#d63683", "#ff6c9b"),
                       ("#1b1a43", "#9359cb", "#ff6596"))[seed[1] % 3]
    moon = 85 + seed[2] % 185
    gradient = QRadialGradient(moon, 90, 175)
    gradient.setColorAt(0, QColor(glow))
    gradient.setColorAt(.55, QColor(sky))
    gradient.setColorAt(1, QColor("#120c20"))
    painter.fillRect(0, 0, 360, 160, gradient)
    painter.setPen(Qt.NoPen)
    for i, b in enumerate(seed):
        painter.fillRect(QRectF(i * 12, b % 62, 1, 1), QColor("#9cffe5eb"))
    painter.setBrush(QColor("#ffdec2"))
    ratio = 360 * rect.height() / (160 * rect.width())
    painter.drawEllipse(QPointF(moon, 28), 13 * ratio, 13)
    painter.setBrush(Qt.NoBrush)

    # Narrow houses, lit windows and their broken reflections on the water.
    water = QLinearGradient(0, 113, 0, 160)
    water.setColorAt(0, QColor(sky))
    water.setColorAt(1, QColor("#0d0817"))
    painter.fillRect(0, 113, 360, 47, water)
    for i in range(13):
        x = i * 30 - seed[3] % 25
        y = 60 + seed[i] % 23
        path = QPainterPath()
        _gable(path, x, y, 29, 110, seed[i] % 3)
        painter.fillPath(path, QColor(("#180d20", "#281127", "#120e1c")[seed[i + 1] % 3]))
        painter.setPen(QPen(QColor(glow), .7))
        painter.drawPath(path)
        for row in range(3):
            for col in range(3):
                light = seed[(i * 3 + row) % len(seed)] >> (2 * col)
                if light % 4 and y + row * 12 <= 81:
                    colour = lamp if light % 3 else "#ffe0a4"
                    painter.fillRect(x + 5 + col * 8, y + row * 12 + 5, 3, 7, QColor(colour))
        neon = i % 3 == seed[4] % 3
        if neon:
            sign = QPainterPath()
            sign.addRect(QRectF(x + 4, 95, 21, 13))
            _neon(painter, sign)
        reflection = QColor("#ff163d" if neon else lamp)
        for j in range(11):
            n = seed[(i + 3 * j) % len(seed)]
            reflection.setAlpha((175 if neon else 90) - j * 8)
            painter.fillRect(x + n % 11, 115 + j * 4, 5 + n % 15, 1 + n % 2, reflection)
    painter.fillRect(0, 110, 360, 3, QColor("#110b18"))
    shade = QLinearGradient(0, 0, 126, 0)
    shade.setColorAt(0, QColor("#ec110918"))
    shade.setColorAt(1, QColor("#00110918"))
    painter.fillRect(0, 0, 126, 160, shade)
    painter.restore()
