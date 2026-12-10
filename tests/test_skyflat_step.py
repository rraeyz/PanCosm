"""CAL-11: the step calibration.illumination — the night sky's flat from calibrated, dithered lights, the corrected
flat and the illumination written beside the master, the lights flat-fielded again; undithered lights refused."""

import json

import numpy as np
import pytest
from astropy.io import fits
from qt_cleanup import delete_window

from astrowb.calibration import masters, skyflat
from astrowb.core import planes
from astrowb.engine.steps import execute
from astrowb.settings import Settings

SHAPE = (160, 200)


def night(folder, offsets, seed=3):
    """A master flat with a 3 % dome gradient and calibrated lights (CALF names it; SCI/VAR/DQ files) whose stars
    all move with the pointing. Returns (light paths, flat path)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.indices(SHAPE)
    response = (1 + rng.normal(0, 0.01, SHAPE)) * (1 - 0.06 * (np.hypot(xx - 100, yy - 80) / 130) ** 2)
    dome = response * (1 + 0.03 * (xx / SHAPE[1] - 0.5) * 2)
    flat = (dome / np.median(dome)).astype(np.float32)
    (folder / "masters").mkdir(parents=True)
    flat_path = masters.save(folder / "masters" / "flat_V.fits", flat, fits.Header({"FILTER": "V"}))
    paths = []
    for k, (dx, dy) in enumerate(offsets):
        sky = np.full(SHAPE, 800.0)
        for x, y, f in ((50, 40, 6e4), (140, 110, 9e4), (90, 70, 3e5), (60, 120, 4e4)):
            sky += f / (2 * np.pi * 4) * np.exp(-((xx - x - dx) ** 2 + (yy - y - dy) ** 2) / 8)
        raw = rng.poisson(sky * response).astype(float)
        frame = planes.Frame(raw / flat, np.ones(SHAPE), np.zeros(SHAPE, np.uint8), {"CALF": "flat_V.fits"})
        paths.append(str(planes.write(folder / f"l{k}.fits", frame)))
    return paths, flat_path


DITHERS = [(dx, dy) for dx in (-30, 0, 30) for dy in (-25, 0, 25)]


def test_the_step_writes_the_corrected_flat_and_flat_fields_again(tmp_path):
    paths, flat_path = night(tmp_path, DITHERS)
    flat = masters.load(flat_path)[0]
    before = [masters.load(p)[0] for p in paths]
    sky = skyflat.super_sky([b * flat for b in before])
    illum = skyflat.illumination(sky, flat)
    out = execute("calibration.illumination", {"images": paths, "flat": flat_path}, {}, None)
    json.dumps(out)  # the project log stores the outputs as JSON
    assert out["corrected_flat"].endswith("flat_V_sky.fits") and out["illumination"].endswith("flat_V_illum.fits")
    np.testing.assert_array_equal(fits.getdata(out["illumination"]), illum.astype(np.float32))
    np.testing.assert_array_equal(fits.getdata(out["corrected_flat"]), (flat * illum).astype(np.float32))
    history = list(fits.getheader(out["corrected_flat"])["HISTORY"])
    assert "CAL-11 mkillumflat: smoothed super-sky / flat from 9 dithered lights" in history
    assert out["illumination_range"] == pytest.approx(100 * (illum.max() - illum.min()), abs=1e-3)
    assert 2 < out["illumination_range"] < 10  # the 3 % gradient each way the dome adds
    assert out["calibrated"] == paths
    with fits.open(paths[0]) as h:
        np.testing.assert_array_equal(h["SCI"].data, (before[0] / illum).astype(np.float32))
        np.testing.assert_array_equal(h["VAR"].data, (1 / illum**2).astype(np.float32))
        assert h["SCI"].header["ILLUMCOR"] == "flat_V_sky.fits" and h[0].header["ILLUMCOR"] == "flat_V_sky.fits"
    with pytest.raises(ValueError, match="corrected with the night sky already"):  # never twice
        execute("calibration.illumination", {"images": paths, "flat": flat_path}, {}, None)


def test_undithered_lights_are_refused_with_the_advice(tmp_path):
    from astrowb.ui.messages import translate

    paths, flat_path = night(tmp_path, [(0, 0)] * 6)
    with pytest.raises(ValueError, match="stars would print through") as e:
        execute("calibration.illumination", {"images": paths, "flat": flat_path}, {}, None)
    assert translate(str(e.value)) == str(e.value)  # a known template (English here)
    assert not (tmp_path / "masters" / "flat_V_sky.fits").exists()


def test_another_flat_is_refused(tmp_path):
    paths, flat_path = night(tmp_path, DITHERS[:5])
    fits.setval(paths[0], "CALF", value="flat_R.fits", ext=1)
    with pytest.raises(ValueError, match="flat-fielded with flat_R.fits, not with flat_V.fits"):
        execute("calibration.illumination", {"images": paths, "flat": flat_path}, {}, None)


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()
    delete_window(win)


def test_the_calibration_window_button_runs_it(window, qtbot, tmp_path):
    from astrowb.ui.calibrate_skyflat import groups

    paths, flat_path = night(tmp_path / "night", DITHERS)
    assert groups(paths, [flat_path, str(tmp_path / "masters" / "bias.fits")]) == {flat_path: paths}
    window.open_area("calibrate")
    page = window.calibrate_page
    assert not page.skyflat_button.isEnabled() and page.skyflat_button.toolTip()
    page.show_result({"calibrated": paths, "masters": [flat_path]})
    assert page.skyflat_button.isEnabled()
    page.skyflat_button.click()
    qtbot.waitUntil(lambda: "flat-fielded again" in page.result.text(), timeout=60000)
    assert "flat_V_sky.fits" in page.result.text()
    assert fits.getheader(paths[0], 1)["ILLUMCOR"] == "flat_V_sky.fits"
