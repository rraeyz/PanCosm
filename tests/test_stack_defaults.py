"""CAL-5 items 2 and 3 for the stacks: the "auto" rejection (Siril's advice by the number of frames) and the
rejection maps (frames kept, rejected low, rejected high per pixel)."""

from pathlib import Path

import numpy as np
from astropy.io import fits

from astrowb.calibration import combine as cmb
from astrowb.calibration import stacking
from astrowb.calibration.master_method import choose_stack
from astrowb.engine.steps import execute


class Ctx:
    def check(self):
        pass

    def progress(self, *a):
        pass


def _frames(tmp_path, n, hit=None, seed=3):
    rng = np.random.default_rng(seed)
    paths = []
    for i in range(n):
        data = rng.normal(500.0, 5.0, (24, 30)).astype(np.float32)
        if i == hit:
            data[10, 12] = 3e4  # a cosmic ray
        path = tmp_path / f"f{i:02d}.fits"
        fits.PrimaryHDU(data).writeto(path)
        paths.append(str(path))
    return paths


def test_the_stack_chooser_follows_the_rule():
    assert [choose_stack(n) for n in (14, 15, 50, 51)] == ["winsorized", "linear_fit", "linear_fit", "gesd"]


def test_auto_on_twenty_frames_is_linear_fit_and_says_so(tmp_path):
    paths = _frames(tmp_path, 20, hit=7)
    params = {"rejection": "auto", "align": "none"}
    out = execute("stacking.stack", {"images": paths, "output": str(tmp_path / "s.fits")}, params, Ctx())
    assert "linear_fit" in out["rejection"]
    with fits.open(out["stack"]) as hdul:
        assert "linear_fit" in hdul[0].header["STACKMTH"]
        assert abs(hdul[0].data[10, 12] - 500) < 10  # the hit rejected
    assert out["rejection_maps"] == []


def test_a_cosmic_ray_shows_in_the_high_map():
    rng = np.random.default_rng(5)
    stack = rng.normal(100.0, 3.0, (10, 15, 20))
    stack[4, 6, 9] = 5e3
    image, kept, (k, low, high) = cmb.combine(stack, "sigclip", return_maps=True)
    assert high[6, 9] == 1 and low[6, 9] == 0 and k[6, 9] == 9
    assert ((low + high) == 10 - k).all() and (k == kept).all()
    image2, kept2 = cmb.combine(stack, "sigclip")
    assert np.array_equal(image, image2) and np.array_equal(kept, kept2)
    _, _, (k, low, high) = cmb.combine(stack, "minmax", nlow=1, nhigh=2, return_maps=True)
    assert (low == 1).all() and (high == 2).all() and (k == 7).all()  # minmax counts to the side it dropped


def test_the_step_writes_the_maps_and_the_stack_is_unchanged(tmp_path):
    paths = _frames(tmp_path, 12, hit=2)  # IRAF's rms clipping can reject one hit from 11 frames up

    def run(name, **params):
        return execute("stacking.stack", {"images": paths, "output": str(tmp_path / name)}, {"align": "none", **params},
                       Ctx())  # fmt: skip

    plain, mapped = run("a.fits"), run("b.fits", rejection_maps=True)
    assert np.array_equal(fits.getdata(plain["stack"]), fits.getdata(mapped["stack"]))  # the defaults unchanged
    assert [Path(p).name for p in mapped["rejection_maps"]] == ["b_kept.fits", "b_low.fits", "b_high.fits"]
    k, low, high = (fits.getdata(p) for p in mapped["rejection_maps"])
    assert high[10, 12] == 1 and low[10, 12] == 0 and k[10, 12] == 11
    assert ((low + high) == fits.getdata(mapped["stack"], "COVERAGE") - k).all()


def test_linear_fit_in_a_stack_with_partly_covered_pixels():
    rng = np.random.default_rng(8)
    block = rng.normal(100.0, 3.0, (20, 6, 8)).astype(np.float32)
    block[5, 2, 3] = 1e4
    block[:4, 0, :] = np.nan  # four frames do not reach the first row
    keep = stacking.reject(block, "linear_fit", 3.0)
    assert not keep[5, 2, 3] and not keep[:4, 0].any() and keep[4:, 0].mean() > 0.9
