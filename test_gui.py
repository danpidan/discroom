"""Real, offscreen Qt checks for the 1280 x 720 logical touchscreen layout.

These tests use demo data and never access a CD, music drive, DAC or settings.
Linux CI installs the normal application dependencies. Platforms without Qt or
the application's Linux fcntl dependency skip this optional GUI test module.
"""
import os
import unittest
from unittest.mock import Mock, patch


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    import fcntl  # The application is Linux based; do not shim it in the tests.
    from PyQt5.QtCore import QEvent, QPoint, QPointF, QSize, Qt, QTimer
    from PyQt5.QtGui import QMouseEvent
    from PyQt5.QtTest import QTest
    from PyQt5.QtWidgets import QApplication, QDialog, QListWidget, QMessageBox, QPushButton
except ImportError as exc:
    GUI_AVAILABLE = False
    GUI_UNAVAILABLE = f"Real GUI tests require PyQt5 and Linux fcntl: {exc}"
else:
    GUI_AVAILABLE = True
    GUI_UNAVAILABLE = ""
    import discroom
    from core import Album, Track, default_config
    from player import SeekSlider


@unittest.skipUnless(GUI_AVAILABLE, GUI_UNAVAILABLE)
class DisplayScalingTests(unittest.TestCase):
    def test_full_hd_keeps_startup_arguments_and_scales_once(self):
        with patch("discroom.QApplication") as qt, patch("discroom.os.execve") as restart, \
                patch.dict(os.environ, {"DISCROOM_LAUNCHER": "1"}, clear=True), \
                patch("sys.argv", ["discroom.py", "--fullscreen", "--ready-file", "marker"]) as argv:
            screen = qt.return_value.primaryScreen.return_value
            screen.size.return_value = QSize(1920, 1080)
            screen.devicePixelRatio.return_value = 1
            discroom.create_application()
            restart.assert_called_once_with(discroom.sys.executable, [discroom.sys.executable, *argv],
                                            {"DISCROOM_LAUNCHER": "1", "QT_SCALE_FACTOR": "1.5"})
            os.environ["QT_SCALE_FACTOR"] = "1.5"
            self.assertIs(discroom.create_application(), qt.return_value)
            self.assertEqual(restart.call_count, 1)

    def test_keeps_smaller_screens_and_existing_scaling(self):
        for width, height, ratio, env in (
            (1280, 720, 1, {}), (1920, 1000, 1, {}), (1600, 1080, 1, {}),
            (1920, 1080, 2, {}), (1920, 1080, 1, {"QT_SCALE_FACTOR": "1"}),
            (1920, 1080, 1, {"QT_SCREEN_SCALE_FACTORS": "1.25"}),
        ):
            with self.subTest(size=(width, height), ratio=ratio, env=env), \
                    patch("discroom.QApplication") as qt, patch("discroom.os.execve") as restart, \
                    patch.dict(os.environ, env, clear=True):
                screen = qt.return_value.primaryScreen.return_value
                screen.size.return_value = QSize(width, height)
                screen.devicePixelRatio.return_value = ratio
                self.assertIs(discroom.create_application(), qt.return_value)
                restart.assert_not_called()


class GuiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(["discroom-gui-tests"])
        cls.app.setQuitOnLastWindowClosed(False)
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(discroom.STYLE)

    def process_events(self):
        self.app.processEvents()
        QTest.qWait(10)
        self.app.processEvents()


