"""CAL-1: "Leave out" / "Change type" on the Calibration frame table are session edits the run follows."""

from dataclasses import asdict
from pathlib import Path

import numpy as np
from astropy.io import fits

from astrowb.calibration.frames import scan
from astrowb.ui.calibrate_edits import change_kind, leave_out, used
from astrowb.ui.calibrate_page import CalibratePage


def _scanned(folder):
    return [asdict(f) for f in scan(folder)[0]]


def test_leave_out_and_change_type_reach_the_run_and_survive_a_rescan(qtbot, tmp_path):
    for name, kind in (("b0", "BIAS"), ("b1", "BIAS"), ("l0", "LIGHT"), ("l1", "LIGHT")):
        header = fits.Header({"IMAGETYP": kind, "EXPTIME": 10.0})
        fits.PrimaryHDU(np.full((8, 8), 500, np.float32), header).writeto(tmp_path / f"{name}.fits")
    page = CalibratePage()
    qtbot.addWidget(page)
    page.output.setText(str(tmp_path / "cal"))
    page.show_frames(_scanned(tmp_path), [])
    names = [Path(f["path"]).name for f in page.frames]
    l0, b1 = names.index("l0.fits"), names.index("b1.fits")
    sent = []
    page.run_requested.connect(lambda frames, *_: sent.append({Path(f["path"]).name: f["kind"] for f in frames}))

    leave_out(page, [l0])
    change_kind(page, [b1], "dark")
    assert page.table.rowCount() == 4 and "left out" in page.table.item(l0, 1).text()  # the row stays, noted
    page._run()
    assert sent[-1] == {"b0.fits": "bias", "b1.fits": "dark", "l1.fits": "light"}

    page.show_frames(_scanned(tmp_path), [])  # a rescan keeps the edits for the same files
    page._run()
    assert sent[-1] == {"b0.fits": "bias", "b1.fits": "dark", "l1.fits": "light"}

    leave_out(page, [l0], out=False)  # Use again
    assert "left out" not in page.table.item(l0, 1).text()
    page._run()
    assert sent[-1]["l0.fits"] == "light" and len(sent[-1]) == 4
    page.undo_stack.undo()  # the Edit menu's undo takes "Use again" back
    assert len(used(page)) == 3


def test_the_right_click_menu_offers_the_edits(qtbot, tmp_path):
    page = CalibratePage()
    qtbot.addWidget(page)
    fits.PrimaryHDU(np.zeros((8, 8), np.float32), fits.Header({"IMAGETYP": "LIGHT"})).writeto(tmp_path / "l.fits")
    page.show_frames(_scanned(tmp_path), [])
    page.table.selectRow(0)
    page.table.customContextMenuRequested.emit(page.table.visualItemRect(page.table.item(0, 0)).center())
    texts = [a.text() for a in page.frame_menu.actions()]
    assert texts[:3] == ["Leave out", "Use again", "Change type"] and "Copy" in texts
    assert all(a.toolTip() for a in page.frame_menu.actions()[:3])
