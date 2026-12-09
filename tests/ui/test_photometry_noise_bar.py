"""PHO-34: the Inspector's noise bar carries the scintillation, with the profile site's coefficient."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb.settings import Settings


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def _share(rows):
    part = next(p for p in rows["Noise from"].split(", ") if p.startswith("scintillation"))
    return float(part.split()[1])


def test_the_noise_bar_has_scintillation_scaled_by_the_site(window, tmp_path):
    from astrowb.core import profiles
    from astrowb.ui import automatic

    page = window.photometry_page
    window.show_workspace("photometry")
    win = window.area_windows["photometry"]
    yy, xx = np.mgrid[0:100, 0:120]
    data = 100 + 500 * np.exp(-((xx - 50.3) ** 2 + (yy - 40.6) ** 2) / (2 * 1.7**2))  # faint: both terms show
    header = fits.Header({"EXPTIME": 5.0, "APTDIA": 200.0, "AIRMASS": 1.5, "SITELAT": 36.8, "SITELONG": 30.3,
                          "SITEELEV": 100.0})  # fmt: skip
    path = tmp_path / "x.fits"
    fits.PrimaryHDU(data.astype(np.float32), header).writeto(path)
    page.viewer.set_image(data.astype(np.float32))
    page.images, page.shown = [str(path)], 0
    page.viewer.clicked.emit(50.0, 41.0)
    rows = {name: value for name, value, *_ in win.docks["inspector"].widget().rows}
    median = _share(rows)
    assert 0 < median < 100
    profiles.update(automatic._settings(None), "site", scintillation_c_y=6.0)  # four times the median 1.5
    page.viewer.clicked.emit(50.0, 41.0)
    rows = {name: value for name, value, *_ in win.docks["inspector"].widget().rows}
    assert _share(rows) > median
