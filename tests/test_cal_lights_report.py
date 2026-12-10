"""CAL-6 item 4: the lights' sky level and noise before and after the calibration, per group of lights."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb.engine.steps import execute

SHAPE = (120, 160)


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _write(path, data, **header):
    fits.PrimaryHDU(np.asarray(data, np.float32), fits.Header(header)).writeto(path)
    return str(path)


def _night(tmp_path, rng, lights=4, sky=500.0):
    """Bias 300, dark +20 ADU in 60 s, a flat vignetted by ±10 %, lights of `sky` ADU through that flat."""
    yy, xx = np.indices(SHAPE)
    vign = 1.0 - 0.2 * (np.hypot(xx - 80, yy - 60) / 100) ** 2
    vign /= np.median(vign)
    for i in range(5):
        _write(tmp_path / f"b{i}.fits", 300 + rng.normal(0, 3, SHAPE), IMAGETYP="BIAS")
        _write(tmp_path / f"d{i}.fits", 320 + rng.normal(0, 3, SHAPE), IMAGETYP="DARK", EXPTIME=60.0)
        flat = 300 + 30000 * vign + rng.normal(0, 60, SHAPE)
        _write(tmp_path / f"f{i}.fits", flat, IMAGETYP="FLAT", EXPTIME=1.0, FILTER="R")
    paths = []
    for i in range(lights):
        light = 320 + sky * vign + rng.normal(0, 10, SHAPE)
        paths.append(_write(tmp_path / f"l{i}.fits", light, IMAGETYP="LIGHT", EXPTIME=60.0, FILTER="R", GAIN=1.0))
    return vign, paths


def test_sky_and_noise_before_and_after(tmp_path):
    vign, _ = _night(tmp_path, np.random.default_rng(1))
    scan = execute("calibration.scan", {"folder": str(tmp_path)}, {}, Ctx())
    out = execute("calibration.run", {"frames": scan["frames"], "output_dir": str(tmp_path / "cal")}, {}, Ctx())
    (g,) = out["lights_report"]
    assert (g["filter"], g["exptime"], g["binning"], g["frames"]) == ("R", 60.0, [1, 1], 4)
    assert g["sky_before"] == pytest.approx(320 + 500 * np.median(vign[::4, ::4]), rel=0.01)
    assert g["sky_after"] == pytest.approx(500, rel=0.01)
    assert g["noise_after"] < g["noise_before"]
    assert g["left_out"] == [] and g["cosmic_rays"] == 0


def test_cosmic_rays_are_counted(tmp_path):
    rng = np.random.default_rng(2)
    _, paths = _night(tmp_path, rng, lights=1)
    data = fits.getdata(paths[0]).astype(np.float32)
    ys, xs = np.meshgrid(np.arange(10, 110, 20), np.arange(10, 150, 20), indexing="ij")
    data[ys.ravel(), xs.ravel()] += 3000  # 35 single-pixel hits, far apart
    fits.writeto(paths[0], data, fits.getheader(paths[0]), overwrite=True)
    scan = execute("calibration.scan", {"folder": str(tmp_path)}, {}, Ctx())
    out = execute(
        "calibration.run",
        {"frames": scan["frames"], "output_dir": str(tmp_path / "cal")},
        {"cosmic_rays": True, "gain": 1.0, "read_noise": 10.0},
        Ctx(),
    )
    assert out["lights_report"][0]["cosmic_rays"] == pytest.approx(ys.size, rel=0.1)


def test_an_unreadable_light_is_left_out_with_its_reason(tmp_path, qapp):
    from astrowb.ui.calibration_checks import lights_lines

    _, paths = _night(tmp_path, np.random.default_rng(3), lights=3)
    scan = execute("calibration.scan", {"folder": str(tmp_path)}, {}, Ctx())
    with open(paths[1], "r+b") as f:  # read once by the scan, broken before the run
        f.write(b"garbage" * 500)
    out = execute("calibration.run", {"frames": scan["frames"], "output_dir": str(tmp_path / "cal")}, {}, Ctx())
    (g,) = out["lights_report"]
    assert g["frames"] == 3 and len(out["calibrated"]) == 2
    assert [(x["file"], x["reason"]) for x in g["left_out"]] == [("l1.fits", "unreadable")]
    (line,) = lights_lines(out["lights_report"])
    assert line.startswith("R 60 s (3 frames): sky") and "1 left out (unreadable)" in line