@unittest.skipUnless(GUI_AVAILABLE, GUI_UNAVAILABLE)
class DiscRoomGuiTests(GuiTestCase):
    def setUp(self):
        # Demo mode already blocks these operations; guards make a regression
        # fail the test instead of accessing the developer's machine.
        for target in ("discroom.save_config", "player.save_config", "discroom.require_storage",
                       "player.require_storage", "discroom.read_disc", "discroom.drive_has_disc",
                       "discroom.request_power", "discroom.run_checked"):
            guard = patch(target, side_effect=AssertionError(f"GUI test attempted {target}"))
            guard.start()
            self.addCleanup(guard.stop)
        self.window = discroom.MainWindow(default_config(), demo=True)
        self.addCleanup(self.close_window)
        self.window.resize(1280, 720)
        self.window.show()
        self.process_events()

    def close_window(self):
        for dialog in self.window.findChildren(QDialog):
            dialog.reject()
        self.window.close()
        self.process_events()
        self.assertFalse(self.window.player.control.isRunning())

    def test_home_fits_1280_by_720_and_uses_large_buttons(self):
        self.assertEqual(self.window.size(), QSize(1280, 720))
        if self.window.devicePixelRatioF() == 1.5:
            self.assertEqual(self.window.grab().size(), QSize(1920, 1080))
        minimum = self.window.minimumSizeHint()
        self.assertLessEqual(minimum.width(), 1280)
        self.assertLessEqual(minimum.height(), 720)
        controls = self.window.centralWidget().findChildren(QPushButton)
        home_controls = [control for control in controls if not self.window.keyboard.isAncestorOf(control)]
        self.assertGreater(len(home_controls), 15)
        for control in home_controls:
            with self.subTest(button=control.text()):
                self.assertTrue(control.property("homeControl"))
                self.assertGreaterEqual(control.minimumHeight(), 72)
        for control in self.window.keyboard.findChildren(QPushButton):
            self.assertFalse(control.property("homeControl"))

    def test_cd_total_counts_stored_discs_across_filters_and_views(self):
        window = self.window
        self.assertEqual(window.cd_count.text(), "6")
        self.assertIsNotNone(window.disc)  # The CD in the tray is separate.
        window.search.setText("Blue Hour")
        window.filters["Genre"].setCurrentIndex(1)
        window.navigate("Favourites")
        self.assertEqual(window.cd_count.text(), "6")
        window.toggle_now_playing()
        self.assertTrue(window.cd_count.isVisible())
        self.assertEqual(window.cd_count.text(), "6")

    def test_cd_total_follows_library_scans_and_drive_availability(self):
        window = self.window
        discs = [Album(str(i), "Live", "Band", tracks=[
            Track(f"/Live/Disc {i}/{n}.flac", "Song", "Band", n, 60) for n in (1, 2)
        ]) for i in (1, 2)]
        with patch.object(window, "demo", False), patch("discroom.require_storage") as storage, \
                patch.object(window, "work") as work:
            for count in (2, 1, 0):
                window.refresh_library()
                work.call_args.args[1]((discs[:count], 0))
                self.assertEqual(window.cd_count.text(), str(count))
            storage.side_effect = RuntimeError("Disconnected")
            window.storage_status()
            self.assertEqual(window.cd_count.text(), "—")
            storage.side_effect = None
            window.refresh_library()
            work.call_args.args[1]((discs, 0))
            self.assertEqual(window.cd_count.text(), "2")

    def test_cd_total_fits_at_right_of_drive_usage(self):
        window = self.window
        window.storage.setText("Drive used: 999.9 GB · 1000 GB free")
        window.cd_count.setText("1,234")
        self.process_events()
        self.assertEqual(window.size(), QSize(1280, 720))
        self.assertGreaterEqual(window.storage.width(), window.storage.sizeHint().width())
        self.assertGreaterEqual(window.cd_count.width(), window.cd_count.sizeHint().width())
        self.assertEqual(window.cd_count.geometry().right(), window.storage_bar.geometry().right())
        self.assertLess(window.cd_count.geometry().bottom(), window.storage_bar.geometry().top())

    def test_first_row_of_album_buttons_fits_without_scrolling(self):
        viewport = self.window.scroll.viewport()
        for column in range(2):
            card = self.window.grid.itemAtPosition(0, column).widget()
            button = card.findChild(QPushButton)
            self.assertTrue(button.isVisible())
            for point in (button.rect().topLeft(), button.rect().bottomRight()):
                self.assertTrue(viewport.rect().contains(button.mapTo(viewport, point)))

    def test_album_scrollbar_drags_from_the_wider_edge_at_the_top(self):
        bar = self.window.scroll.verticalScrollBar()
        self.assertTrue(bar.isVisible())
        self.assertGreaterEqual(bar.width(), 32)
        self.assertFalse(self.window.scroll.horizontalScrollBar().isVisible())
        start = QPoint(bar.width() - 5, 20)
        end = start + QPoint(0, 60)
        QTest.mousePress(bar, Qt.LeftButton, pos=start)
        self.assertTrue(bar.isSliderDown())
        move = QMouseEvent(QEvent.MouseMove, QPointF(end), Qt.NoButton, Qt.LeftButton, Qt.NoModifier)
        QApplication.sendEvent(bar, move)
        QTest.mouseRelease(bar, Qt.LeftButton, pos=end)
        self.assertGreater(bar.value(), 0)
        self.assertLess(self.window.grid_widget.y(), 0)

    def test_keyboard_keeps_window_and_transport_inside_720_pixels(self):
        original_size = self.window.size()
        self.window.show_keyboard()
        self.process_events()
        self.assertTrue(self.window.keyboard.isVisible())
        self.assertEqual(self.window.size(), original_size)
        self.assertLessEqual(self.window.minimumSizeHint().height(), 720)
        central = self.window.centralWidget()
        for widget in (self.window.keyboard, self.window.player):
            bottom = widget.mapTo(central, widget.rect().bottomRight())
            self.assertLess(bottom.y(), central.height())

    def test_album_rows_show_track_duration_and_real_file_size(self):
        album = Album("gui-album", "Test album", "Test artist", "2026", "Test", tracks=[
            Track("/demo/one.flac", "First song", "First artist", 1, 125, 12_500_000),
            Track("/demo/two.flac", "Second song", "Second artist", 2, 179, 9_876_543),
        ])
        captured = {}
        watchdog = QTimer(self.window)
        watchdog.setSingleShot(True)

        def close_modal():
            for dialog in self.window.findChildren(QDialog):
                dialog.reject()

        def capture_modal():
            dialog = QApplication.activeModalWidget()
            try:
                if not isinstance(dialog, QDialog):
                    raise AssertionError("The album dialog did not become modal")
                tracks = dialog.findChild(QListWidget)
                captured["rows"] = [tracks.item(index).text() for index in range(tracks.count())]
                captured["tooltips"] = [tracks.item(index).toolTip() for index in range(tracks.count())]
            except BaseException as exc:
                # An exception escaping a Qt timer callback can abort Python.
                captured["error"] = exc
            finally:
                close_modal()

        watchdog.timeout.connect(close_modal)
        watchdog.start(2000)
        QTimer.singleShot(0, capture_modal)
        try:
            self.window.open_album(album)
        finally:
            watchdog.stop()
        if "error" in captured:
            raise captured["error"]
        self.assertEqual(len(captured["rows"]), 2)
        self.assertIn("First song", captured["rows"][0])
        self.assertIn("2:05", captured["rows"][0])
        self.assertIn("12.5 MB", captured["rows"][0])
        self.assertIn("2:59", captured["rows"][1])
        self.assertIn("9.9 MB", captured["rows"][1])
        self.assertIn("12,500,000 bytes", captured["tooltips"][0])

    def test_shuffle_queues_all_library_tracks_even_when_search_hides_them(self):
        self.window.search.setText("no matching album")
        expected = {track.path: (track.title, track.artist)
                    for album in self.window.albums for track in album.tracks}
        with patch.object(self.window.player, "play", Mock()) as play:
            self.window.shuffle_library()
        play.assert_called_once()
        sources, names = play.call_args.args
        self.assertCountEqual(sources, expected)
        self.assertEqual(len(sources), len(set(sources)))
        self.assertEqual(dict(zip(sources, names)), expected)
        self.assertIn(f"{len(expected)} tracks", self.window.message.text())

    def test_f11_toggles_fullscreen_with_search_focused(self):
        self.window.search.setFocus()
        QTest.keyClick(self.window.search, Qt.Key_F11)
        self.process_events()
        self.assertTrue(self.window.isFullScreen())
        self.assertEqual(self.window.fullscreen_button.text(), "Windowed")
        QTest.keyClick(self.window.search, Qt.Key_F11)
        self.process_events()
        self.assertFalse(self.window.isFullScreen())
        self.assertEqual(self.window.fullscreen_button.text(), "Full screen")

    def test_desktop_action_minimizes_without_closing_the_app(self):
        self.window.return_to_desktop()
        self.process_events()
        self.assertTrue(self.window.isMinimized())
        self.assertTrue(self.window.player.control.isRunning())
        self.assertIn("Full screen", self.window.message.text())

    def test_filter_blurs_the_window_and_restores_it_on_selection_or_escape(self):
        effects = self.window.dialog_effects
        for picker in [*self.window.filters.values(), self.window.sort]:
            picker.showPopup()
            self.process_events()
            dialog = self.app.activeModalWidget()
            self.assertIsInstance(dialog, QDialog)
            self.assertEqual(set(effects.backdrops), {self.window})
            overlay = effects.backdrops[self.window]
            self.assertTrue(overlay.isVisible())
            self.assertEqual(overlay.geometry(), self.window.rect())
            self.assertFalse(overlay.image.isNull())
            self.assertLess(overlay.image.width(), self.window.width())
            self.assertFalse(effects.timers)
            if picker is self.window.filters["Genre"]:
                self.window.resize(1300, 730)
                self.process_events()
                self.assertEqual(overlay.geometry(), self.window.rect())
                jazz = next(b for b in dialog.findChildren(QPushButton) if b.text() == "Jazz")
                QTest.mouseClick(jazz, Qt.LeftButton)
                self.assertEqual(picker.currentText(), "Jazz")
            else:
                QTest.keyClick(dialog, Qt.Key_Escape)
            self.process_events()
            self.assertFalse(effects.backdrops)
            self.assertEqual(effects.windows, [self.window])

    def test_nested_dialog_restores_the_previous_panel_and_ignores_other_windows(self):
        effects = self.window.dialog_effects
        unrelated = QDialog()
        unrelated.show()
        self.addCleanup(unrelated.close)
        self.assertFalse(effects.backdrops)
        outer, inner = QDialog(self.window), QDialog(self.window)
        outer.open()
        inner.open()
        self.assertEqual(set(effects.backdrops), {self.window, outer})
        inner.reject()
        self.assertEqual(set(effects.backdrops), {self.window})
        outer.accept()
        self.assertFalse(effects.backdrops)

    def test_copy_notification_times_out_via_ok_without_closing_the_picker(self):
        self.window.filters["Artist"].showPopup()
        self.process_events()
        picker = self.app.activeModalWidget()
        effects = self.window.dialog_effects
        captured = {}

        def inspect():
            box = self.app.activeModalWidget()
            timer = effects.timers.get(box)
            if timer:
                captured["interval"] = timer.interval()
                captured["covered"] = set(effects.backdrops)
                timer.start(50)

        watchdog = QTimer(self.window)
        watchdog.setSingleShot(True)
        watchdog.timeout.connect(lambda: self.app.activeModalWidget().reject())
        watchdog.start(3000)
        QTimer.singleShot(0, inspect)
        try:
            result = QMessageBox.information(self.window, "Copy complete", "Album saved successfully. CD ejected.")
        finally:
            watchdog.stop()
        self.assertEqual(captured, {"interval": 10_000, "covered": {self.window, picker}})
        self.assertEqual(result, QMessageBox.Ok)
        self.assertEqual(set(effects.backdrops), {self.window})
        self.assertIs(self.app.activeModalWidget(), picker)
        self.assertFalse(effects.timers)
        picker.reject()
        self.assertFalse(effects.backdrops)

    def test_dismissing_a_notice_early_cannot_answer_a_later_confirmation(self):
        effects = self.window.dialog_effects
        notice = QMessageBox(QMessageBox.Warning, "Playback", "Choose a device.", QMessageBox.Ok, self.window.player)
        notice.open()
        timer = effects.timers[notice]
        self.assertEqual(timer.interval(), 10_000)
        timer.start(60)
        QTest.mouseClick(notice.button(QMessageBox.Ok), Qt.LeftButton)
        self.assertFalse(effects.timers)
        self.assertFalse(effects.backdrops)
        for icon, buttons in [(QMessageBox.Question, QMessageBox.Yes | QMessageBox.No),
                              (QMessageBox.Warning, QMessageBox.Ok | QMessageBox.Cancel),
                              (QMessageBox.Critical, QMessageBox.Ok)]:
            prompt = QMessageBox(icon, "Check", "Continue?", buttons, self.window)
            prompt.open()
            QTest.qWait(90)
            self.assertTrue(prompt.isVisible())
            self.assertFalse(effects.timers)
            self.assertIn(self.window, effects.backdrops)
            prompt.reject()
        self.assertFalse(effects.backdrops)

    def test_notice_expiring_under_a_newer_dialog_does_not_uncover_the_library(self):
        effects = self.window.dialog_effects
        notice = QMessageBox(QMessageBox.Information, "Music library", "Saved.", QMessageBox.Ok, self.window)
        notice.open()
        panel = QDialog(self.window)
        panel.open()
        self.assertEqual(set(effects.backdrops), {self.window, notice})
        effects.timers[notice].start(30)
        QTest.qWait(120)
        self.assertFalse(notice.isVisible())
        self.assertTrue(panel.isVisible())
        self.assertEqual(set(effects.backdrops), {self.window})
        panel.reject()
        self.assertFalse(effects.backdrops)


