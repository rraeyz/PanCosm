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
    qtbot.waitUntil(lambda: new in page.open_paths(), timeout=5000)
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
    qtbot.waitUntil(lambda: new in page.open_paths(), timeout=5000)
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
