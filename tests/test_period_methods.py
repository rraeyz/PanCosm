"""PER-3: the methods advised for each kind of light curve recover its period from nightly, gappy data."""

import numpy as np
import pytest

from astrowb.timeseries import methods, period

P = 0.6123


def nightly(rng, n=250, nights=30):
    return np.sort(rng.integers(0, nights, n) + 0.3 + rng.uniform(0, 0.3, n))  # 7 hours a night


def sine(t):
    return np.sin(2 * np.pi * t / P)


def sawtooth(t):  # RR Lyrae-like: a fast rise, a slow decline
    ph = (t / P) % 1
    return np.where(ph < 0.15, ph / 0.15, 1 - (ph - 0.15) / 0.85)


def algol(t):  # a 40 % primary and a 10 % secondary, each 3 % of the cycle wide
    ph = (t / P + 0.5) % 1 - 0.5
    sec = (ph + 1) % 1 - 0.5
    return 1 - 0.4 * np.exp(-0.5 * (ph / 0.03) ** 2) - 0.1 * np.exp(-0.5 * (sec / 0.03) ** 2)


ADVISED = {  # the methods the guide advises for each shape (conditional entropy picks half an Algol's period)
    "sine": (sine, 0.3, ("gls", "aovmh", "conditional_entropy", "pdm", "pdm_covers", "jurkevich", "dcdft")),
    "sawtooth": (sawtooth, 0.1, ("gls", "aovmh", "conditional_entropy", "pdm", "pdm_covers", "jurkevich", "dcdft")),
    "algol": (algol, 0.01, ("aovmh", "string_length", "pdm", "pdm_covers", "jurkevich")),
}
FUNCS = {"pdm": period.pdm, "pdm_covers": methods.pdm}  # the step's names


@pytest.mark.slow
@pytest.mark.parametrize("shape", list(ADVISED))
def test_the_advised_methods_find_the_period(shape):
    curve, noise, advised = ADVISED[shape]
    for name in advised:
        func = FUNCS.get(name) or getattr(methods, name)
        found = 0
        for seed in range(12):  # light: these run beside timing tests on CI
            rng = np.random.default_rng(seed)
            t = nightly(rng)
            best = func(t, curve(t) + rng.normal(0, noise, t.size), p_min=0.2, p_max=5)[2]
            found += abs(best / P - 1) < 0.005
        assert found >= 11, (shape, name, found)  # ≥ 90 % of 12


def test_statistics_from_their_papers_on_small_data():
    t = np.linspace(0, 10, 200)
    y = np.sin(2 * np.pi * t / 2.5)
    tt, yy, w = methods._prepare(t, y)
    f = np.array([1 / 2.5, 1 / 3.7])
    sl = methods._sl_power(tt, yy, f)
    assert sl[0] > 0.99 and sl[1] < 0.5  # Lafler–Kinman: neighbours in phase alike only at the period
    ce = methods._ce_power(tt, yy, f)
    assert ce[0] > ce[1]
    aov = methods._aovmh_power(tt, yy, w, f, 2)
    assert aov[0] > 1e6 and aov[1] < 100  # a noise-free sine: the residual vanishes at its period


def test_pdm_jurkevich_and_dcdft_from_their_papers():
    t = np.sort(np.random.default_rng(3).uniform(0, 20, 400))
    tt, yy, w = methods._prepare(t, sawtooth(t))
    f = np.array([1 / P, 1 / 0.77])
    for power in (methods._pdm_power(tt, yy, f), methods._jurkevich_power(tt, yy, f)):
        assert power[0] > 0.9 and power[1] < 0.1  # θ and V_m² / V²: the ramp inside ten bins only, at the period
    fine = methods._pdm_power(tt, yy, f, n_bins=100), methods._jurkevich_power(tt, yy, f, n_bins=100)
    assert min(p[0] for p in fine) > 0.995  # narrow bins: a noise-free fold has no scatter left
    y = 0.4 + 2 * np.sin(2 * np.pi * t / 2.5 + 1)
    tt, yy, w = methods._prepare(t, y, np.full(t.size, 0.1))
    dc = methods._dcdft_power(tt, yy, w, np.array([1 / 2.5, 1 / 3.7]))
    assert dc[0] == pytest.approx(1, abs=1e-9) and dc[1] < 0.2  # the fitted sinusoid holds all the variance
    from astropy.timeseries import LombScargle  # the same least-squares fit: GLS with a floating mean

    noisy = yy + np.random.default_rng(4).normal(0, 1, t.size)
    e = np.random.default_rng(5).uniform(0.5, 2, t.size)
    f = np.linspace(0.05, 2, 50)
    gls = LombScargle(tt, noisy, e).power(f)
    assert methods._dcdft_power(tt, noisy, 1 / e**2, f) == pytest.approx(gls, rel=1e-6, abs=1e-9)


