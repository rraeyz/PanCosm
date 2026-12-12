"""CAL-6 item 3 and the input flats' levels: a master against the library's earlier one (bias level, dark current,
flat pattern and moved dust), and each input flat's level against SATURATE in a run."""

import numpy as np
from astropy.io import fits

from astrowb.calibration import quality
from astrowb.calibration.library import Library
from astrowb.engine.steps import execute

SHAPE = (200, 240)


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _flat(rng, mote_x):
    yy, xx = np.indices(SHAPE)
    vignetting = 1 - 0.15 * (np.hypot(xx - 120, yy - 100) / 160) ** 2
    mote = 1 - 0.04 * np.exp(-((xx - mote_x) ** 2 + (yy - 100) ** 2) / (2 * 5.0**2))
    return 30000 * vignetting * mote + rng.normal(0, 30, SHAPE)


def test_bias_shift_dark_current_and_moved_dust():
    rng = np.random.default_rng(20)
    bias = 300 + rng.normal(0, 3, SHAPE)
    assert not quality.compare_masters(bias + 5, bias, "bias")["library_level"]["ok"]
    one = quality.compare_masters(bias + 1, bias, "bias")["library_level"]
    assert one["ok"] and abs(one["value"] - 1) < 0.1
    dark = 20 + rng.normal(0, 1, SHAPE)  # bias-subtracted, 60 s
    r = quality.compare_masters(dark * 1.3, dark, "dark", (60.0, 60.0))["library_dark"]
    assert not r["ok"] and abs(r["value"] - 0.3) < 0.02
    assert quality.compare_masters(dark * 0.5, dark, "dark", (30.0, 60.0))["library_dark"]["ok"]  # same current
    old = _flat(rng, 80)
    same = quality.compare_masters(_flat(rng, 80), old, "flat")
    assert same["library_flat"]["ok"] and same["library_dust"]["ok"] and same["library_flat"]["value"] > 0.98
    moved = quality.compare_masters(_flat(rng, 160), old, "flat")
    assert not moved["library_dust"]["ok"] and moved["library_dust"]["value"] == 2  # gone from 80, new at 160


def _night(folder, rng, saturate=None, date="2026-12-10T18:00:00"):
    extra = {"SATURATE": saturate} if saturate else {}
    for i in range(3):
        h = fits.Header({"IMAGETYP": "BIAS", "DATE-OBS": date})
        fits.PrimaryHDU((305 + rng.normal(0, 3, SHAPE)).astype(np.float32), h).writeto(folder / f"b{i}.fits")
        h = fits.Header({"IMAGETYP": "FLAT", "EXPTIME": 1.0, "DATE-OBS": date} | extra)
        fits.PrimaryHDU((300 + 0.9 * 65535 * np.ones(SHAPE) + rng.normal(0, 60, SHAPE)).astype(np.float32),
                        h).writeto(folder / f"f{i}.fits")  # fmt: skip
    h = fits.Header({"IMAGETYP": "LIGHT", "EXPTIME": 5.0, "DATE-OBS": date})
    fits.PrimaryHDU((800 + rng.normal(0, 10, SHAPE)).astype(np.float32), h).writeto(folder / "l.fits")


def _run(folder, params=None):
    scan = execute("calibration.scan", {"folder": str(folder)}, {}, Ctx())
    return execute(
        "calibration.run", {"frames": scan["frames"], "output_dir": str(folder / "cal")}, params or {}, Ctx()
    )


def test_a_run_names_its_flats_at_90_percent_and_compares_with_the_library(tmp_path, qapp):
    from astrowb.ui.calibration_checks import quality_lines

    rng = np.random.default_rng(21)
    lib = Library(tmp_path / "lib")
    old = tmp_path / "master_bias_00.fits"
    h = fits.Header({"IMAGETYP": "Master Bias", "DATE-OBS": "2026-11-10T18:00:00"})
    fits.PrimaryHDU((300 + rng.normal(0, 1, SHAPE)).astype(np.float32), h).writeto(old)
    lib.add(old)
    (tmp_path / "n").mkdir()
    _night(tmp_path / "n", rng, saturate=65535)
    qc = _run(tmp_path / "n", {"library_folder": str(tmp_path / "lib")})["quality"]
    flat = next(v for k, v in qc.items() if "flat" in k)
    assert not flat["flat_levels"]["ok"] and flat["flat_levels"]["frames"] == ["f0.fits", "f1.fits", "f2.fits"]
    bias = next(v for k, v in qc.items() if "bias" in k)
    assert not bias["library_level"]["ok"] and abs(bias["library_level"]["value"] - 5) < 0.5
    assert "master_bias_00.fits, 30 days earlier" in bias["library_level"]["note"]
    lines = "\n".join(quality_lines(qc))
    assert "since the library's master" in lines and "of saturation" in lines


def test_a_run_without_saturate_says_the_level_is_unknown(tmp_path):
    _night(tmp_path, np.random.default_rng(22))
    flat = next(v for k, v in _run(tmp_path)["quality"].items() if "flat" in k)
    assert "flat_levels" not in flat and "saturation level unknown" in flat["flat_input_level"]["note"]
    assert abs(flat["flat_input_level"]["value"] - 0.9 * 65535 - 300) < 50
