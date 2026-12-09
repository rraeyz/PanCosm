"""Nights a user meets that stopped a calibration run or dropped a master without a word (2026-12-09 audit)."""

import numpy as np
from astropy.io import fits

from astrowb.api import run

KINDS = {"bias": "Bias Frame", "dark": "Dark Frame", "flat": "Flat Field", "light": "Light Frame"}


def _frame(path, kind, exptime, binning=1, nan_at=None):
    rng = np.random.default_rng(abs(hash(path.name)) % 2**32)
    base = {"bias": 500.0, "dark": 500.0 + 2 * exptime, "flat": 20000.0, "light": 1500.0 + 2 * exptime}[kind]
    data = rng.normal(base, 5, (64, 64)).astype(np.float32)
    if nan_at is not None:
        data[nan_at] = np.nan
    h = fits.Header({"IMAGETYP": KINDS[kind], "EXPTIME": exptime, "DATE-OBS": "2024-01-01T20:00:00",
                     "XBINNING": binning, "YBINNING": binning, "FILTER": "V", "CCD-TEMP": -10.0})  # fmt: skip
    fits.PrimaryHDU(data, h).writeto(path)


def _run(folder, out):
    frames = run("calibration.scan", folder=str(folder))["frames"]
    return run("calibration.run", frames=frames, output_dir=str(out))


def test_turkish_file_names_calibrate(tmp_path):
    night = tmp_path / "gece"
    night.mkdir()
    for i in range(3):
        _frame(night / f"düz alan ş{i}.fits", "flat", 1.0)
        _frame(night / f"bias{i}.fits", "bias", 0.0)
    _frame(night / "Işık 01.fits", "light", 10.0)
    out = _run(night, tmp_path / "out")
    assert len(out["calibrated"]) == 1 and not out.get("failed_masters")
    history = str(fits.getheader(out["calibrated"][0])["HISTORY"])
    assert "Isik 01.fits" in history


def test_a_dark_whose_bias_does_not_match_is_left_out_not_a_stopped_run(tmp_path):
    for i in range(3):
        _frame(tmp_path / f"b{i}.fits", "bias", 0.0, binning=1)
        _frame(tmp_path / f"d{i}.fits", "dark", 30.0, binning=2)
    for i in range(2):
        _frame(tmp_path / f"l{i}.fits", "light", 10.0, binning=2)
    out = _run(tmp_path, tmp_path / "out")
    assert len(out["calibrated"]) == 2


def test_one_nan_pixel_keeps_the_flat(tmp_path):
    for i in range(3):
        _frame(tmp_path / f"f{i}.fits", "flat", 1.0, nan_at=(4, 4))
    _frame(tmp_path / "l0.fits", "light", 10.0)
    out = _run(tmp_path, tmp_path / "out")
    assert not out.get("failed_masters")
    assert "CALF" in fits.getheader(out["calibrated"][0])
