"""PER-17: many stars searched in one go."""

import numpy as np
import pytest

from astrowb.timeseries import batch


def test_many_stars():
    rng = np.random.default_rng(0)
    curves, truth = [], []
    for i in range(20):
        t = np.sort(rng.uniform(0, 30, 300))
        p = rng.uniform(0.3, 5)
        y = 0.1 * np.sin(2 * np.pi * t / p) + rng.normal(0, 0.02, t.size)
        curves.append((f"star{i}", t, y, None))
        truth.append(p)
    curves.append(("flat", np.sort(rng.uniform(0, 30, 300)), rng.normal(0, 0.02, 300), None))
    rows = batch.search_all(curves, p_min=0.2, p_max=10)
    assert [r["name"] for r in rows][:2] == ["star0", "star1"]
    for r, p in zip(rows[:-1], truth, strict=True):
        assert abs(1 / r["period"] - 1 / p) < 1e-3 and r["fap"] < 1e-10  # 1e-3 c/d: about 3 σ_f here
    assert rows[-1]["fap"] > 1e-3


def _folder(tmp_path):
    """5 stars in the formats Load reads (CSV with and without errors, whitespace text, a light-curve file), one
    unreadable file and one that is not a light curve."""
    from astrowb.photometry import lcfile

    rng = np.random.default_rng(1)
    truth = {"a_star": 0.37, "b_star": 0.81, "c_star": 1.6, "d_star": 2.9, "e_star": 4.3}
    for k, (name, p) in enumerate(truth.items()):
        t = np.sort(rng.uniform(0, 30, 300))
        y = 1 + 0.1 * np.sin(2 * np.pi * t / p) + rng.normal(0, 0.02, t.size)
        if k == 4:
            lcfile.write({"time": t.tolist(), "rel_flux": y.tolist()}, tmp_path / f"{name}.lc.ecsv")
        elif k == 3:
            np.savetxt(tmp_path / f"{name}.txt", np.c_[t, y])
        elif k == 2:
            np.savetxt(tmp_path / f"{name}.csv", np.c_[t, y, np.full_like(t, 0.02)], delimiter=",",
                       header="time,flux,err", comments="")  # fmt: skip
        else:
            np.savetxt(tmp_path / f"{name}.csv", np.c_[t, y], delimiter=",", header="time,flux", comments="")
    (tmp_path / "broken.csv").write_text("hello\nworld\n")
    (tmp_path / "notes.md").write_text("not a light curve")
    return truth


def test_folder_reads_every_star_and_lists_the_unreadable(tmp_path):
    from astrowb.timeseries.curve_files import TOO_FEW, read_folder

    truth = _folder(tmp_path)
    curves, skipped = read_folder(tmp_path)
    assert [c[0] for c in curves] == list(truth)
    assert skipped == [("broken.csv", TOO_FEW)]
    assert curves[2][3] is not None and curves[0][3] is None  # the third column read as the errors


def test_many_stars_tab_rows_and_thumbnails(qtbot, tmp_path):
    pytest.importorskip("PySide6")
    from PySide6.QtCore import Qt

    from astrowb.ui.lightcurve_page import LightCurvePage
    from astrowb.ui.period_many import THUMB

    truth = _folder(tmp_path)
    page = LightCurvePage()
    qtbot.addWidget(page)
    tab = page.many_stars
    tab.load_folder(str(tmp_path))
    qtbot.waitUntil(lambda: len(tab.rows) == 5, timeout=60000)
    assert "broken.csv" in tab.status.text()
    table = tab.table.table
    for row in range(table.rowCount()):
        i = tab.table.key(row)
        assert abs(tab.rows[i]["period"] / truth[tab.rows[i]["name"]] - 1) < 0.01
        pix = table.item(row, 1).data(Qt.DecorationRole)
        assert pix is not None and (pix.width(), pix.height()) == THUMB
    tab.open_star(0)
    assert page.currentWidget() is page.period_page and len(page.period_page.time) == 300
