"""PLN-6, PLN-10: the exposure to 60 % of the linearity limit and one frame's precision against the CCD equation
written out here; the Planning inspector's finder chart is a DSS chart centred on the chosen target."""

import math

import numpy as np
import pytest

from astrowb.planning.exposure import photometry_exposure
from astrowb.settings import Settings


def test_exposure_and_precision_follow_the_ccd_equation():
    mag, zp, limit, fwhm, sky, rn, dark, r = 11.0, 21.0, 40000.0, 4.0, 3.0, 9.0, 0.2, 6.0
    d, x, h = 0.3, 1.3, 1000.0
    out = photometry_exposure(mag, zp, limit, fwhm, d, x, h, sky, rn, dark, r)
    s = 10 ** (-0.4 * (mag - zp))  # e-/s
    peak = s * 4 * math.log(2) / (math.pi * fwhm**2) + sky + dark  # Gaussian peak pixel, e-/s
    t = 0.6 * limit / peak
    n = math.pi * r**2
    snr = s * t / math.sqrt(s * t + n * (sky + dark) * t + n * rn**2)  # Howell 2006 eq. 4.4
    scint = math.sqrt(10e-6 * 1.5**2 * d ** (-4 / 3) / t * x**3 * math.exp(-2 * h / 8000))  # Osborn et al. 2015
    assert out["seconds"] == pytest.approx(t, rel=1e-12)
    assert out["snr"] == pytest.approx(snr, rel=1e-12)
    assert out["scintillation"] == pytest.approx(scint, rel=1e-12)
    assert out["precision"] == pytest.approx(math.hypot(1 / snr, scint), rel=1e-12)


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_precision_dialog_reads_the_profile(window):
    from astrowb.core import profiles

    profiles.update(window.settings, "camera", gain=1.5, linearity=30000.0, read_noise=8.0)
    profiles.update(window.settings, "optics", aperture=250.0)
    win = window.open_area("plan")
    page = window.plan_page
    page.add_target({"name": "T", "ra": 31.04, "dec": 46.688, "source": "typed"})
    page.table.setCurrentCell(0, 0)
    win.target_inspector.precision_button.click()
    dlg = page.precision
    assert dlg.fields["limit"].value() == pytest.approx(45000.0)  # 30000 ADU x 1.5 e-/ADU
    assert dlg.fields["diameter_mm"].value() == 250.0
    out = dlg.update()
    assert out["seconds"] > 0 and "60 %" in dlg.result.text()
    dlg.close()


def test_finder_chart_of_the_chosen_target(window, tmp_path, monkeypatch):
    from astropy.wcs import WCS

    from astrowb import overlays

    asked = []

    def dss(ra, dec, fov):  # a synthetic survey cut-out centred where it is asked
        asked.append((ra, dec))
        w = WCS(naxis=2)
        w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
        w.wcs.crval = [ra, dec]
        w.wcs.crpix = [50.5, 50.5]
        w.wcs.cdelt = [-fov / 100, fov / 100]
        return np.random.default_rng(1).normal(100, 5, (100, 100)), w

    def offline(*_a, **_k):
        raise OSError("offline")

    monkeypatch.setattr(overlays, "dss_image", dss)
    monkeypatch.setattr(overlays, "query_catalogue", offline)
    shown = []
    monkeypatch.setattr(window, "show_picture", lambda path: shown.append(path))

    class Ctx:
        def progress(self, *a):
            pass

    def run_here(step_id, inputs, params=None, on_done=None):  # in this process, where DSS is faked
        from astrowb.engine.steps import execute

        on_done(execute(step_id, inputs, params or {}, Ctx()))

    monkeypatch.setattr(window, "run_step", run_here)
    window.open_area("plan")
    page = window.plan_page
    page.add_target({"name": "T", "ra": 31.04, "dec": 46.688, "source": "typed"})
    page.table.setCurrentCell(0, 0)
    from astrowb.ui.plan_target_tools import finder_chart

    out = tmp_path / "chart.png"
    finder_chart(window, page, output=str(out))
    assert asked == [(pytest.approx(31.04), pytest.approx(46.688))]  # the target is the chart's centre
    assert shown == [str(out)] and out.stat().st_size > 0
