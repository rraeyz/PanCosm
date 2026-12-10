"""CAL-9: Measure the camera… with a flat series — the photon-transfer and linearity plots of a synthetic camera."""

import numpy as np
import pytest
from test_detector import expose

from astrowb.calibration import detector

RATE = 2600.0  # ADU / s
LEVELS = [2000, 6000, 12000, 20000, 30000, 40000, 50000, 58000, 64000, 70000]


def _write(path, data, exptime):
    from astropy.io import fits

    hdu = fits.PrimaryHDU(data.astype(np.float32))
    hdu.header["EXPTIME"] = exptime
    hdu.writeto(path)


def _dialog(qapp, tmp_path, levels):
    from astrowb.settings import Settings
    from astrowb.ui.camera_dialog import CameraDialog

    rng = np.random.default_rng(7)
    series = tmp_path / "series"
    series.mkdir()
    for i, level in enumerate(levels):
        for k in "ab":
            _write(series / f"f{i:02d}{k}.fits", expose(rng, level), level / RATE)
    for k in ("bias1", "bias2"):
        _write(tmp_path / f"{k}.fits", expose(rng, 0), 0.0)
    d = CameraDialog(Settings(tmp_path / "s"))
    for k in ("bias1", "bias2"):
        d.paths[k].setText(str(tmp_path / f"{k}.fits"))
    d.series.setText(str(series))
    return d


def _series(view, name):
    return next(s for p in view.figure.panels for s in p.series if s.name.startswith(name))


def test_the_series_shows_both_plots_with_the_engine_numbers(qapp, tmp_path):
    d = _dialog(qapp, tmp_path, LEVELS)
    ptc, lin, times = d.measure_series()
    assert d.plots.isVisibleTo(d) and "Gain from the photon-transfer curve" in d.series_answer.text()
    line = _series(d.ptc_plot, "Straight part")
    assert np.all(np.abs(line.x / line.y - ptc["gain"]) < 1e-9)
    assert ptc["gain"] == pytest.approx(1.8, rel=0.03)  # the synthetic camera's gain
    pts = _series(d.ptc_plot, "Flat pairs")
    assert np.allclose(pts.x, ptc["mean"]) and np.allclose(pts.y, ptc["variance"])
    assert _series(d.ptc_plot, "Full well").x[0] == ptc["full_well"]
    pts = _series(d.lin_plot, "Flat pairs")
    assert np.allclose(pts.x, times) and np.allclose(pts.y, 100 * np.asarray(lin["deviation"]))
    assert lin == detector.linearity(times, ptc["mean"])
    reach = _series(d.lin_plot, "1 % limit").x[0]  # the clipped well bends the line between two pairs
    assert lin["limit_1pct"] is not None and times[0] <= reach <= times[-1]


def test_an_empty_or_unpaired_series_says_why(qapp, tmp_path):
    d = _dialog(qapp, tmp_path, LEVELS[:2])
    assert d.measure_series() is None and not d.plots.isVisibleTo(d)
    assert "at least 3 pairs of flats, got 2" in d.series_answer.text()
    d.series.setText("")
    assert d.measure_series() is None and "got 0" in d.series_answer.text()
    first = sorted((tmp_path / "series").iterdir())[0]
    d.series.setText(str(first))
    assert d.measure_series() is None and "the series needs two flats" in d.series_answer.text()
