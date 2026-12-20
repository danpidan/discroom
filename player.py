"""Asynchronous mpv controls and large touchscreen transport/volume controls."""
import bisect
import math
import os
from pathlib import Path
import queue
import tempfile
import threading
import uuid

from PyQt5.QtCore import Qt, QProcess, QThread, QTimer, pyqtSignal
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QSlider, QMessageBox, QStyle, QStyleOptionSlider)

from core import require_storage, save_config
from mpv_control import ControlCancelled, request_batch, report_playback_exit


def control_button(text, callback):
    item = QPushButton(text)
    item.setMinimumHeight(58)
    item.clicked.connect(callback)
    return item


def clock(value):
    value = int(value or 0)
    return f"{value // 60}:{value % 60:02d}"


def music_playlist(sources):
    """Keep large stored-music queues out of the operating system argv limit."""
    paths = [str(Path(source).resolve()) for source in sources]
    if any("\n" in path or "\r" in path for path in paths):
        raise ValueError("A music file has a line break in its name. Rename that file before playing this queue.")
    descriptor, path = tempfile.mkstemp(prefix="discroom-queue-", suffix=".m3u8")
    playlist = None
    try:
        playlist = os.fdopen(descriptor, "w", encoding="utf-8", newline="\n")
        with playlist:
            playlist.write("#EXTM3U\n")
            playlist.writelines(source + "\n" for source in paths)
    except BaseException:
        if playlist is None:
            os.close(descriptor)
        Path(path).unlink(missing_ok=True)
        raise
    return path


class SeekSlider(QSlider):
    """Make the whole timeline a touch target, with normal keyboard controls."""

    def value_at(self, point):
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        groove = self.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderGroove, self)
        handle = self.style().subControlRect(QStyle.CC_Slider, option, QStyle.SC_SliderHandle, self)
        if self.orientation() == Qt.Horizontal:
            position = point.x() - groove.x() - handle.width() // 2
            span = groove.width() - handle.width()
        else:
            position = point.y() - groove.y() - handle.height() // 2
            span = groove.height() - handle.height()
        return QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), position,
                                              max(0, span), option.upsideDown)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setFocus(Qt.MouseFocusReason)
            self.setSliderDown(True)
            self.setSliderPosition(self.value_at(event.pos()))
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.isSliderDown():
            self.setSliderPosition(self.value_at(event.pos()))
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.isSliderDown():
            self.setSliderPosition(self.value_at(event.pos()))
            self.setSliderDown(False)
            event.accept()
        else:
            super().mouseReleaseEvent(event)


class ControlWorker(QThread):
    completed = pyqtSignal(int, str, object)
    failed = pyqtSignal(int, str, str)

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.tasks = queue.Queue()
        self.lock = threading.Lock()
        self.pending = set()
        self.volumes = {}
        self.generation = 0

    def session(self, generation):
        self.generation = generation

    def submit(self, generation, kind, command=None):
        key = (generation, kind)
        with self.lock:
            if kind == "volume":
                self.volumes[generation] = command
            if kind in ("state", "volume"):
                if key in self.pending:
                    return
                self.pending.add(key)
        self.tasks.put((generation, kind, command))

    def run(self):
        while True:
            task = self.tasks.get()
            if task is None:
                return
            generation, kind, command = task
            with self.lock:
                self.pending.discard((generation, kind))
                if kind == "volume":
                    command = self.volumes.pop(generation, command)
            if generation != self.generation:
                continue
            try:
                if kind == "state":
                    properties = ["time-pos", "duration", "pause", "playlist-pos", "chapter", "volume"]
                    replies = request_batch(self.path, [["get_property", key] for key in properties],
                                            cancelled=lambda: generation != self.generation)
                    result = {key: reply.get("data") for key, reply in zip(properties, replies)
                              if reply.get("error") == "success"}
                    result["_seek_revision"] = command
                else:
                    if kind == "volume":
                        actual = ["set_property", "volume", command]
                    elif kind == "seek":
                        actual = ["seek", command[1], "absolute+exact"]
                    else:
                        actual = command
                    reply = request_batch(self.path, [actual], cancelled=lambda: generation != self.generation)[0]
                    if reply.get("error") != "success":
                        raise RuntimeError(reply.get("error", "Playback control failed."))
                    result = command[0] if kind == "seek" else command if kind == "volume" else reply.get("data")
                self.completed.emit(generation, kind, result)
            except ControlCancelled:
                pass
            except Exception as exc:
                self.failed.emit(generation, kind, str(exc))

    def shutdown(self):
        self.generation = -1
        self.tasks.put(None)
        self.wait(1800)


