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

    def test_artist_taps_keep_year_genre_search_and_sort(self):
        artist = self.window.filters["Artist"]
        self.set_albums([Album("1", "Night Sky", "A & B", "2024", "Jazz"),
                         Album("2", "Night Train", "A & B", "2025", "Jazz"),
                         Album("3", "Night Music", "Ada Grey", "2025", "Jazz"),
                         Album("4", "Night Bird", "A & B", "2025", "Folk"),
                         Album("5", "Blue", "A & B", "2025", "Jazz")])
        self.window.filters["Year"].setCurrentText("2025")
        self.genre.setCurrentText("Jazz")
        self.window.search.setText("Night")
        self.window.sort.setCurrentIndex(2)
        self.assertEqual(artist.count(), 3)
        self.tap(self.open_choices(artist, arrow=True), "A && B")
        self.assertIsNone(self.app.activeModalWidget())
        self.assertEqual(artist.currentText(), "A & B")
        self.assertEqual(self.album_titles(), ["Night Train"])
        self.tap(self.open_choices(artist), "Cancel")
        self.assertEqual(artist.currentText(), "A & B")
        self.tap(self.open_choices(artist), "All artists")
        self.assertEqual(artist.currentIndex(), 0)
        self.assertEqual(self.album_titles(), ["Night Music", "Night Train"])

    def test_artist_pages_reopen_on_selection_and_survive_a_rescan(self):
        artist = self.window.filters["Artist"]
        albums = [Album(str(i), f"Record {i}", f"Artist {i:02d}") for i in range(23)]
        self.set_albums(albums)
        dialog = self.open_choices(artist)
        self.assertLessEqual(len(dialog.findChildren(test_gui.QPushButton)), 14)
        self.tap(dialog, "Next")
        self.tap(dialog, "Next")
        self.tap(dialog, "Artist 22")
        self.assertEqual(self.album_titles(), ["Record 22"])
        dialog = self.open_choices(artist)
        self.assertTrue(any(b.isVisible() and b.text() == "Artist 22" and b.isChecked()
                            for b in dialog.findChildren(test_gui.QPushButton)))
        self.tap(dialog, "Previous")
        self.set_albums(albums[1:])
        self.assertEqual(artist.currentText(), "Artist 22")
        self.tap(dialog, "Artist 11")
        self.assertEqual(self.album_titles(), ["Record 11"])
        dialog = self.open_choices(artist)
        self.set_albums(albums[12:])
        self.tap(dialog, "Artist 11")
        self.assertEqual(artist.currentText(), "All artists")
        self.assertEqual(len(self.album_titles()), 11)

    def test_artist_long_and_empty_names_fit_the_touchscreen(self):
        artist = self.window.filters["Artist"]
        long_name = "The International Orchestra " * 7 + "Live"
        self.set_albums([Album("a", "Live", long_name), Album("b", "Studio", "a-ha")])
        dialog = self.open_choices(artist)
        self.assertEqual(artist.itemText(1), "a-ha")
        target = next(b for b in dialog.findChildren(test_gui.QPushButton) if b.accessibleName() == long_name)
        self.assertLess(len(target.text()), len(long_name))
        self.tap(dialog, target.text())
        self.assertEqual(artist.currentText(), long_name)
        self.assertEqual(self.album_titles(), ["Live"])
        self.assertLessEqual(self.window.width(), 1280)
        self.set_albums([])
        self.tap(self.open_choices(artist), "All artists")
        self.assertEqual(artist.currentIndex(), 0)
        self.assertEqual(self.album_titles(), [])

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
        self.tap(self.open_choices(self.genre, arrow=True), "Classic Rock")
        self.assertIsNone(self.app.activeModalWidget())
        self.assertEqual(self.genre.currentData(), "classic rock")
        self.assertCountEqual(self.album_titles(), ["One", "Two", "Three"])
        self.window.filters["Artist"].setCurrentText("Artist A")
        self.assertCountEqual(self.album_titles(), ["One", "Three"])
        self.window.filters["Year"].setCurrentText("2025")
        self.assertEqual(self.album_titles(), ["One"])
        self.assertEqual(albums[1].genre, "  classic  ROCK\t")
        self.tap(self.open_choices(self.genre), "Cancel")
        self.assertEqual(self.genre.currentText(), "Classic Rock")
        self.tap(self.open_choices(self.genre), "All genres")
        self.assertIsNone(self.genre.currentData())
        self.assertCountEqual(self.album_titles(), ["One", "Four", "Six"])

    def test_genre_pages_use_normalized_keys_for_taps_highlights_and_rescans(self):
        albums = [Album(str(i), f"Record {i}", "Artist", genre=f"Genre {i:02d}") for i in range(10)]
        self.set_albums(albums + [Album("a", "Live", "Artist", genre="Rhythm & Blues")])
        dialog = self.open_choices(self.genre)
        self.tap(dialog, "Next")
        self.set_albums(albums[1:] + [Album("b", "Studio", "Artist", genre="RHYTHM  & Blues")])
        self.tap(dialog, "Rhythm && Blues")
        self.assertEqual(self.genre.currentText(), "RHYTHM & Blues")
        self.assertEqual(self.album_titles(), ["Studio"])
        self.set_albums(albums + [Album("c", "Encore", "Artist", genre="Rhythm & Blues")])
        dialog = self.open_choices(self.genre)
        self.assertTrue(any(b.isVisible() and b.text() == "Rhythm && Blues" and b.isChecked()
                            for b in dialog.findChildren(test_gui.QPushButton)))
        self.tap(dialog, "Previous")
        self.tap(dialog, "Genre 03")
        self.assertEqual(self.album_titles(), ["Record 3"])

    def test_untagged_library_can_open_and_clear_the_genre_picker(self):
        self.set_albums([Album("a", "Live", "Artist", genre="  ")])
        dialog = self.open_choices(self.genre)
        self.assertTrue(any(label.text() == "No genres in the library yet."
                            for label in dialog.findChildren(discroom.QLabel)))
        self.tap(dialog, "All genres")
        self.assertEqual(self.album_titles(), ["Live"])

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
