"""Check library filters, touch selection and sort order in the real Qt view."""
import unittest

import test_gui

if test_gui.GUI_AVAILABLE:
    import discroom
    from core import Album, default_config


@unittest.skipUnless(test_gui.GUI_AVAILABLE, test_gui.GUI_UNAVAILABLE)
class GenreGuiTests(test_gui.GuiTestCase):
    def setUp(self):
        self.window = discroom.MainWindow(default_config(), demo=True)
        self.addCleanup(self.window.close)
        self.genre = self.window.filters["Genre"]

    def set_albums(self, albums):
        self.window.albums = albums
        self.window.update_filters()
        self.window.render_albums()

    def album_titles(self):
        titles = []
        for index in range(self.window.grid.count()):
            tile = self.window.grid.itemAt(index).widget()
            cover = tile.findChild(discroom.Cover)
            if cover:
                titles.append(cover.album.title)
        return titles

    def open_choices(self, combo, arrow=False):
        self.window.show()
        self.process_events()
        point = combo.rect().center()
        if arrow:
            point.setX(combo.width() - 8)
        test_gui.QTest.mouseClick(combo, test_gui.Qt.LeftButton, pos=point)
        self.process_events()
        dialog = self.app.activeModalWidget()
        self.assertIsInstance(dialog, test_gui.QDialog)
        self.assertLessEqual(dialog.height(), self.window.height())
        self.assertLessEqual(dialog.width(), self.window.width())
        return dialog

    def tap(self, dialog, text):
        controls = [b for b in dialog.findChildren(test_gui.QPushButton) if b.text() == text and b.isVisible()]
        self.assertEqual(len(controls), 1, text)
        control = controls[0]
        self.assertTrue(control.isEnabled())
        self.assertGreaterEqual(control.height(), 52)
        self.assertTrue(dialog.rect().contains(control.mapTo(dialog, control.rect().bottomRight())))
        test_gui.QTest.mouseClick(control, test_gui.Qt.LeftButton)
        self.process_events()

    def test_single_taps_filter_and_sort_without_losing_year(self):
        year = self.window.filters["Year"]
        sort = self.window.sort
        self.tap(self.open_choices(year), "2025")
        self.assertIsNone(self.app.activeModalWidget())
        self.assertEqual(year.currentText(), "2025")
        self.assertEqual(self.album_titles(), ["Slow Waves", "Blue Hour"])
        self.tap(self.open_choices(sort, arrow=True), "Album A–Z")
        self.assertEqual(sort.currentText(), "Album A–Z")
        self.assertEqual(self.album_titles(), ["Blue Hour", "Slow Waves"])
        self.tap(self.open_choices(year, arrow=True), "All years")
        self.assertEqual(year.currentIndex(), 0)
        self.assertEqual(len(self.album_titles()), 6)
        self.assertEqual(self.album_titles()[0], "After Midnight")
        for label, first in [("Artist A–Z", "Small Hours"), ("Year", "Blue Hour"),
                             ("Recently added", "Small Hours")]:
            self.tap(self.open_choices(sort), label)
            self.assertEqual(sort.currentText(), label)
            self.assertEqual(self.album_titles()[0], first)
            self.assertIsNone(self.app.activeModalWidget())

    def test_cancel_and_escape_preserve_active_choices(self):
        year = self.window.filters["Year"]
        year.setCurrentText("2024")
        self.window.sort.setCurrentIndex(2)
        before = self.album_titles()
        self.tap(self.open_choices(year), "Cancel")
        test_gui.QTest.keyClick(self.open_choices(self.window.sort), test_gui.Qt.Key_Escape)
        self.process_events()
        self.assertIsNone(self.app.activeModalWidget())
        self.assertEqual(year.currentText(), "2024")
        self.assertEqual(self.window.sort.currentIndex(), 2)
        self.assertEqual(self.album_titles(), before)

    def test_year_pages_and_rescan_use_the_year_label(self):
        year = self.window.filters["Year"]
        albums = [Album(str(y), str(y), "Artist", str(y)) for y in range(1980, 2005)]
        self.set_albums(albums)
        dialog = self.open_choices(year)
        self.tap(dialog, "Next")
        self.tap(dialog, "2004")
        self.assertEqual(self.album_titles(), ["2004"])
        dialog = self.open_choices(year)
        self.tap(dialog, "Previous")
        self.set_albums(albums[1:])
        self.tap(dialog, "1990")
        self.assertEqual(self.album_titles(), ["1990"])
        dialog = self.open_choices(year)
        self.set_albums(albums[12:])
        self.tap(dialog, "1990")
        self.assertEqual(year.currentText(), "All years")
        self.assertEqual(len(self.album_titles()), len(albums[12:]))

    def test_genres_with_spaces_group_without_joining_words_or_changing_tags(self):
        albums = [Album("a", "One", "Artist A", "2025", "Classic Rock"),
                  Album("b", "Two", "Artist B", "2024", "  classic  ROCK\t"),
                  Album("c", "Three", "Artist A", "2024", "CLASSIC\tROCK"),
                  Album("d", "Four", "Artist A", "2025", "ClassicRock"),
                  Album("e", "Five", "Artist B", "2025", " \t "),
                  Album("f", "Six", "Artist A", "2025", "")]
        self.set_albums(albums)
        self.assertEqual([self.genre.itemText(i) for i in range(self.genre.count())],
                         ["All genres", "Classic Rock", "ClassicRock"])
        self.genre.setCurrentIndex(self.genre.findData("classic rock"))
        self.assertCountEqual(self.album_titles(), ["One", "Two", "Three"])
        self.window.filters["Artist"].setCurrentText("Artist A")
        self.assertCountEqual(self.album_titles(), ["One", "Three"])
        self.window.filters["Year"].setCurrentText("2025")
        self.assertEqual(self.album_titles(), ["One"])
        self.assertEqual(albums[1].genre, "  classic  ROCK\t")

    def test_rescan_keeps_selection_when_genre_spelling_changes_and_clears_removed_genre(self):
        self.set_albums([Album("a", "One", "Artist", genre="Classic Rock"),
                         Album("b", "Two", "Artist", genre="Jazz")])
        self.genre.setCurrentIndex(self.genre.findData("classic rock"))
        self.set_albums([Album("b", "Two", "Artist", genre="Jazz"),
                         Album("c", "Three", "Artist", genre="CLASSIC  ROCK")])
        self.assertEqual(self.genre.currentData(), "classic rock")
        self.assertEqual(self.genre.currentText(), "CLASSIC ROCK")
        self.assertEqual(self.album_titles(), ["Three"])
        self.set_albums([Album("b", "Two", "Artist", genre="Jazz")])
        self.assertEqual(self.genre.currentText(), "All genres")
        self.assertEqual(self.album_titles(), ["Two"])


if __name__ == "__main__":
    unittest.main()
