"""CAL-3 items 1 and 4: a CMOS night without bias, darks of the lights' exposure and flat-darks of the flats'; dark
scaling off for CMOS unless asked for (the amplifier glow does not grow in proportion to time)."""

import numpy as np
from astropy.io import fits

from astrowb.engine.steps import execute

SHAPE = (120, 160)
OFFSET, SKY, NOISE = 500.0, 400.0, 4.0
yy, xx = np.indices(SHAPE)
RESPONSE = 1 - 0.2 * (np.hypot(xx - 80, yy - 60) / 100) ** 2  # vignetting


def glow(t):
    return 60 * (t / 60) ** 1.6 * np.exp(-np.hypot(xx - 159, yy - 119) / 12)  # grows faster than the exposure


def _dark_signal(t):
    return 0.05 * t + glow(t)


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _write(path, data, kind, t, rng):
    data = data + rng.normal(0, NOISE, SHAPE)
    fits.PrimaryHDU(data.astype(np.float32), fits.Header({"IMAGETYP": kind, "EXPTIME": t})).writeto(path)


def _night(folder, rng, bias=False, dark_t=60.0, flat_darks=True):
    folder.mkdir()
    for i in range(8):
        _write(folder / f"d{i}.fits", OFFSET + _dark_signal(dark_t), "DARK", dark_t, rng)
        _write(folder / f"f{i}.fits", OFFSET + _dark_signal(2.0) + 20000 * RESPONSE, "FLAT", 2.0, rng)
        if flat_darks:  # 5 % longer than the flats: still their flat-darks
            _write(folder / f"fd{i}.fits", OFFSET + _dark_signal(2.1), "DARK", 2.1, rng)
        if bias:
            _write(folder / f"b{i}.fits", np.full(SHAPE, OFFSET), "BIAS", 0.0, rng)
    _write(folder / "l.fits", OFFSET + _dark_signal(60.0) + SKY * RESPONSE, "LIGHT", 60.0, rng)
    scan = execute("calibration.scan", {"folder": str(folder)}, {}, Ctx())
    return scan["frames"]


def _run(frames, out, **params):
    return execute("calibration.run", {"frames": frames, "output_dir": str(out)}, params, Ctx())


def _boxes(image):
    """Means of 6 x 8 boxes of 20 x 20 pixels (the glow's corner among them)."""
    return image.reshape(6, 20, 8, 20).mean(axis=(1, 3))


def test_a_cmos_night_without_bias_uses_its_darks_and_flat_darks(tmp_path):
    rng = np.random.default_rng(31)
    frames = _night(tmp_path / "night", rng)
    out = _run(frames, tmp_path / "cal", sensor="CMOS")
    assert out["missing"] == [] and out["scaled_glow"] == []  # no missing-bias complaint, nothing scaled
    with fits.open(out["calibrated"][0]) as hdul:
        h = next(hdu.header for hdu in hdul if "CALD" in hdu.header)
        data = next(hdu.data for hdu in hdul if hdu.data is not None).astype(float)
    assert h["CALB"] == "none" and h["CALD"] != "none" and h["CALF"] != "none"
    flat_darks = [m for m in out["masters"] if "dark" in m and fits.getheader(m)["EXPTIME"] < 3]
    assert len(flat_darks) == 1 and fits.getheader(flat_darks[0])["BIASSUB"] is False
    truth = SKY * np.median(RESPONSE)  # the flat is normalised to its median
    assert np.abs(_boxes(data - truth)).max() < 0.2 * NOISE


def test_without_flat_darks_the_missing_bias_is_still_said(tmp_path):
    frames = _night(tmp_path / "night", np.random.default_rng(32), flat_darks=False)
    from astrowb.calibration.matching import make_plan
    from astrowb.calibration.steps import _frames

    plan = make_plan(_frames(frames))
    assert [m[1] for m in plan.missing] == ["bias"]


def test_cmos_darks_are_not_scaled_unless_asked(tmp_path):
    """300 s darks with glow, 60 s lights, bias present: CMOS leaves the dark out; forced on, it is scaled, the glow
    warning is given and the corner keeps the residual the scaling predicts."""
    frames = _night(tmp_path / "night", np.random.default_rng(33), bias=True, dark_t=300.0, flat_darks=False)
    default = _run(frames, tmp_path / "a", sensor="CMOS")
    assert [m[1] for m in default["missing"]] == ["dark"] and default["scaled_glow"] == []
    ccd = _run(frames, tmp_path / "b", sensor="CCD")
    assert ccd["missing"] == [] and ccd["scaled_glow"]  # today's behaviour: scaled, and said
    forced = _run(frames, tmp_path / "c", sensor="CMOS", scale_darks="on")
    assert forced["missing"] == [] and forced["scaled_glow"][0]["light_exptimes"] == [60.0]
    with fits.open(forced["calibrated"][0]) as hdul:
        data = next(hdu.data for hdu in hdul if hdu.data is not None).astype(float)
    flat = RESPONSE / np.median(RESPONSE)
    left = _boxes(data - SKY * np.median(RESPONSE))
    predicted = _boxes((glow(60.0) - glow(300.0) * 60 / 300) / flat)  # the real glow less the scaled one's
    assert abs(left[-1, -1] - predicted[-1, -1]) < 0.15 * abs(predicted[-1, -1])
    assert abs(predicted[-1, -1]) > 0.2 * NOISE
