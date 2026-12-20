"""Touchscreen regressions for the on-screen keyboards and music drive settings."""
import copy
import unittest
from unittest.mock import patch

import test_gui as qt


@unittest.skipUnless(qt.GUI_AVAILABLE, qt.GUI_UNAVAILABLE)
class SettingsGuiTests(qt.GuiTestCase):
    def setUp(self):
        # Exercise the real dialogs while keeping demo tests away from hardware
        # and the user's settings, even if a later change misses a demo guard.
        for target in ("discroom.save_config", "player.save_config", "discroom.require_storage",
                       "player.require_storage", "discroom.read_disc", "discroom.drive_has_disc",
                       "discroom.request_power", "discroom.run_checked", "discroom.discover_outputs"):
            guard = patch(target, side_effect=AssertionError(f"GUI test attempted {target}"))
            guard.start()
            self.addCleanup(guard.stop)
        self.window = qt.discroom.MainWindow(qt.default_config(), demo=True)
        self.addCleanup(self.close_window)
        self.window.resize(1280, 720)
        self.window.show()
        self.process_events()

    def close_window(self):
        for dialog in reversed(self.window.findChildren(qt.QDialog)):
            dialog.reject()
        self.window.close()
        self.process_events()
        self.assertFalse(self.window.player.control.isRunning())

    def button(self, widget, text):
        return next(control for control in widget.findChildren(qt.QPushButton)
                    if control.text() == text and control.isVisibleTo(widget))

    def click(self, widget):
        qt.QTest.mouseClick(widget, qt.Qt.LeftButton)
        self.process_events()

    def touch_type(self, editor, text):
        for character in text:
            self.click(self.button(editor, "Space" if character == " " else character))

    def mount_field(self, settings):
        return next(field for field in settings.findChildren(qt.discroom.QLineEdit)
                    if field.accessibleName() == "Music drive mount folder"
                    and field.isVisibleTo(settings))

    def drive_modal(self, launch, interact):
        seen = []
        errors = []
        watchdog = qt.QTimer(self.window)
        watchdog.setSingleShot(True)

        def dismiss():
            for dialog in reversed(self.window.findChildren(qt.QDialog)):
                if dialog.isVisible():
                    dialog.reject()

        def interact_with_modal():
            dialog = qt.QApplication.activeModalWidget()
            try:
                self.assertIsInstance(dialog, qt.QDialog)
                seen.append(dialog)
                # Allow initial focus and Settings' queued demo audio setup.
                self.process_events()
                interact(dialog)
            except BaseException as exc:
                # Exceptions must not escape Qt callbacks and abort the runner.
                errors.append(exc)
            finally:
                if isinstance(dialog, qt.QDialog) and dialog.isVisible():
                    dialog.reject()

        watchdog.timeout.connect(dismiss)
        watchdog.start(5000)
        qt.QTimer.singleShot(0, interact_with_modal)
        try:
            launch()
        finally:
            watchdog.stop()
        if errors:
            raise errors[0]
        self.assertEqual(len(seen), 1)
        return seen[0]

    def open_keyboard(self, settings, interact):
        editor = self.drive_modal(lambda: self.click(self.button(settings, "Keyboard")), interact)
        self.assertIsInstance(editor, qt.discroom.MountFolderDialog)
        return editor

    def test_update_result_icons_follow_checks_and_clear_on_failure_or_url_edit(self):
        def check_results(dialog):
            icon = dialog.findChild(qt.discroom.QLabel, "updateIndicator")
            status = dialog.findChild(qt.discroom.QLabel, "updateStatus")
            check = self.button(dialog, "Check for updates")
            self.assertFalse(icon.isVisible())
            for available, symbol, colour, message in (
                    (False, "✔", "#77dda2", "Your app is up to date."),
                    (True, "✖", "#ff7373", "v1.2.3 is available. Press Update app to install it.")):
                self.click(check)
                self.assertFalse(check.isEnabled())
                self.assertFalse(icon.isVisible())
                work.call_args.args[1]({"available": available, "tag": "v1.2.3"})
                self.process_events()
                self.assertTrue(check.isEnabled())
                self.assertTrue(icon.isVisible())
                self.assertEqual(icon.text(), symbol)
                self.assertEqual(icon.palette().color(icon.foregroundRole()).name(), colour)
                self.assertLess(icon.geometry().right(), status.geometry().left())
                self.assertEqual(status.text(), message)

            self.click(check)
            work.call_args.args[2]("Network unavailable")
            self.assertFalse(icon.isVisible())
            self.assertEqual(status.text(), "Network unavailable")
            self.click(self.button(dialog, "Update app"))
            work.call_args.args[1]({"available": False})
            self.assertTrue(icon.isVisible())
            self.assertEqual(icon.text(), "✔")
            qt.QTest.keyClicks(dialog.findChild(qt.discroom.QLineEdit), "x")
            self.assertFalse(icon.isVisible())
            self.assertIn("Check for a release", status.text())

        with patch("discroom.UpdateStore") as store, patch.object(self.window, "work") as work, \
                patch.object(self.window, "demo", False):
            store.return_value.config.return_value = {"repository": "/test/repo"}
            self.drive_modal(self.window.software_updates, check_results)
            store.return_value.install.assert_not_called()

    def test_touch_keys_replace_selected_path_and_fit_touchscreen(self):
        editor = qt.discroom.MountFolderDialog("/media/old-drive", self.window)

        def edit(dialog):
            self.assertIs(qt.QApplication.focusWidget(), dialog.field)
            self.assertEqual(dialog.field.selectedText(), "/media/old-drive")
            self.touch_type(dialog, "/mnt/discroom-music")
            self.assertEqual(dialog.field.text(), "/mnt/discroom-music")
            self.assertLessEqual(dialog.width(), 1280)
            self.assertLessEqual(dialog.height(), 720)
            self.assertLessEqual(dialog.minimumSizeHint().width(), 1280)
            self.assertLessEqual(dialog.minimumSizeHint().height(), 720)
            for control in [dialog.field, *dialog.findChildren(qt.QPushButton)]:
                with self.subTest(control=control.accessibleName() or control.text()):
                    self.assertTrue(control.isVisible())
                    top = control.mapTo(dialog, control.rect().topLeft())
                    bottom = control.mapTo(dialog, control.rect().bottomRight())
                    self.assertGreaterEqual(top.x(), 0)
                    self.assertGreaterEqual(top.y(), 0)
                    self.assertLess(bottom.x(), dialog.width())
                    self.assertLess(bottom.y(), dialog.height())
                    self.assertGreaterEqual(control.height(), 52)
                    self.assertGreaterEqual(control.width(), 44)
            self.click(self.button(dialog, "Use folder"))

        self.drive_modal(editor.exec_, edit)
        self.assertEqual(editor.result(), qt.QDialog.Accepted)

    def test_search_shift_capitalises_one_letter_and_can_be_cancelled(self):
        self.window.show_keyboard()
        self.process_events()
        keyboard = self.window.keyboard
        shift = self.button(keyboard, "Shift")
        self.click(shift)
        self.touch_type(keyboard, "1. 'Ab")
        self.click(shift)
        self.click(shift)
        self.touch_type(keyboard, "c")
        self.assertEqual(self.window.search.text(), "1. 'Abc")

    def test_clear_shift_spaces_underscore_backspace_and_reopen(self):
        editor = qt.discroom.MountFolderDialog("/media/old-drive", self.window)

        def edit(dialog):
            self.click(self.button(dialog, "Clear"))
            self.assertEqual(dialog.field.text(), "")
            self.assertIs(qt.QApplication.focusWidget(), dialog.field)
            self.touch_type(dialog, "/media/")
            self.click(self.button(dialog, "Shift"))
            self.touch_type(dialog, "Disc's room_2")
            self.click(self.button(dialog, "Backspace"))
            self.touch_type(dialog, "1")
            self.assertEqual(dialog.field.text(), "/media/Disc's room_1")
            self.click(self.button(dialog, "Hide keyboard"))
            self.assertFalse(dialog.keyboard.isVisible())
            self.assertIs(qt.QApplication.focusWidget(), dialog.field)
            self.click(dialog.field)
            self.assertTrue(dialog.keyboard.isVisible())
            dialog.field.setCursorPosition(len(dialog.field.text()))
            self.touch_type(dialog, "/music")
            self.assertEqual(dialog.field.text(), "/media/Disc's room_1/music")
            self.click(self.button(dialog, "Use folder"))

        self.drive_modal(editor.exec_, edit)
        self.assertEqual(editor.result(), qt.QDialog.Accepted)

    def test_physical_return_accepts_path_without_inserting_a_key(self):
        editor = qt.discroom.MountFolderDialog("/media/old-drive", self.window)

        def edit(dialog):
            qt.QTest.keyClicks(dialog.field, "/mnt/discroom-music")
            qt.QTest.keyClick(dialog.field, qt.Qt.Key_Return)
            self.process_events()
            self.assertEqual(dialog.result(), qt.QDialog.Accepted)
            self.assertEqual(dialog.field.text(), "/mnt/discroom-music")

        self.drive_modal(editor.exec_, edit)

    def test_cancel_keyboard_preserves_unsaved_settings_draft(self):
        original = copy.deepcopy(self.window.config)

        def edit_settings(settings):
            mount = self.mount_field(settings)
            mount.setText("/media/current draft")

            def cancel(editor):
                self.assertEqual(editor.field.text(), "/media/current draft")
                self.touch_type(editor, "/mnt/discroom-music")
                self.click(self.button(editor, "Cancel"))

            self.open_keyboard(settings, cancel)
            self.assertEqual(mount.text(), "/media/current draft")
            self.assertEqual(self.window.config, original)
            self.click(self.button(settings, "Cancel"))

        self.drive_modal(self.window.settings, edit_settings)
        self.assertEqual(self.window.config, original)

    def test_use_folder_then_cancel_settings_does_not_apply_changes(self):
        original = copy.deepcopy(self.window.config)

        def edit_settings(settings):
            def accept(editor):
                self.touch_type(editor, "/mnt/discroom-music")
                self.click(self.button(editor, "Use folder"))

            self.open_keyboard(settings, accept)
            self.assertEqual(self.mount_field(settings).text(), "/mnt/discroom-music")
            self.assertEqual(self.window.config, original)
            self.click(self.button(settings, "Cancel"))

        self.drive_modal(self.window.settings, edit_settings)
        self.assertEqual(self.window.config, original)

    def test_settings_save_applies_typed_mount_and_library(self):
        original = copy.deepcopy(self.window.config)

        def edit_settings(settings):
            def accept(editor):
                self.touch_type(editor, "/mnt/discroom-music")
                self.click(self.button(editor, "Use folder"))

            self.open_keyboard(settings, accept)
            self.assertEqual(self.mount_field(settings).text(), "/mnt/discroom-music")
            self.assertEqual(self.window.config, original)
            self.assertLessEqual(settings.width(), 1280)
            self.assertLessEqual(settings.height(), 720)
            save = self.button(settings, "Save")
            bottom = save.mapTo(settings, save.rect().bottomRight())
            self.assertLess(bottom.y(), settings.height())
            self.click(save)
            self.assertEqual(settings.result(), qt.QDialog.Accepted)

        with patch.object(qt.discroom.QMessageBox, "warning") as warning:
            self.drive_modal(self.window.settings, edit_settings)
            warning.assert_not_called()
        self.assertEqual(self.window.config["mount"], "/mnt/discroom-music")
        self.assertEqual(self.window.config["library"], "/mnt/discroom-music/DiscRoom/Music")


if __name__ == "__main__":
    unittest.main()
