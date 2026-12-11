"""CAL-17: equalise_cfa in the calibration run — a reddish flat panel no longer tints a colour night, the vignetting
is still removed; off (the default) and on a mono night nothing changes."""

from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits

from astrowb.engine.steps import execute

SHAPE = (40, 60)
VIGN = 1 - 0.3 * (np.hypot(*(np.indices(SHAPE) - np.array(SHAPE)[:, None, None] / 2)) / 36) ** 2


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def mosaic(r, g, b):
    m = np.empty(SHAPE)
    m[0::2, 0::2], m[0::2, 1::2], m[1::2, 0::2], m[1::2, 1::2] = r, g, g, b  # RGGB
    return m


def night(tmp_path, colour=True, blue=10000.0):
    rng = np.random.default_rng(5)
    common = {"BAYERPAT": "RGGB"} if colour else {}
    common |= {"EGAIN": 1.0}
    panel = mosaic(30000.0, 20000.0, blue) if colour else np.full(SHAPE, 20000.0)  # a reddish flat panel
    sky = mosaic(300.0, 900.0, 150.0) if colour else np.full(SHAPE, 900.0)
    for kind in ("flat", "light"):
        (tmp_path / "raw" / kind).mkdir(parents=True)
    for i in range(3):
        f = (panel * VIGN * rng.uniform(0.999, 1.001)).astype(np.float32)
        h = fits.Header(common | {"IMAGETYP": "Flat", "EXPTIME": 1.0})
        fits.PrimaryHDU(f, h).writeto(tmp_path / f"raw/flat/f{i}.fits")
    hl = fits.Header(common | {"IMAGETYP": "Light", "EXPTIME": 10.0, "DATE-OBS": "2026-11-15T20:00:00"})
    for name in ("l", "m"):
        fits.PrimaryHDU((sky * VIGN).astype(np.float32), hl).writeto(tmp_path / f"raw/light/{name}.fits")
    return execute("calibration.scan", {"folder": str(tmp_path / "raw")}, {}, Ctx())["frames"]


def run(tmp_path, frames, name, **params):
    out = execute("calibration.run", {"frames": frames, "output_dir": str(tmp_path / name)}, params, Ctx())
    return {Path(p).stem: fits.getdata(p) for p in out["calibrated"]}, out


def test_equalised_flat_keeps_the_light_colours(tmp_path, monkeypatch):
    from astrowb.calibration import cfa

    frames = night(tmp_path)
    calls = []
    monkeypatch.setattr(cfa, "equalise", lambda *a, f=cfa.equalise: calls.append(1) or f(*a))
    eq, out = run(tmp_path, frames, "eq", equalise_cfa=True)
    assert len(calls) == 1 and np.array_equal(eq["l_R"], eq["m_R"])  # once per flat, two lights
    r, g, b = (eq[f"l_{c}"] for c in "RGB")
    assert np.median(r) / np.median(g) == pytest.approx(300 / 900, rel=0.01)
    assert np.median(b) / np.median(g) == pytest.approx(150 / 900, rel=0.01)
    for plane in (r, g, b):
        assert np.std(plane) / np.median(plane) < 0.01  # the vignetting (30 % at the corners) is still removed
    assert "equalise CFA" in str(fits.getheader(out["calibrated"][0])["HISTORY"])
    plain, _ = run(tmp_path, frames, "plain")
    assert np.median(plain["l_R"]) / np.median(plain["l_G"]) == pytest.approx(300 / 900 * 20000 / 30000, rel=0.01)
    off, _ = run(tmp_path, frames, "off", equalise_cfa=False)
    assert all(np.array_equal(plain[k], off[k]) for k in plain)  # the default is the run as it was
    whole, _ = run(tmp_path, frames, "whole", equalise_cfa=True, split_colour=False)  # the flat's variance scaled
    with fits.open(tmp_path / "whole" / "l.fits") as hdul:
        assert np.all(np.isfinite(hdul["VAR"].data)) and np.all(hdul["VAR"].data > 0)


def test_mono_night_is_not_changed(tmp_path):
    frames = night(tmp_path, colour=False)
    on, out = run(tmp_path, frames, "on", equalise_cfa=True)
    off, _ = run(tmp_path, frames, "off")
    assert sorted(on) == ["l", "m"] and np.array_equal(on["l"], off["l"])
    assert "equalise CFA" not in str(fits.getheader(out["calibrated"][0]).get("HISTORY", ""))


def test_a_flat_with_a_colour_without_signal_is_used_as_it_is(tmp_path):
    """A colour whose flat median is 0: not equalised (no division by 0), the flat used as it is, one warning."""
    frames = night(tmp_path, blue=0.0)
    eq, out = run(tmp_path, frames, "eq", equalise_cfa=True)
    plain, _ = run(tmp_path, frames, "plain")
    assert all(np.array_equal(eq[k], plain[k], equal_nan=True) for k in plain)
    assert out["warnings"] == ["the flat was not equalised: one colour has no signal (median 0)"]
    assert "equalise CFA" not in str(fits.getheader(out["calibrated"][0]).get("HISTORY", ""))
