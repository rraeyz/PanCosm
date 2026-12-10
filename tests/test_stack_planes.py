"""CAL-16: the stack carries VAR and DQ when its frames do (exact for a mean, NODATA where nothing was kept)."""

import numpy as np
from astropy.io import fits

from astrowb.calibration import masters, stacking
from astrowb.core import planes
from astrowb.photometry import planes_use

NY, NX, VAR = 20, 24, 4.0


def _frames(tmp_path, with_planes=True, n=5, cosmic=None):
    rng = np.random.default_rng(1)
    paths = []
    for i in range(n):
        img = 100 + rng.normal(0, 2, (NY, NX))
        dq = np.zeros((NY, NX), np.uint8)
        if cosmic and i == 0:
            img[cosmic] += 5000
            dq[cosmic] = planes.COSMIC
        f = planes.Frame(img, np.full((NY, NX), VAR), dq, {"FILTER": "V"})
        p = tmp_path / f"f{i}.fits"
        if with_planes:
            planes.write(p, f)
        else:
            fits.PrimaryHDU(img.astype(np.float32), fits.Header({"FILTER": "V"})).writeto(p)
        paths.append(p)
    return paths


def _stack(paths, **kw):
    kw = {"offsets": [(0.0, 0.0)] * len(paths), "rejection": "none"} | kw
    return stacking.stack(paths, with_planes=True, **kw)


def test_mean_without_rejection_divides_the_variance_by_n(tmp_path):
    img, cnt, header, (var, dq) = _stack(_frames(tmp_path))
    assert np.allclose(var, VAR / 5) and not dq.any()
    out = stacking.save_stack(tmp_path / "s.fits", img, cnt, header, (var, dq))
    with fits.open(out) as h:
        assert [x.name for x in h][1:] == ["SCI", "VAR", "DQ", "COVERAGE"]
    assert np.allclose(planes_use.read(out)[0], VAR / 5)
    assert np.allclose(masters.load(out)[0], img, atol=1e-3)  # the readers find SCI


def test_rejected_cosmic_pixel_has_variance_of_four_frames_and_no_flag(tmp_path):
    c = (7, 9)
    img, _, _, (var, dq) = _stack(_frames(tmp_path, cosmic=c), rejection="minmax", low=0, high=1)
    assert np.isclose(var[c], VAR / 4) and np.isclose(var[0, 0], VAR / 4)  # one highest value dropped everywhere
    img, _, _, (var, dq) = _stack(_frames(tmp_path, cosmic=c), rejection="sigma")
    assert np.isclose(var[c], VAR / 4) and dq[c] == 0  # the cosmic is not in the stack, so not in its DQ


def test_nodata_where_every_frame_is_rejected(tmp_path):
    paths = _frames(tmp_path)
    img, cnt, _, (var, dq) = _stack(paths[:1], offsets=[(2.0, 0.0)])  # shifted: the last two columns are empty
    assert (dq[:, -2:] == planes.NODATA).all() and (dq[:, :-2] == 0).all() and np.isnan(var[:, -2:]).all()


def test_common_dq_bits_only(tmp_path):
    paths = _frames(tmp_path)
    for k, p in enumerate(paths):
        with fits.open(p, mode="update") as h:
            h["DQ"].data[3, 3] = planes.SATURATED
            h["DQ"].data[4, 4] = planes.SATURATED if k else 0
    _, _, _, (_, dq) = _stack(paths)
    assert dq[3, 3] == planes.SATURATED and dq[4, 4] == 0


def test_integer_shift_variance_is_exact_and_fraction_uses_squared_weights(tmp_path):
    paths = _frames(tmp_path, n=2)
    _, _, _, (var, _) = _stack(paths, offsets=[(0.0, 0.0), (0.5, 0.0)])
    assert np.isclose(var[5, 5], (VAR + VAR * 0.5) / 4)  # frame 2: weights 0.5 / 0.5 -> 0.5 VAR


def test_plain_frames_give_todays_single_hdu(tmp_path):
    paths = _frames(tmp_path, with_planes=False)
    img, cnt, header, extra = _stack(paths)
    assert extra is None
    out = stacking.save_stack(tmp_path / "s.fits", img, cnt, header, extra)
    with fits.open(out) as h:
        assert [x.name for x in h] == ["PRIMARY", "COVERAGE"]


# CAL-13 item 3: shifted frames with known noise, the DQ through the shifts, inverse-variance weights

SIG, SHIFTS = 3.0, [(0, 0), (1, 0), (0, 2), (2, 1), (1, 1)]


