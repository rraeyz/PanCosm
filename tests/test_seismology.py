"""PER-14: νmax and Δν of a synthetic red giant, the scaling relations for the Sun."""

import numpy as np
import pytest

from astrowb.timeseries import seismology as sz


def red_giant(numax=100.0, dnu=9.0, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(0, 200, 30 / 1440)  # 200 days, 30-min cadence
    ts = t * 86400
    y = np.zeros(t.size)
    for n in range(4, 20):
        for ell, shift in ((0, 0.0), (1, 0.5), (2, -0.12)):
            nu = (n + 1.4 + shift) * dnu  # ε = 1.4
            amp = 60 * np.exp(-0.5 * ((nu - numax) / (0.66 * numax**0.88 / 2.355)) ** 2) * (1, 1.3, 0.7)[ell]
            # finite lifetimes: a few close frequencies with random phases
            for d in rng.normal(0, 0.05, 3):
                y += amp / np.sqrt(3) * np.sin(2 * np.pi * (nu + d) * 1e-6 * ts + rng.uniform(0, 2 * np.pi))
    y += 80 * rng.normal(size=t.size)  # white noise, ppm
    return t, 1 + 1e-6 * y


def test_numax_dnu_and_scaling():
    t, flux = red_giant()
    f, p = sz.psd(t, flux, f_max=280)
    var = np.var((flux - 1) * 1e6)
    assert np.sum(p) * np.median(np.diff(f)) == pytest.approx(var, rel=1e-5)  # Parseval
    nu = sz.numax(f, p, 20, 250)
    assert nu == pytest.approx(100.0, rel=0.03)
    assert sz.dnu(f, p, nu) == pytest.approx(9.0, rel=0.03)
    assert sz.scaling(3090.0, 135.1, 5777.0) == pytest.approx((1.0, 1.0))


def test_background_fit_recovers_a_known_background():
    f = np.arange(0.1, 280, 0.058)  # a 200-day set
    truth = dict(a=[200.0, 180.0], b=[28.0, 90.0], white=10.0, height=60.0, nu_max=100.0, sigma=12.0)
    model = sz.background_model(f, **truth)
    p = model * np.random.default_rng(0).chisquare(2, f.size) / 2  # χ²₂ scatter around the limit spectrum
    r = sz.fit_background(f, p)
    want = {"a1": 200, "a2": 180, "b1": 28, "b2": 90, "white": 10, "height": 60, "nu_max": 100, "sigma": 12}
    for k, v in want.items():
        assert abs(r[k] - v) < 3 * r[k + "_err"], k
    assert r["b1"] == pytest.approx(28, rel=0.1) and r["b2"] == pytest.approx(90, rel=0.1)
    assert len(r["model"]) == f.size and all(isinstance(r[k], float) for k in want)


def test_background_fit_of_white_noise_finds_no_component():
    f = np.arange(0.1, 280, 0.058)
    p = 10 * np.random.default_rng(5).chisquare(2, f.size) / 2
    r = sz.fit_background(f, p)
    assert r["a1"] < 3 * r["a1_err"] and r["a2"] < 3 * r["a2_err"]
    assert abs(r["white"] - 10) < 3 * r["white_err"]
    assert np.mean(r["model"]) == pytest.approx(10, rel=0.05)
