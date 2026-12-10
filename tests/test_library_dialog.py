"""CAL-7: the Library dialog lists the library's masters with their age, compares two flats (a moved dust mote),
retires and deletes."""

from datetime import datetime
from pathlib import Path

import numpy as np
from astropy.io import fits
from PySide6.QtCore import QItemSelectionModel

from astrowb.calibration.library import Library

SHAPE = (200, 260)


def flat(x, y):
    yy, xx = np.indices(SHAPE)
    return (30000 * (1 - 0.04 * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * 6.0**2)))).astype(np.float32)


def library(tmp_path):
    lib = Library(tmp_path / "lib")
    for name, kind, date, data in (
        ("master_bias_00.fits", "Bias", "2026-10-01T18:00:00", np.full(SHAPE, 300, np.float32)),
        ("master_flat_01.fits", "Flat", "2026-11-01T17:00:00", flat(100, 120)),
        ("master_flat_02.fits", "Flat", "2026-11-20T17:00:00", flat(160, 80)),
    ):
        p = tmp_path / "in" / name
        p.parent.mkdir(exist_ok=True)
        fits.PrimaryHDU(data, fits.Header({"IMAGETYP": kind, "DATE-OBS": date, "FILTER": "V"})).writeto(p)
        lib.add(p)
    return tmp_path / "lib"


def select(d, rows):
    sel = d.table.view.selectionModel()
    sel.clearSelection()
    for r in rows:
        sel.select(d.table.model.index(r, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)


def test_the_table_lists_the_masters_with_their_ages(tmp_path, qapp):
    from astrowb.ui.library_dialog import LibraryDialog

    d = LibraryDialog(folder=library(tmp_path))
    t = d.table.model.table
    assert list(t[d.names[0]]) == ["bias", "flat", "flat"] and d.note.text() == ""
    age = (datetime.now() - datetime(2026, 10, 1, 18)).total_seconds() / 86400
    assert abs(t[d.names[7]][0] - age) < 0.01
    assert t[d.names[8]][0] == ("yes" if age <= 90 else "no") and t[d.names[8]][2] == "no"  # flats over 7 days
    select(d, [0, 1])
    assert not d.compare_button.isEnabled()  # a bias and a flat


def test_two_flats_compared_show_the_moved_dust(tmp_path, qapp, qtbot):
    from astrowb.ui.library_dialog import LibraryDialog

    d = LibraryDialog(folder=library(tmp_path))
    select(d, [1, 2])
    assert d.compare_button.isEnabled()
    d.compare()
    qtbot.waitUntil(lambda: d.stats.text() != "", timeout=20000)
    assert d.comparison["ratio"].shape == SHAPE and d.viewer.data.shape == SHAPE
    assert len(d.comparison["moved_dust"]) == 2 and "2 dust shadows moved" in d.stats.text()
    assert "median" in d.stats.text()


def test_retire_and_delete(tmp_path, qapp, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from astrowb.ui.library_dialog import LibraryDialog

    d = LibraryDialog(folder=library(tmp_path))
    select(d, [0])
    d.retire()
    assert d.table.model.table[d.names[9]][0] == "yes" and Library(tmp_path / "lib").entries[0]["retired"]
    path = Path(d.entries[1]["path"])
    asked = []
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: asked.append(a[2]) or QMessageBox.No))
    select(d, [1])
    d.delete()
    assert path.exists() and len(d.entries) == 3 and path.name in asked[0]
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.Yes))
    d.delete()
    assert not path.exists() and len(d.table.model.table) == 2
    assert all(e["path"] != str(path) for e in Library(tmp_path / "lib").entries)


def test_a_missing_library_shows_an_empty_table_with_a_note(tmp_path, qapp):
    from astrowb.ui.library_dialog import LibraryDialog

    d = LibraryDialog(folder=tmp_path / "none")
    assert len(d.table.model.table) == 0 and "none" in d.note.text() and not (tmp_path / "none").exists()