def _shifted(tmp_path, sigmas=(SIG,) * 5, size=120, flag_all=None, flag_one=None, var=True):
    """Frames of a constant sky with Gaussian noise; frame i's pixel (x + dx, y + dy) sees the sky at (x, y)."""
    rng = np.random.default_rng(7)
    paths = []
    for i, (s, (dx, dy)) in enumerate(zip(sigmas, SHIFTS, strict=True)):
        dq = np.zeros((size, size), np.uint8)
        for where, every in ((flag_all, True), (flag_one, False)):
            if where and (every or i == 0):
                dq[where[1] + dy, where[0] + dx] = planes.SATURATED
        img = 500 + rng.normal(0, s, (size, size))
        p = tmp_path / f"s{i}.fits"
        planes.write(p, planes.Frame(img, np.full((size, size), s * s) if var else None, dq, {}))
        paths.append(p)
    return paths


def test_shifted_mean_variance_is_sigma2_over_n_and_matches_the_scatter(tmp_path):
    img, _, _, (var, dq) = _stack(_shifted(tmp_path), offsets=SHIFTS)
    inner = (slice(0, -2), slice(0, -2))  # every frame covers it
    assert abs(np.median(var[inner]) / (SIG**2 / 5) - 1) < 0.05
    assert abs(np.std(img[inner]) / np.sqrt(np.median(var[inner])) - 1) < 0.10
    assert (dq[inner] == 0).all()


def test_dq_bits_kept_only_where_every_frame_flagged_and_nodata_beyond_coverage(tmp_path):
    paths = _shifted(tmp_path, size=30, flag_all=(10, 10), flag_one=(5, 5))
    _, cnt, _, (_, dq) = _stack(paths, offsets=SHIFTS)
    assert dq[10, 10] == planes.SATURATED and dq[5, 5] == 0
    assert (dq[cnt > 0] & planes.NODATA == 0).all()  # frame 0 (no shift) covers every pixel
    _, _, _, (_, dq) = _stack(paths[:1], offsets=[(3.0, 0.0)])
    assert (dq[:, -3:] == planes.NODATA).all()


def test_plain_frames_stack_bit_identical_to_the_old_path(tmp_path):
    paths = _frames(tmp_path, with_planes=False)
    kw = {"offsets": [(0.0, 0.0), (1.0, 0.0), (0.5, 0.5), (0.0, 1.0), (2.0, 1.0)], "rejection": "sigma"}
    new, cnt_new, _, extra = stacking.stack(paths, with_planes=True, **kw)
    old, cnt_old, _ = stacking.stack(paths, **kw)
    assert extra is None and np.array_equal(new, old, equal_nan=True) and np.array_equal(cnt_new, cnt_old)
    ivar, _, header = stacking.stack(paths, weighting="inverse_variance", **kw)  # no VAR: equal weights, said
    assert np.array_equal(ivar, old, equal_nan=True)
    assert any("inverse-variance weights not used" in str(h) for h in header["HISTORY"])


def test_a_mix_of_frames_with_and_without_var_writes_no_var_and_says_so(tmp_path):
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    paths = _frames(tmp_path / "a", n=3) + _frames(tmp_path / "b", with_planes=False, n=5)[3:]
    plain, _, _ = stacking.stack(paths, offsets=[(0.0, 0.0)] * 5, rejection="none")
    img, _, header, extra = _stack(paths)
    assert np.array_equal(img, plain, equal_nan=True) and (extra is None or extra[0] is None)
    assert any("VAR not written" in str(h) for h in header["HISTORY"])


def test_inverse_variance_weights_give_one_over_the_summed_weights_and_less_noise(tmp_path):
    sigmas = (2.0, 2.0, 6.0, 6.0, 6.0)
    paths = _shifted(tmp_path, sigmas=sigmas)
    inner = (slice(0, -2), slice(0, -2))
    img, _, header, (var, _) = _stack(paths, offsets=SHIFTS, weighting="inverse_variance")
    expect = 1 / sum(1 / s**2 for s in sigmas)
    assert np.allclose(var[inner], expect, rtol=1e-5) and header["STACKWGT"] == "inverse_variance"
    assert abs(np.std(img[inner]) / np.sqrt(expect) - 1) < 0.10
    equal, _, _, (var_eq, _) = _stack(paths, offsets=SHIFTS)
    assert np.std(img[inner]) < 0.8 * np.std(equal[inner])
    assert np.allclose(var_eq[inner], sum(s**2 for s in sigmas) / 25, rtol=1e-5)
    default, _, _ = stacking.stack(paths, offsets=SHIFTS, rejection="none")
    assert np.array_equal(default, equal, equal_nan=True)  # the default is unchanged
