"""CAL-14: the names of calibrated lights from the pattern of Settings → Files."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb.calibration import naming
from astrowb.engine.steps import execute

HEADER = {"OBJECT": "M 42", "FILTER": "V", "DATE-OBS": "2026-12-10T02:30:00", "EXPTIME": 30.0, "IMAGETYP": "LIGHT"}


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def test_the_default_keeps_the_names_of_before():
    assert naming.file_name(naming.DEFAULT, {}, "/raw/IMG 0001.fits", 1) == "IMG 0001"
    assert naming.file_name("", {}, "/raw/a.FIT.gz", 1) == "a"


def test_tokens_fill_from_the_header():
    name = naming.file_name("{object}/{night}/{filter}_{date}_{exptime}s_{n}_{type}_{name}_cal", HEADER, "x.fits", 7)
    assert name == "M 42/2026-12-09/V_2026-12-10_30s_0007_LIGHT_x_cal"


def test_missing_values_and_unsafe_characters():
    assert naming.file_name("{object}_{filter}_{night}", {}, "x.fits", 1) == "unknown_unknown_unknown"
    assert naming.file_name("a:b/../{object}", {"OBJECT": 'NGC/7000 "N*"'}, "x.fits", 1) == "a_b/NGC_7000 _N__"


def test_an_unknown_token_is_refused():
    from astrowb.ui.calibration_messages import TEMPLATES

    with pytest.raises(ValueError, match="unknown token in the file name pattern: target") as e:
        naming.check("{target}_{name}")
    assert e.value.template in TEMPLATES
    with pytest.raises(ValueError, match="unknown token"):
        naming.check("{name")


def test_the_same_name_twice_gets_a_number():
    taken = set()
    names = [naming.file_name("{object}", HEADER, f"{i}.fits", i, taken) for i in range(3)]
    assert names == ["M 42", "M 42_2", "M 42_3"]


def test_a_run_writes_where_the_pattern_says(tmp_path):
    rng = np.random.default_rng(0)
    raw = tmp_path / "raw"
    raw.mkdir()
    for i in range(3):
        fits.PrimaryHDU((300 + rng.normal(0, 3, (40, 50))).astype(np.float32),
                        fits.Header({"IMAGETYP": "BIAS"})).writeto(raw / f"b{i}.fits")  # fmt: skip
    for i in range(2):
        light = fits.Header(HEADER | {"EXPTIME": 5.0})
        fits.PrimaryHDU((800 + rng.normal(0, 10, (40, 50))).astype(np.float32), light).writeto(raw / f"l{i}.fits")
    scan = execute("calibration.scan", {"folder": str(raw)}, {}, Ctx())
    inputs = {"frames": scan["frames"], "output_dir": str(tmp_path / "cal")}
    out = execute("calibration.run", inputs, {"name_pattern": "{night}/{object}/{name}_cal"}, Ctx())
    folder = tmp_path / "cal" / "2026-12-09" / "M 42"
    assert sorted(out["calibrated"]) == [str(folder / "l0_cal.fits"), str(folder / "l1_cal.fits")]
    assert all((folder / f"l{i}_cal.fits").exists() for i in range(2))
    with pytest.raises(ValueError, match="unknown token"):
        execute("calibration.run", inputs, {"name_pattern": "{nite}"}, Ctx())
