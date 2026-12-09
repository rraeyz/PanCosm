"""PHO-23: the nearby-eclipsing-binary check run on a synthetic field, its stars numbered in the table and marked on
the image (cleared apart from not cleared)."""

import numpy as np
import pytest
from astropy.io import fits
from PySide6.QtWidgets import QGraphicsEllipseItem

from astrowb.settings import Settings


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def _night(tmp_path):
    """A target, a comparison, a neighbour 3 mag fainter dimming by 30 % mid-night and a quiet one; Gaia as given."""
    rng = np.random.default_rng(4)
    yy, xx = np.mgrid[:120, :160]
    stars = [(40, 60, 4e5), (100, 60, 4e5), (60, 30, 3e4), (60, 90, 3e4)]  # T, C, eclipsing, quiet
    paths = []
    for i in range(30):
        img = 200.0 + sum(
            f
            * (0.7 if k == 2 and 12 <= i < 18 else 1.0)
            * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 4.5)
            / (4.5 * np.pi)
            for k, (x, y, f) in enumerate(stars)
        )
        p = tmp_path / f"f{i:02d}.fits"
        h = fits.Header({"DATE-OBS": f"2026-01-01T00:{i:02d}:00", "EXPTIME": 30.0})
        fits.PrimaryHDU(rng.poisson(img).astype(np.float32), h).writeto(p)
        paths.append(str(p))
    field = {"scale": 2.0, "stars": {"x": [s[0] for s in stars], "y": [s[1] for s in stars],
                                     "gmag": [10.0, 10.0, 12.8, 12.8]}}  # fmt: skip
    return paths, field


def _circles(viewer, name):
    return sorted(
        (round(i.rect().center().x() - 0.5), i.toolTip()) for i in viewer._overlays.get(name, [])
        if isinstance(i, QGraphicsEllipseItem)
    )  # fmt: skip


def test_neb_stars_are_numbered_and_marked_on_the_image(window, tmp_path):
    from astrowb.engine.steps import execute
    from astrowb.ui import photometry_neb

    class Ctx:
        def progress(self, *a):
            pass

        def check(self):
            pass

    paths, field = _night(tmp_path)
    inputs = {"images": paths, "target_xy": [40, 60], "comps_xy": [[100, 60]], "field": field}
    params = {"depth_ppt": 5.0, "radius_arcsec": 100.0, "r_ap": 5.0, "r_in": 8.0, "r_out": 12.0}
    rows = execute("photometry.neb_check", inputs, params, Ctx())["neb"]
    window.show_workspace("photometry")
    page = window.photometry_page
    page.viewer.set_image(np.ones((120, 160), np.float32))
    photometry_neb.show(page, rows, 5.0)
    number = {(round(r["x"]), round(r["y"])): str(k) for k, r in enumerate(rows, 1)}
    assert set(number) == {(60, 30), (60, 90)}  # the comparison cannot make the depth: not checked
    assert _circles(page.viewer, "neb_open") == [(60, number[(60, 30)])]  # the eclipsing one: not cleared
    assert _circles(page.viewer, "neb_cleared") == [(60, number[(60, 90)])]
    table = page.neb_dialog.findChild(photometry_neb.DataTable).table
    assert table.horizontalHeaderItem(0).text() == "#" and table.rowCount() == 2
    photometry_neb.show(page, [], 5.0)  # a check with no star: the marks go
    assert not _circles(page.viewer, "neb_open") and not _circles(page.viewer, "neb_cleared")
