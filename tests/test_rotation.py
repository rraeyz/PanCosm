"""PER-15: rotation periods by the ACF, flares found completely and rarely invented."""

import numpy as np
import pytest

from astrowb.timeseries import rotation as rot


def spotted(seed, period, n_days=27, cadence=0.02):
    rng = np.random.default_rng(seed)
    t = np.arange(0, n_days, cadence)
    t = t[(t < 13) | (t > 14)]  # an orbit gap
    amp = 0.01 * (1 + 0.3 * np.sin(2 * np.pi * t / 40))  # spots evolve
    y = 1 + amp * np.sin(2 * np.pi * t / period) + 0.4 * amp * np.sin(4 * np.pi * t / period + 1)
    return t, y + rng.normal(0, 0.002, t.size)


def test_rotation_periods():
    for seed, p in enumerate((1.7, 3.4, 6.1)):
        t, y = spotted(seed, p)
        assert rot.acf_period(t, y, max_lag=12) == pytest.approx(p, rel=0.05)


def test_flares():
    rng = np.random.default_rng(5)
    t = np.arange(0, 20, 2 / 1440)
    y = 1 + 0.005 * np.sin(2 * np.pi * t / 2.3) + rng.normal(0, 0.001, t.size)
    peaks = np.sort(rng.uniform(0.5, 19.5, 30))
    for p in peaks:  # 6σ and more, a fast rise and an exponential decay
        after = t >= p
        y[after] += rng.uniform(0.006, 0.03) * np.exp(-(t[after] - p) / 0.01)
    found = rot.flares(t, y)
    hit = sum(any(abs(f["peak"] - p) < 0.01 for f in found) for p in peaks)
    false = sum(not any(abs(f["peak"] - p) < 0.01 for p in peaks) for f in found)
    assert hit >= 27 and false <= 0.05 * len(found) + 1
    assert all(f["ed"] > 0 for f in found)


def test_two_spots_half_a_rotation_apart():
    rng = np.random.default_rng(9)
    t = np.arange(0, 27, 0.02)
    p = 4.0
    # the second harmonic strong enough to make a peak at P/2, lower than the one at P: P is taken
    y = 1 + 0.01 * np.sin(2 * np.pi * t / p) + 0.009 * np.sin(4 * np.pi * t / p) + rng.normal(0, 0.001, t.size)
    assert rot.acf_period(t, y, max_lag=12) == pytest.approx(p, rel=0.05)


def template(t, t0=1.0, tp=1.01, amp=0.05, tau=0.02):
    """A linear rise from t0 to tp and an exponential decay: relative flux above 1."""
    rise = (t >= t0) & (t < tp)
    decay = t >= tp
    out = np.zeros(t.size)
    out[rise] = amp * (t[rise] - t0) / (tp - t0)
    out[decay] = amp * np.exp(-(t[decay] - tp) / tau)
    return out


def test_equivalent_duration_of_a_known_flare():
    t = np.arange(0.9, 1.3, 1 / 1440)
    q = 2.0
    flux = q * (1 + template(t))
    end = 1.25
    analytic = 0.05 * 0.01 / 2 + 0.05 * 0.02 * (1 - np.exp(-(end - 1.01) / 0.02))
    ed, err = rot.equivalent_duration(t, flux, 0.99, end, q)
    assert err is None and ed == pytest.approx(analytic, rel=0.01)
    # a quiescent level per point gives the same
    assert rot.equivalent_duration(t, flux, 0.99, end, np.full(t.size, q))[0] == pytest.approx(ed)


def test_equivalent_duration_error_matches_the_scatter():
    rng = np.random.default_rng(3)
    t = np.arange(0.9, 1.3, 2 / 1440)
    clean = 1 + template(t)
    sigma = 0.004 * np.sqrt(clean)  # unequal errors
    eds = [rot.equivalent_duration(t, clean + rng.normal(0, sigma), 0.99, 1.25, 1.0, sigma)[0] for _ in range(200)]
    err = rot.equivalent_duration(t, clean, 0.99, 1.25, 1.0, sigma)[1]
    assert np.std(eds, ddof=1) == pytest.approx(err, rel=0.25)


def test_flare_energy_is_ed_times_luminosity():
    assert rot.flare_energy(4.4, 10**28.5) == pytest.approx(4.4 * 10**28.5)
    rng = np.random.default_rng(1)
    t = np.arange(0, 3, 1 / 1440)
    y = 1 + template(t) + rng.normal(0, 0.001, t.size)
    (f,) = rot.flares(t, y, flux_err=0.001, l_quiescent=1e30)
    assert f["energy"] == pytest.approx(f["ed"] * 86400 * 1e30)
    assert f["energy_err"] == pytest.approx(f["ed_err"] * 86400 * 1e30) and f["ed_err"] > 0
