"""CAL-14: a calibrated light says what was done to it as MaxIm DL and IRAF write it (CALSTAT, ZEROCOR, DARKCOR,
FLATCOR with the master's checksum, LINCOR, TRIM, CRCOR), and nothing for a correction that was skipped."""

from pathlib import Path

import numpy as np
from astropy.io import fits

from astrowb.calibration import iraf_keys
from astrowb.core.provenance import checksum
from astrowb.engine.steps import execute

SHAPE = (40, 50)


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _save(path, data, **cards):
    h = fits.Header({"EGAIN": 2.0, "RDNOISE": 5.0, "FILTER": "V"} | cards)
    fits.PrimaryHDU(np.asarray(data, np.float32), h).writeto(path)


def _night(folder):
    rng = np.random.default_rng(4)
    for i in range(5):
        _save(folder / f"b{i}.fits", 300 + rng.normal(0, 2, SHAPE), IMAGETYP="BIAS", EXPTIME=0.0)
        _save(folder / f"d{i}.fits", 330 + rng.normal(0, 2, SHAPE), IMAGETYP="DARK", EXPTIME=30.0)
        _save(folder / f"f{i}.fits", 20300 + rng.normal(0, 40, SHAPE), IMAGETYP="FLAT", EXPTIME=2.0)
    light = 1000 + rng.normal(0, 5, SHAPE)
    light[10, 10] = light[25, 30] = 30000.0  # two cosmic-ray hits
    _save(folder / "l0.fits", light, IMAGETYP="LIGHT", EXPTIME=30.0)
    return execute("calibration.scan", {"folder": str(folder)}, {}, Ctx())["frames"]


def _run(folder, frames, name, **params):
    out = execute(
        "calibration.run",
        {"frames": frames, "output_dir": str(folder / name)},
        {"write_planes": False} | params,
        Ctx(),
    )
    masters = {Path(m).name.split("_")[1]: m for m in out["masters"]}
    return fits.getheader(folder / name / "l0.fits"), masters


def test_calstat_and_master_keywords_with_checksums(tmp_path):
    frames = _night(tmp_path)
    h, masters = _run(tmp_path, frames, "all")
    assert h["CALSTAT"] == "BDF"
    for kind, key in iraf_keys.MASTER_KEYS:
        assert h[key] == Path(masters[kind]).name == h[f"CAL{kind[0].upper()}"]
        assert h.comments[key] == f"blake2b {checksum(masters[kind])}"
    assert not any(k in h for k in ("CRCOR", "LINCOR", "TRIM", "FRINGCOR", "ILLUMCOR"))

    h, _ = _run(tmp_path, frames, "noflat", divide_flat=False)
    assert h["CALSTAT"] == "BD" and "FLATCOR" not in h and "ZEROCOR" in h and "DARKCOR" in h

    h, _ = _run(tmp_path, frames, "cr", cosmic_rays=True)
    assert h["CRCOR"] == h["CRCLEAN"] >= 2

    h, _ = _run(tmp_path, frames, "lin", linearity=[0.0, 1.0, 1e-7])
    assert h["LINCOR"] == "0 1 1e-07"


def test_nothing_applied_writes_nothing_and_long_names_keep_the_checksum(tmp_path):
    h = fits.Header()
    iraf_keys.write(h, {})
    assert "CALSTAT" not in h and "ZEROCOR" not in h
    long = tmp_path / ("x" * 70 + "_master_bias.fits")
    long.write_bytes(b"abc")
    iraf_keys.write(h, {"bias": str(long)})
    assert h["CALSTAT"] == "B" and h["ZEROCOR"].endswith("_master_bias.fits") and len(h.cards["ZEROCOR"].image) == 80
    assert h.comments["ZEROCOR"] == f"blake2b {checksum(long)}"


def test_trim_section_is_written(tmp_path):
    from astrowb.calibration import masters

    _save(tmp_path / "t.fits", np.ones(SHAPE), EXPTIME=1.0, TRIMSEC="[3:48,1:40]")
    _save(tmp_path / "w.fits", np.ones(SHAPE), EXPTIME=1.0)
    assert masters.load(tmp_path / "t.fits")[1]["TRIM"] == "[3:48,1:40]"
    assert "TRIM" not in masters.load(tmp_path / "w.fits")[1]
