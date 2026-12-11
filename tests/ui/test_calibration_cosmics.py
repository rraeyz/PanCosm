"""CAL-12: the cosmic-ray presets reach the run's parameters, the preview on one frame flags the injected hits and
writes nothing, and the cleaning refuses to guess the gain and read noise."""

import numpy as np
import pytest
from astropy.io import fits
from PySide6.QtCore import Qt

from astrowb.calibration import output
from astrowb.ui.calibrate_page import CalibratePage

HITS = 60


def _frame(path, header=None):
    """Stars of FWHM 3 px on a sky with noise, and HITS single-pixel cosmic rays far from the stars."""
    rng = np.random.default_rng(5)
    ny, nx = 160, 200
    y, x = np.mgrid[:ny, :nx]
    img = 500.0 + rng.normal(0, 5, (ny, nx))
    s = 3.0 / 2.355
    for cy, cx in rng.uniform(10, (ny - 10, nx - 10), (25, 2)):
        img += 4000 * np.exp(-((y - cy) ** 2 + (x - cx) ** 2) / (2 * s * s))
    near = img > 560  # star pixels: no hit there, so the count is the hits alone
    ys, xs = rng.integers(5, ny - 5, 400), rng.integers(5, nx - 5, 400)
    keep = [(a, b) for a, b in zip(ys, xs, strict=True) if not near[a - 3 : a + 4, b - 3 : b + 4].any()][:HITS]
    for a, b in keep:
        img[a, b] += 3000
    head = fits.Header({"IMAGETYP": "LIGHT", "EXPTIME": 30.0} | (header or {}))
    fits.PrimaryHDU(img.astype(np.float32), head).writeto(path)
    return len(keep)


def _page(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(output.shutil, "disk_usage", lambda p: type("U", (), {"free": 10**12})())
    page = CalibratePage()
    qtbot.addWidget(page)
    f = {"kind": "light", "shape": (160, 200), "exptime": 30.0, "filter": "V", "binning": (1, 1)}
    page.frames = [dict(f, path=str(tmp_path / "l0.fits"))]
    page.output.setText(str(tmp_path / "cal"))
    return page


@pytest.mark.parametrize(
    "preset, values", [("imaging", (4.5, 0.3, 5.0)), ("undersampled", (4.5, 0.3, 15.0)), ("spectra", (5.0, 0.3, 5.0))]
)
def test_each_preset_puts_its_values_in_the_run(qtbot, tmp_path, monkeypatch, preset, values):
    page = _page(qtbot, tmp_path, monkeypatch)
    got = []
    page.run_requested.connect(lambda *a: got.append(a[2]))
    page.cosmic_preset.setCurrentIndex(page.cosmic_preset.findData(preset))
    page._run()
    p = got[0]
    assert (p["cosmic_sigclip"], p["cosmic_sigfrac"], p["cosmic_objlim"]) == pytest.approx(values)


def test_imaging_preset_is_the_cleaning_default_and_undersampled_warns(qtbot, tmp_path, monkeypatch):
    import inspect

    from astrowb.calibration.cosmics import detect_cosmics

    page = _page(qtbot, tmp_path, monkeypatch)
    d = inspect.signature(detect_cosmics).parameters
    assert page.cosmic_preset.currentData() == "imaging"
    assert tuple(page.cosmic_fields[k].value() for k in ("sigclip", "sigfrac", "objlim")) == tuple(
        d[k].default for k in ("sigclip", "sigfrac", "objlim")
    )
    tip = page.cosmic_preset.itemData(page.cosmic_preset.findData("undersampled"), Qt.ToolTipRole)
    assert "star cores may be touched" in tip


def test_preview_flags_the_hits_and_writes_nothing(qtbot, tmp_path, monkeypatch):
    n = _frame(tmp_path / "l0.fits", {"EGAIN": 1.0, "RDNOISE": 5.0})
    page = _page(qtbot, tmp_path, monkeypatch)
    before = sorted(tmp_path.rglob("*"))
    page.cosmic_preview.click()
    qtbot.waitUntil(lambda: page.cosmic_dialog is not None, timeout=20000)
    flagged = int(page.cosmic_note.text().split(": ")[1].split()[0])
    assert flagged == pytest.approx(n, rel=0.1)
    assert sorted(tmp_path.rglob("*")) == before
    page.cosmic_dialog.view.buttons["mask"].click()  # the 3-way toggle: original / cleaned / mask
    assert page.cosmic_dialog.view.value() == "mask"


def test_no_gain_or_read_noise_is_refused_not_guessed(qtbot, tmp_path, monkeypatch):
    from astrowb.calibration.steps import cosmic_noise

    with pytest.raises(ValueError, match="gain and read noise"):
        cosmic_noise(fits.Header(), {"gain": 0.0, "read_noise": 0.0})
    assert cosmic_noise(fits.Header({"EGAIN": 1.5}), {"camera_read_noise": 7.0}) == (1.5, 7.0)  # header, profile
    with pytest.raises(ValueError, match="needs the camera's read noise: none"):  # the gain is there: say what is not
        cosmic_noise(fits.Header({"EGAIN": 0.57}), {})
    _frame(tmp_path / "l0.fits")
    page = _page(qtbot, tmp_path, monkeypatch)
    monkeypatch.setattr(page, "_camera_params", lambda: {"gain": 0.0, "camera_read_noise": 0.0})
    page.cosmic_preview.click()
    qtbot.waitUntil(lambda: page.cosmic_preview.isEnabled(), timeout=20000)
    assert "gain and read noise" in page.cosmic_note.text() and page.cosmic_dialog is None


def test_an_automation_gives_the_run_the_profiles_gain_and_read_noise():
    from types import SimpleNamespace

    from astrowb.ui.area_actions import AreaActions

    sent = []
    page = SimpleNamespace(step_started=lambda *a: None, track=lambda t: None, failed=sent.append)
    win = SimpleNamespace(
        automation_page=page,
        calibrate_page=SimpleNamespace(_camera_params=lambda: {"gain": 1.4, "camera_read_noise": 7.2, "x": 1}),
        run_step=lambda step, inputs, params, **kw: sent.append((step, params)),
    )
    auto = {"name": "t", "steps": [{"step": "calibration.run", "params": {"cosmic_rays": True, "gain": 2.0}}]}
    AreaActions.run_automation(win, auto, {"frames": [], "output_dir": "/y"})
    assert sent == [("calibration.run", {"gain": 2.0, "read_noise": 7.2, "cosmic_rays": True})]  # its own gain kept


def test_missing_gain_is_refused_before_any_master_is_written(tmp_path):
    from astrowb.calibration.steps import run_step

    light = tmp_path / "l.fits"
    fits.writeto(light, np.zeros((8, 8), np.float32))
    frame = {"path": str(light), "kind": "light"}
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="turn cosmic-ray cleaning off"):
        run_step({"frames": [frame], "output_dir": str(out)}, {"cosmic_rays": True, "linearity": []}, None)
    assert not (out / "masters").exists()