def test_the_period_step_runs_every_method():
    from types import SimpleNamespace

    from astrowb.engine.steps import execute

    ctx = SimpleNamespace(progress=lambda *a: None, check=lambda: None)
    rng = np.random.default_rng(1)
    t = nightly(rng)
    y = sawtooth(t) + rng.normal(0, 0.05, t.size)
    for method in ("gls", "aovmh", "conditional_entropy", "string_length", "pdm_covers", "jurkevich", "dcdft"):
        out = execute("timeseries.period", {"time": list(t), "flux": list(y)}, {"method": method, "p_max": 5.0}, ctx)
        assert abs(out["best"] / P - 1) < 0.005, method


def test_falc_and_acf_find_a_sine():
    rng = np.random.default_rng(7)
    t = nightly(rng)
    best = methods.falc(t, sine(t) + rng.normal(0, 0.3, t.size), p_min=0.2, p_max=5)[2]
    assert abs(best / P - 1) < 0.005  # not k · P: those fit as well with spare harmonics
    t = np.sort(rng.uniform(0, 30, 250))  # the ACF needs data round the clock: nightly gaps blank most lags
    y = np.sin(2 * np.pi * t / 4.03) + rng.normal(0, 0.3, t.size)
    periods, power, best = methods.acf(t, y, p_min=0.2, p_max=10)
    assert abs(best / 4.03 - 1) < 0.02 and power.max() <= 1 and power[-1] == 0  # the lobe at lag 0 is no period


def test_acf_on_a_spotted_star():
    rng = np.random.default_rng(8)
    t = np.arange(0, 30, 0.03)
    grow, fade = 1 + 0.5 * np.sin(2 * np.pi * t / 23), np.exp(-t / 25)  # two spots evolving over the month
    y = grow * np.sin(2 * np.pi * t / 6.2) + 0.6 * fade * np.sin(4 * np.pi * t / 6.2 + 1) + rng.normal(0, 0.2, t.size)
    assert abs(methods.acf(t, y, p_min=0.2)[2] / 6.2 - 1) < 0.03


def test_the_step_runs_acf_falc_and_refuses_multiband_without_bands():
    import json
    from types import SimpleNamespace

    from astrowb.engine.steps import execute
    from astrowb.photometry.steps import MULTIBAND_NEEDS

    ctx = SimpleNamespace(progress=lambda *a: None, check=lambda: None)
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 30, 250))
    y = np.sin(2 * np.pi * t / 4.03) + rng.normal(0, 0.1, t.size)
    bands = ["V"] * 125 + ["B"] * 125
    for method, extra in (("acf", {}), ("falc", {}), ("falc", {"point_bands": bands})):
        inputs = {"time": list(t), "flux": list(y + 0.5 * (np.array(bands) == "B")), **extra}
        out = execute("timeseries.period", inputs, {"method": method, "p_max": 10.0}, ctx)
        assert abs(out["best"] / 4.03 - 1) < 0.02, method
        json.dumps(out)
    with pytest.raises(ValueError, match=MULTIBAND_NEEDS):
        execute("timeseries.period", {"time": list(t), "flux": list(y)}, {"method": "multiband"}, ctx)
