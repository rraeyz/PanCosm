"""PER-13: a survey file with several bands loaded onto the Period search page and searched jointly (multiband)."""

import numpy as np
import pytest

from astrowb.settings import Settings
from astrowb.timeseries import surveys

P = 0.5667  # an RRab-like period


def _csv(bands=(("zg", 15.0, 0.8, 140), ("zr", 14.6, 0.5, 160)), seed=3):
    """A ZTF-like CSV of sparse saw-tooth RR Lyrae-like magnitudes, each band with its own mean and amplitude, on
    its own nights, one point a night, over two seasons."""
    rng = np.random.default_rng(seed)
    lines = ["oid,hjd,mag,magerr,catflags,filtercode"]
    for name, mean, amp, n in bands:
        t = 2459000.0 + np.sort(rng.choice(np.arange(600), n, replace=False) + rng.uniform(0.6, 0.9, n))
        mag = mean - amp * (1 - (t / P) % 1) + rng.normal(0, 0.01, n)  # a fast rise, a slow decline
        lines += [f"1,{tt:.6f},{m:.4f},0.01,0,{name}" for tt, m in zip(t, mag, strict=True)]
    return "\n".join(lines) + "\n"


def test_all_bands_join_each_band_normalised_on_its_own():
    text = _csv() + "2,2459700.5,16.0,0.01,0,zi\n2,2459701.5,16.1,0.01,0,zi\n"  # two points: not a band of its own
    rows = surveys.parse(text)
    lc = surveys.to_light_curve(rows, band="all", source="ZTF")
    assert lc["band"] == "zr+zg" and lc["source"] == "ZTF zr+zg" and set(lc["point_bands"]) == {"zg", "zr"}
    assert len(lc["time"]) == len(lc["point_bands"]) == 300 and np.all(np.diff(lc["time"]) >= 0)
    labels = np.asarray(lc["point_bands"])
    for name in ("zg", "zr"):
        one = surveys.to_light_curve(rows, band=name)
        assert np.allclose(np.asarray(lc["rel_flux"])[labels == name], one["rel_flux"])  # its own median 1
        assert np.allclose(np.asarray(lc["time"])[labels == name], one["time"])
    single = surveys.to_light_curve(surveys.parse(_csv(bands=(("zg", 15.0, 0.8, 50),))), band="all")
    assert single == surveys.to_light_curve(surveys.parse(_csv(bands=(("zg", 15.0, 0.8, 50),))))


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path / "cfg"))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def _load(window, tmp_path, text):
    page = window.period_page
    path = tmp_path / "ztf.csv"
    path.write_text(text, encoding="utf-8")
    page._load(str(path))
    page.p_min.setValue(0.3)
    page.p_max.setValue(1.0)
    return page


def test_two_bands_load_onto_the_page_and_the_joint_search_finds_the_period(window, qtbot, tmp_path):
    from astrowb.ui import period_compare
    from astrowb.ui.fold_bands import band_names, point_bands

    page = _load(window, tmp_path, _csv())
    lc = surveys.to_light_curve(surveys.parse(_csv()), band="all")
    assert point_bands(page) == lc["point_bands"] and set(band_names(page)) == {"zg", "zr"} and len(page.time) == 300
    assert page.method.currentData() == "multiband" and page.bands_stacked.isEnabled()
    assert "multiband" in period_compare.compared(page)
    page.search_button.click()
    qtbot.waitUntil(lambda: page.best is not None, timeout=120000)
    assert abs(page.best / P - 1) < 1e-3


def test_one_band_loads_as_before_and_multiband_is_refused_on_the_page(window, qtbot, tmp_path):
    from astrowb.ui import period_compare
    from astrowb.ui.fold_bands import point_bands

    page = _load(window, tmp_path, _csv(bands=(("zg", 15.0, 0.8, 140),)))
    assert point_bands(page) is None and page.method.currentData() == "lomb-scargle" and len(page.time) == 140
    assert "multiband" not in period_compare.compared(page)
    page.method.setCurrentIndex(page.method.findData("multiband"))
    page.search_button.click()
    qtbot.waitUntil(lambda: "at least two bands" in page.result.text(), timeout=60000)
    assert page.best is None