@unittest.skipUnless(GUI_AVAILABLE, GUI_UNAVAILABLE)
class SeekSliderGuiTests(GuiTestCase):
    def setUp(self):
        self.slider = SeekSlider(Qt.Horizontal)
        self.slider.setRange(0, 1000)
        self.slider.setSingleStep(10)
        self.slider.setPageStep(100)
        self.slider.resize(600, 48)
        self.slider.show()
        self.addCleanup(self.slider.close)
        self.process_events()

    def point(self, fraction):
        return QPoint(round((self.slider.width() - 1) * fraction), self.slider.height() // 2)

    def test_tap_uses_requested_position_and_releases_once(self):
        releases = []
        self.slider.sliderReleased.connect(lambda: releases.append(self.slider.value()))
        QTest.mouseClick(self.slider, Qt.LeftButton, pos=self.point(.8))
        self.assertEqual(len(releases), 1)
        self.assertAlmostEqual(self.slider.value(), 800, delta=30)
        self.assertFalse(self.slider.isSliderDown())
        QTest.mouseClick(self.slider, Qt.LeftButton, pos=self.point(0))
        self.assertEqual(self.slider.value(), 0)
        QTest.mouseClick(self.slider, Qt.LeftButton, pos=self.point(1))
        self.assertEqual(self.slider.value(), 1000)

    def test_drag_previews_movement_and_commits_at_release(self):
        releases = []
        self.slider.sliderReleased.connect(lambda: releases.append(self.slider.value()))
        QTest.mousePress(self.slider, Qt.LeftButton, pos=self.point(.2))
        # Send an actual Qt move event with the held button: offscreen platform
        # plugins do not consistently synthesize held-button QTest.mouseMove.
        move = QMouseEvent(QEvent.MouseMove, QPointF(self.point(.7)), Qt.NoButton,
                           Qt.LeftButton, Qt.NoModifier)
        QApplication.sendEvent(self.slider, move)
        self.assertTrue(self.slider.isSliderDown())
        self.assertAlmostEqual(self.slider.value(), 700, delta=30)
        self.assertEqual(releases, [])
        QTest.mouseRelease(self.slider, Qt.LeftButton, pos=self.point(.9))
        self.assertEqual(len(releases), 1)
        self.assertAlmostEqual(releases[0], 900, delta=30)
        self.assertFalse(self.slider.isSliderDown())

    def test_home_end_arrows_and_page_keys_keep_working(self):
        self.slider.setValue(500)
        QTest.keyClick(self.slider, Qt.Key_Home)
        self.assertEqual(self.slider.value(), 0)
        QTest.keyClick(self.slider, Qt.Key_End)
        self.assertEqual(self.slider.value(), 1000)
        QTest.keyClick(self.slider, Qt.Key_Left)
        self.assertEqual(self.slider.value(), 990)
        QTest.keyClick(self.slider, Qt.Key_PageDown)
        self.assertEqual(self.slider.value(), 890)


if __name__ == "__main__":
    unittest.main()
