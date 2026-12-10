"""UI-16.10: the file strip's thumbnails-or-list switch and "Follow a folder"."""

import numpy as np
from astropy.io import fits
from PySide6.QtWidgets import QListView

from astrowb.settings import Settings
from astrowb.ui.main_window import MainWindow


def _fits(path):
    fits.PrimaryHDU(np.random.default_rng(1).random((20, 20)).astype("float32")).writeto(path)
    return str(path)


def _page(qtbot, tmp_path):
    win = MainWindow(Settings(tmp_path / "cfg"))
    qtbot.addWidget(win)
    return win, win.image_page


def test_switch_keeps_the_selection(qtbot, tmp_path):
    win, page = _page(qtbot, tmp_path)
    page.add_open([_fits(tmp_path / f"f{i}.fits") for i in range(3)])
    page.open_list.setCurrentRow(1)
    page.thumbs_button.setChecked(True)
    assert page.open_list.viewMode() == QListView.IconMode and page.open_list.currentRow() == 1
    page.thumbs_button.setChecked(False)
    assert page.open_list.viewMode() == QListView.ListMode and page.open_list.currentRow() == 1
    win.engine.shutdown()


def test_followed_folder_adds_new_files(qtbot, tmp_path, monkeypatch):
    win, page = _page(qtbot, tmp_path)
    watched = tmp_path / "night"
    watched.mkdir()
    old = _fits(watched / "old.fits")
    page.follower.start(watched)
    new = _fits(watched / "new.fits")
    qtbot.waitUntil(lambda: new in page.open_paths(), timeout=20000)  # a busy CI runner polls the folder slowly
    assert old not in page.open_paths()
    page.follower.stop()
    win.engine.shutdown()


def test_followed_folder_is_scanned_without_change_signals(qtbot, tmp_path):
    win, page = _page(qtbot, tmp_path)
    watched = tmp_path / "net"
    watched.mkdir()
    page.follower.start(watched)
    page.follower.watcher.blockSignals(True)  # a network folder sends none
    new = _fits(watched / "new.fits")
    qtbot.waitUntil(lambda: new in page.open_paths(), timeout=20000)  # a busy CI runner polls the folder slowly
    page.follower.stop()
    assert not page.follower.poll.isActive()
    win.engine.shutdown()


def test_a_file_still_being_written_is_taken_once_whole(qtbot, tmp_path):
    win, page = _page(qtbot, tmp_path)
    watched = tmp_path / "cam"
    watched.mkdir()
    got = []
    page.follower.on_new = got.extend
    page.follower.start(watched)
    src = _fits(tmp_path / "w.fits")
    data = open(src, "rb").read()
    (watched / "w.fits").write_bytes(data[: len(data) // 2])
    page.follower.scan()
    assert got == []  # half the data: not taken, not marked seen
    (watched / "w.fits").write_bytes(data)
    page.follower.scan()
    assert got == [str(watched / "w.fits")]
    page.follower.stop()
    win.engine.shutdown()


def test_a_table_file_opens_in_the_table_tab(qtbot, tmp_path):
    from astropy.table import Table

    win, page = _page(qtbot, tmp_path)
    fits.BinTableHDU(Table({"t": [1.0, 2.0, 3.0], "mag": [10.1, 10.2, 10.3]})).writeto(tmp_path / "t.fits")
    Table({"a": [1, 2]}).write(tmp_path / "a.ecsv")
    assert win.open_fits(tmp_path / "t.fits", ask=True)
    image_win = win.area_windows["image"]
    assert image_win.file_table.model.table.colnames == ["t", "mag"]
    assert win.open_fits(tmp_path / "a.ecsv", ask=True)
    assert len(image_win.file_table.model.table) == 2
    win.engine.shutdown()


def test_an_unreadable_file_is_said_in_words(qtbot, tmp_path, monkeypatch):
    from astrowb.ui import file_actions

    win, page = _page(qtbot, tmp_path)
    said = []
    monkeypatch.setattr(file_actions.QMessageBox, "warning", lambda *a: said.append(a[2]))
    (tmp_path / "bad.fits").write_bytes(b"not a picture at all\n")
    assert not win.open_fits(tmp_path / "bad.fits", ask=True)
    assert said[0].endswith("the file bad.fits (21 bytes) cannot be read: it holds text")
    win.engine.shutdown()


def test_a_night_of_500_files_lists_quickly(qtbot, tmp_path):
    """IMG-1 Accept: 500 files list in < 2 s (the thumbnails follow one by one)."""
    import time

    win, page = _page(qtbot, tmp_path)
    data = np.zeros((16, 16), np.float32)
    paths = []
    for i in range(500):
        fits.PrimaryHDU(data).writeto(tmp_path / f"f{i:03d}.fits")
        paths.append(str(tmp_path / f"f{i:03d}.fits"))
    start = time.perf_counter()
    assert win.open_many(paths)
    took = time.perf_counter() - start
    assert page.open_list.count() == 500 and took < 2.0, took
    win.engine.shutdown()
