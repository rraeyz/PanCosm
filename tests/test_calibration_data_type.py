"""CAL-14: calibrated lights written as float32 (default), RICE-compressed float32 or 16-bit scaled integers."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb.calibration import data_type, masters
from astrowb.engine.steps import execute
from astrowb.io.fits import read_image


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _frame(nan=False):
    data = (1000 + np.random.default_rng(3).normal(0, 10, (200, 300))).astype(np.float32)
    if nan:
        data[5, 7] = np.nan
    return data, fits.Header({"OBJECT": "M 13", "EXPTIME": 30.0})


def test_float32_is_what_masters_save_writes(tmp_path):
    data, h = _frame()
    masters.save(tmp_path / "a.fits", data, h.copy())
    data_type.save(tmp_path / "b.fits", data, h.copy(), "float32")
    assert (tmp_path / "a.fits").read_bytes() == (tmp_path / "b.fits").read_bytes()


def test_rice_is_smaller_and_within_the_quantisation(tmp_path):
    data, h = _frame(nan=True)
    masters.save(tmp_path / "f.fits", data, h.copy())
    data_type.save(tmp_path / "r.fits", data, h.copy(), "float32_rice")
    assert (tmp_path / "r.fits").stat().st_size < 0.7 * (tmp_path / "f.fits").stat().st_size
    with fits.open(tmp_path / "r.fits") as hdul:
        assert hdul[0].data is None and isinstance(hdul[1], fits.CompImageHDU)
        assert hdul[1].header["OBJECT"] == "M 13"
    # the program's readers take the first image HDU: masters.load (calibration, photometry), read_image (viewer)
    for back in (masters.load(tmp_path / "r.fits")[0], read_image(tmp_path / "r.fits")[0]):
        assert np.isnan(back[5, 7])
        err = np.nanstd(back - data)
        assert err < 0.05 * 10  # well below the noise (σ = 10)
    assert read_image(tmp_path / "r.fits")[1]["OBJECT"] == "M 13"


def test_int16_within_half_a_step_with_nan_as_blank(tmp_path):
    data, h = _frame(nan=True)
    data_type.save(tmp_path / "i.fits", data, h.copy(), "int16")
    with fits.open(tmp_path / "i.fits", do_not_scale_image_data=True) as hdul:
        hd = hdul[0].header
        assert hd["BITPIX"] == 16 and hd["BLANK"] == -32768 and hdul[0].data[5, 7] == -32768
        assert any("16-bit: values rounded to" in str(c) for c in hd["HISTORY"])
        bscale = hd["BSCALE"]
        assert hdul[0].data.min() == -32768 and hdul[0].data[np.isfinite(data)].max() == 32767
    lo, hi = np.nanmin(data), np.nanmax(data)
    assert bscale == pytest.approx((hi - lo) / 65534)
    back = masters.load(tmp_path / "i.fits")[0]
    assert np.isnan(back[5, 7])
    assert np.nanmax(np.abs(back - data)) <= bscale / 2 * 1.01  # float32 arithmetic of BZERO + BSCALE * n
    assert data_type.rounding([tmp_path / "i.fits"]) == bscale


def _night(tmp_path):
    rng = np.random.default_rng(0)
    raw = tmp_path / "raw"
    raw.mkdir()
    for i in range(3):
        fits.PrimaryHDU((300 + rng.normal(0, 3, (100, 120))).astype(np.float32),
                        fits.Header({"IMAGETYP": "BIAS"})).writeto(raw / f"b{i}.fits")  # fmt: skip
    for i in range(2):
        light = fits.Header({"IMAGETYP": "LIGHT", "EXPTIME": 5.0})
        fits.PrimaryHDU((800 + rng.normal(0, 10, (100, 120))).astype(np.float32), light).writeto(raw / f"l{i}.fits")
    return execute("calibration.scan", {"folder": str(raw)}, {}, Ctx())["frames"]


def test_a_16_bit_run_warns_and_its_estimate_matches(tmp_path):
    frames = _night(tmp_path)
    params = {"write_planes": False, "split_colour": False, "data_type": "int16"}
    out = execute("calibration.run", {"frames": frames, "output_dir": str(tmp_path / "cal")}, params, Ctx())
    assert out["rounded_adu"] > 0
    for p in out["calibrated"]:
        assert fits.getheader(p)["BITPIX"] == 16
    for p in out["masters"]:
        assert fits.getheader(p)["BITPIX"] == -32  # masters stay float32
    written = sum(p.stat().st_size for p in (tmp_path / "cal").rglob("*.fits"))
    assert out["estimated_bytes"] == pytest.approx(written, rel=0.1)


def test_the_default_run_writes_float32_without_a_warning(tmp_path):
    frames = _night(tmp_path)
    out = execute("calibration.run", {"frames": frames, "output_dir": str(tmp_path / "cal")}, {}, Ctx())
    assert "rounded_adu" not in out
    assert all(fits.getheader(p, 1)["BITPIX"] == -32 for p in out["calibrated"])