class Player(QWidget):
    changed = pyqtSignal()

    def __init__(self, config, parent):
        super().__init__(parent)
        self.main = parent
        self.config = config
        self.demo = parent.demo
        self.sources = []
        self.names = []
        self.position = -1
        self.playback_state = "stopped"
        self.from_cd = False
        self.cd_offsets = []
        self.cd_seek_target = None
        self.track_seconds = []
        self.duration = 0
        self.generation = 0
        self.intentional_stop = False
        self.pending_volume = None
        self.seek_revision = 0
        self.pending_seek = None
        self.requested_seek = None
        user_id = os.getuid() if hasattr(os, "getuid") else 0
        self.ipc = str(Path(tempfile.gettempdir()) / f"discroom-{user_id}-{uuid.uuid4().hex}.sock")
        self.playlist_path = None
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.process.started.connect(self.started)
        self.process.readyReadStandardError.connect(self.read_error)
        self.diagnostics = ""
        self.control = ControlWorker(self.ipc)
        self.control.completed.connect(self.control_result)
        self.control.failed.connect(self.control_failure)
        self.control.start()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        top = QHBoxLayout()
        labels = QVBoxLayout()
        self.title = QLabel("Choose something to play")
        self.title.setMinimumWidth(150)
        self.title.setMaximumWidth(245)
        self.title.setWordWrap(True)
        self.artist = QLabel("Your music")
        self.artist.setWordWrap(True)
        self.artist.setMaximumWidth(245)
        labels.addWidget(self.title)
        labels.addWidget(self.artist)
        top.addLayout(labels, 1)
        top.addWidget(control_button("Previous", lambda: self.skip(-1)))
        self.pause = control_button("Play", self.toggle)
        top.addWidget(self.pause)
        top.addWidget(control_button("Next", lambda: self.skip(1)))
        top.addWidget(control_button("Stop", self.stop))
        top.addSpacing(10)
        top.addWidget(control_button("-", lambda: self.volume.setValue(self.volume.value() - 5)))
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(max(0, min(100, int(config.get("volume", 40)))))
        self.volume.setMinimumWidth(130)
        self.volume.setMaximumWidth(190)
        self.volume.setMinimumHeight(40)
        self.volume.setPageStep(5)
        top.addWidget(self.volume)
        top.addWidget(control_button("+", lambda: self.volume.setValue(self.volume.value() + 5)))
        self.volume_text = QLabel(f"{self.volume.value()}%")
        self.volume_text.setMinimumWidth(50)
        top.addWidget(self.volume_text)
        layout.addLayout(top)
        timeline = QHBoxLayout()
        self.elapsed = QLabel("0:00")
        timeline.addWidget(self.elapsed)
        self.seek = SeekSlider(Qt.Horizontal)
        self.seek.setRange(0, 1000)
        self.seek.setMinimumHeight(48)
        self.seek.setAccessibleName("Song position")
        self.seek.setToolTip("Tap or drag to change the song position")
        self.seek.sliderReleased.connect(self.seek_to)
        self.seek.sliderMoved.connect(self.preview_seek)
        self.seek.actionTriggered.connect(self.seek_action)
        timeline.addWidget(self.seek, 1)
        self.total = QLabel("0:00")
        timeline.addWidget(self.total)
        layout.addLayout(timeline)
        self.volume.valueChanged.connect(self.set_volume)
        self.volume_save_timer = QTimer(self)
        self.volume_save_timer.setSingleShot(True)
        self.volume_save_timer.timeout.connect(self.save_volume)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(800)

    def set_volume(self, value):
        self.config["volume"] = value
        self.volume_text.setText(f"{value}%")
        self.volume_save_timer.start(500)
        if self.process.state() == QProcess.Running:
            self.pending_volume = value
            self.control.submit(self.generation, "volume", value)

    def save_volume(self):
        if not self.demo:
            try:
                save_config(self.config)
            except Exception as exc:
                self.main.message.setText(f"Volume changed, but its preference could not be saved: {exc}")

    def started(self):
        if self.intentional_stop:
            return
        self.playback_state = "playing"
        self.pending_volume = self.volume.value()
        self.control.submit(self.generation, "volume", self.volume.value())
        self.changed.emit()

    def play(self, sources, names, from_cd=False, cd_offsets=None, start_seconds=0, start_index=0,
             *, track_seconds=None):
        # Copy lists before stop clears the previous session, including replay calls.
        sources, names, cd_offsets = list(sources), list(names), list(cd_offsets or [])
        track_seconds = list(track_seconds) if track_seconds is not None else [0] * len(names)
        self.stop()
        if not sources or not names:
            return
        if not self.demo and not self.config.get("audio_device"):
            QMessageBox.information(self, "Choose an audio output", "Open Settings, choose your USB DAC and press Save.")
            return
        if not self.demo and not from_cd:
            try:
                require_storage(self.config)
            except Exception as exc:
                QMessageBox.warning(self, "Music drive", str(exc))
                return
            try:
                self.playlist_path = music_playlist(sources)
            except Exception as exc:
                QMessageBox.warning(self, "Playback queue", f"The music queue could not be prepared: {exc}")
                return
        self.sources, self.names, self.from_cd = sources, names, from_cd
        self.cd_offsets = cd_offsets
        self.cd_seek_target = start_seconds if from_cd else None
        self.track_seconds = track_seconds
        # Publish the selected track before mpv's first poll, including CDs
        # where the source is one stream and the selection is a time offset.
        display = sum(offset <= start_seconds for offset in cd_offsets) - 1 if from_cd and cd_offsets else start_index
        self.position = max(0, min(display, len(names) - 1))
        self.diagnostics = ""
        self.intentional_stop = False
        self.playback_state = "playing" if self.demo else "loading"
        self.title.setText(names[self.position][0])
        self.artist.setText(names[self.position][1] + (" · demo" if self.demo else ""))
        self.update_timeline(start_seconds)
        self.pause.setText("Pause")
        self.changed.emit()
        if self.demo:
            return
        args = ["--no-video", "--no-config", "--keep-open=no", "--loop-playlist=no", "--loop-file=no", "--msg-level=all=warn",
                f"--input-ipc-server={self.ipc}", f"--audio-device={self.config['audio_device']}",
                f"--volume={self.volume.value()}"]
        if from_cd:
            args += [f"--cdrom-device={self.config['device']}", f"--start={start_seconds}"]
            args += ["--"] + sources
        else:
            args.append(f"--playlist={self.playlist_path}")
            if self.position:
                args.append(f"--playlist-start={self.position}")
        self.process.start("mpv", args)

    def read_error(self):
        self.diagnostics = (self.diagnostics + bytes(self.process.readAllStandardError()).decode("utf-8", "replace"))[-2500:]

    def process_error(self, error):
        if error == QProcess.FailedToStart and not self.intentional_stop:
            self.clear_playlist()
            self.playback_state = "error"
            self.pause.setText("Play")
            self.changed.emit()
            QMessageBox.warning(self, "Playback", "mpv could not start. Install it with: sudo apt install mpv")

    def finished(self, code, status):
        self.read_error()
        self.clear_playlist()
        self.pause.setText("Play")
        failed = report_playback_exit(code, status == QProcess.NormalExit, self.intentional_stop)
        self.playback_state = "stopped" if self.intentional_stop else "error" if failed else "finished"
        self.changed.emit()
        if failed:
            QMessageBox.warning(self, "Playback stopped",
                                "Playback could not continue. Check the selected audio output in Settings.\n\n"
                                + (self.diagnostics or "The playback process stopped unexpectedly."))

    def command(self, command):
        if self.process.state() == QProcess.Running:
            self.control.submit(self.generation, "command", command)

    def toggle(self):
        if self.demo and self.sources:
            self.playback_state = "playing" if self.playback_state == "paused" else "paused"
            self.pause.setText("Play" if self.playback_state == "paused" else "Pause")
            self.changed.emit()
        elif self.process.state() == QProcess.Running:
            self.command(["cycle", "pause"])
        elif self.sources:
            self.play(self.sources, self.names, self.from_cd, self.cd_offsets, track_seconds=self.track_seconds)

    def skip(self, direction):
        if self.demo:
            if self.names:
                position = max(0, min(self.position + direction, len(self.names) - 1))
                if position != self.position:
                    self.position = position
                    self.title.setText(self.names[position][0])
                    self.artist.setText(self.names[position][1] + " · demo")
                    self.update_timeline(0)
                    self.changed.emit()
            return
        self.command(["add", "chapter", direction] if self.from_cd else
                     ["playlist-next" if direction > 0 else "playlist-prev", "force"])

    def clear_playlist(self):
        if self.playlist_path is not None:
            try:
                Path(self.playlist_path).unlink(missing_ok=True)
            except OSError:
                # Playback must still stop if the temporary directory disappears.
                return
            self.playlist_path = None

    def stop(self):
        self.intentional_stop = True
        self.generation += 1
        self.control.session(self.generation)
        self.pending_volume = None
        self.seek_revision = 0
        self.pending_seek = None
        self.requested_seek = None
        if self.process.state() != QProcess.NotRunning:
            self.process.terminate()
            if not self.process.waitForFinished(700):
                self.process.kill()
                self.process.waitForFinished(500)
        self.clear_playlist()
        self.from_cd = False
        self.sources = []
        self.names = []
        self.cd_offsets = []
        self.cd_seek_target = None
        self.track_seconds = []
        self.position = -1
        self.playback_state = "stopped"
        self.title.setText("Choose something to play")
        self.artist.setText("Your music")
        self.pause.setText("Play")
        self.duration = 0
        self.elapsed.setText("0:00")
        self.total.setText("0:00")
        self.seek.setValue(0)
        if os.path.exists(self.ipc):
            os.unlink(self.ipc)
        self.changed.emit()

    def update_timeline(self, elapsed, reported_duration=0):
        # CDDA is a single stream. Its reported duration can grow as mpv
        # reads ahead. The disc table of contents includes the last track too.
        position = self.position
        duration = self.track_seconds[position] if position < len(self.track_seconds) else 0
        if self.from_cd:
            if position < len(self.cd_offsets):
                start = self.cd_offsets[position]
                elapsed -= start
                if not duration and position + 1 < len(self.cd_offsets):
                    duration = self.cd_offsets[position + 1] - start
        elif not duration:
            duration = reported_duration or 0
        self.duration = duration if math.isfinite(duration) and duration > 0 else 0
        elapsed = max(0, min(elapsed, self.duration)) if self.duration else max(0, elapsed)
        self.elapsed.setText(clock(elapsed))
        self.total.setText(clock(self.duration))
        self.seek.setValue(int(elapsed / self.duration * 1000) if self.duration else 0)

    def preview_seek(self, value):
        if self.duration:
            self.elapsed.setText(clock(value * self.duration / 1000))

    def seek_action(self, action):
        # Qt emits this before updating value(), so read the new slider position.
        # Dragging commits on release; arrows, Page Up/Down and Home/End commit here.
        if not self.seek.isSliderDown():
            self.seek_to(self.seek.sliderPosition())

    def seek_to(self, value=None):
        if self.duration and self.process.state() == QProcess.Running:
            value = self.seek.value() if value is None else value
            self.preview_seek(value)
            self.seek_revision += 1
            target = value * self.duration / 1000
            if self.from_cd and 0 <= self.position < len(self.cd_offsets):
                target += self.cd_offsets[self.position]
            self.requested_seek = (self.seek_revision, target)
            self.submit_seek()

    def submit_seek(self):
        # Coalesce repeated key presses or a second drag while mpv is responding.
        if self.pending_seek is None and self.requested_seek is not None:
            request = self.requested_seek
            self.requested_seek = None
            self.pending_seek = request[0]
            if self.from_cd:
                self.cd_seek_target = request[1]
            self.control.submit(self.generation, "seek", request)

    def tick(self):
        if self.process.state() == QProcess.Running and self.pending_seek is None:
            self.control.submit(self.generation, "state", self.seek_revision)

    def control_result(self, generation, kind, result):
        if generation != self.generation or self.process.state() != QProcess.Running:
            return
        if kind == "volume":
            if result == self.pending_volume:
                self.pending_volume = None
            return
        if kind == "seek":
            if result == self.pending_seek:
                self.pending_seek = None
                self.submit_seek()
                self.tick()
            return
        if kind != "state":
            return
        elapsed = result.get("time-pos")
        changed = False
        if isinstance(result.get("pause"), bool):
            state = "paused" if result["pause"] else "playing"
            changed = state != getattr(self, "playback_state", None)
            self.playback_state = state
            self.pause.setText("Play" if result["pause"] else "Pause")
        # Keep the track, seek origin and preview together during a drag or
        # seek. A partial poll during buffering must not reset them to zero.
        if (not self.seek.isSliderDown() and self.pending_seek is None
                and result.get("_seek_revision") == self.seek_revision
                and isinstance(elapsed, (int, float)) and math.isfinite(elapsed)):
            if self.from_cd and self.cd_offsets:
                # The audio output buffer can put mpv's clock just behind an
                # exact seek, even while paused. Don't show the previous song
                # when seeking to the start of this one. Drop the correction
                # once playback catches up or moves elsewhere.
                target = self.cd_seek_target
                if target is not None and 0 < target - elapsed <= 0.5:
                    elapsed = target
                else:
                    self.cd_seek_target = None
                # The chapter and time replies can straddle a track boundary.
                position = max(0, bisect.bisect_right(self.cd_offsets, elapsed) - 1)
            else:
                position = result.get("chapter" if self.from_cd else "playlist-pos", self.position)
            if isinstance(position, int) and 0 <= position < len(self.names):
                if position != self.position:
                    self.position = position
                    self.title.setText(self.names[position][0])
                    self.artist.setText(self.names[position][1])
                    changed = True
                self.update_timeline(elapsed, result.get("duration"))
        if self.pending_volume is None and not self.volume.isSliderDown() and isinstance(result.get("volume"), (int, float)):
            value = max(0, min(100, round(result["volume"])))
            self.volume.blockSignals(True)
            self.volume.setValue(value)
            self.volume.blockSignals(False)
            self.volume_text.setText(f"{value}%")
        if changed:
            self.changed.emit()

    def control_failure(self, generation, kind, message):
        if generation != self.generation or self.process.state() != QProcess.Running:
            return
        if kind == "volume":
            self.pending_volume = None
            self.main.message.setText(f"Volume control could not apply the change: {message}")
        elif kind in ("command", "seek"):
            self.main.message.setText(f"Playback control could not apply the change: {message}")
            if kind == "seek":
                self.pending_seek = None
                self.cd_seek_target = None
                self.submit_seek()
                self.tick()

    def shutdown(self):
        self.timer.stop()
        self.volume_save_timer.stop()
        self.save_volume()
        self.stop()
        if self.control.isRunning():
            self.control.shutdown()
