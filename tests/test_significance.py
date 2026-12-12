"""PER-4: aliases labelled, false-alarm probabilities that keep their promise, frequency errors that match."""

import numpy as np
from astropy.timeseries import LombScargle

from astrowb.timeseries import methods
from astrowb.timeseries import significance as sg

P = 0.3719


def nightly(rng, n=200, nights=40):
    return np.sort(rng.integers(0, nights, n) + 0.3 + rng.uniform(0, 0.3, n))


def test_the_daily_aliases_are_labelled_and_the_true_peak_ranked_first():
    first = 0
    for seed in range(20):
        rng = np.random.default_rng(seed)
        t = nightly(rng)
        y = 0.1 * np.sin(2 * np.pi * t / P) + rng.normal(0, 0.1, t.size)
        periods, power, _best = methods.gls(t, y, p_min=0.1, p_max=5)
        rows = sg.peak_table(periods, power, t)
        first += abs(rows[0]["period"] / P - 1) < 0.01
        if seed == 0:
            assert "alias by 1 d⁻¹ of peak 1" in [r["note"] for r in rows[1:3]]
    assert first >= 18  # ≥ 90 %


def test_the_analytic_one_percent_level_is_exceeded_one_percent_of_the_time():
    exceed = 0
    for seed in range(400):
        rng = np.random.default_rng(seed)
        t = np.sort(rng.uniform(0, 30, 150))
        y = rng.normal(0, 1, 150)
        f = np.linspace(1 / 15, 5, 4000)
        exceed += sg.fap_baluev(t, y, None, float(LombScargle(t, y).power(f).max()), 1 / 15, 5) < 0.01
    assert 0.0025 <= exceed / 400 <= 0.025


def test_shuffled_and_analytic_fap_agree_within_two():
    rng = np.random.default_rng(1)  # a peak at about the 1 % level
    t = np.sort(rng.uniform(0, 30, 150))
    y = 0.6 * np.sin(2 * np.pi * t / 1.7) + rng.normal(0, 1, 150)
    f = np.linspace(1 / 15, 5, 3000)

    def search(tt, yy):
        p = LombScargle(tt, yy).power(f)
        return 1 / f, p, 1 / f[int(np.argmax(p))]

    best = float(search(t, y)[1].max())
    analytic = sg.fap_baluev(t, y, None, best, 1 / 15, 5)
    shuffled = sg.fap_shuffled(t, y, search, best, n=400)
    assert 0.005 < analytic < 0.3 and 0.5 < shuffled / analytic < 2


def test_frequency_error_matches_the_scatter():
    f0, amp, noise = 1 / P, 0.05, 0.05
    found = []
    for seed in range(200):
        rng = np.random.default_rng(seed)
        t = np.sort(rng.uniform(0, 20, 300))
        y = amp * np.sin(2 * np.pi * f0 * t) + rng.normal(0, noise, t.size)
        f = np.linspace(f0 - 0.02, f0 + 0.02, 4001)
        found.append(f[int(np.argmax(LombScargle(t, y).power(f)))])
    expected = sg.frequency_error(np.linspace(0, 20, 300), amp, noise)
    assert 0.8 < np.std(found) / expected < 1.2


def test_baran_koen_threshold_reproduces_the_paper():
    assert abs(sg.bk_threshold(19440) - 5.037) < 0.01  # Table 1: one sector, 120 s
    assert abs(sg.bk_threshold(864) - 4.54) < 0.01  # §4: one sector, 5-21 c/d


def test_baran_koen_threshold_keeps_its_false_alarm_rate():
    exceed, n = 0, 300
    t = np.arange(400) * 0.02  # even sampling, Nyquist 25 c/d
    f = np.arange(1, 5 * 400 // 2) / (5 * np.ptp(t))  # up to Nyquist, 5x oversampled
    for seed in range(n):
        y = np.random.default_rng(seed).normal(0, 1, t.size)
        out = sg.peak_snrs_bk(t, y, 1 / f, LombScargle(t, y).power(f), 1, fap=0.05)
        exceed += out["snr"][0] > out["threshold"]
    assert 0.015 <= exceed / n <= 0.085


def test_sde_formula_and_a_transit_stands_out():
    assert sg.sde([0, 0, 0, 4]) == (4 - 1) / np.std([0, 0, 0, 4])
    from astrowb.timeseries import period

    rng = np.random.default_rng(0)
    t = np.sort(rng.uniform(0, 30, 1500))
    noise = rng.normal(0, 1e-3, t.size)
    transit = noise - 5e-3 * ((t % 2.7) < 0.1)
    sdes = [sg.sde(np.sqrt(period.bls(t, y, p_min=1, p_max=10)[1])) for y in (noise, transit)]
    assert sdes[0] < 6 < sdes[1]  # noise alone stays below the usual BLS thresholds (6-7)


def test_bootstrap_frequency_error_matches_the_scatter():
    from astrowb.timeseries.frequency import improve_all, term

    f0, amp, noise = 1 / P, 0.05, 0.05
    t = np.sort(np.random.default_rng(99).uniform(0, 20, 300))

    def data(seed):
        return amp * np.sin(2 * np.pi * f0 * t) + np.random.default_rng(seed).normal(0, noise, t.size)

    found = [improve_all(t, data(s), [term("F1", f0)], linear_start=True)[0][0]["freq"] for s in range(200)]
    boot = sg.frequency_error_bootstrap(t, data(1000), None, f0)
    assert 0.75 < boot / np.std(found) < 1.25


def test_the_local_noise_follows_red_noise_and_keeps_a_sinusoid():
    from astrowb.timeseries.fourier import dft

    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 100, 2000))
    y = np.cumsum(rng.normal(0, 0.01, t.size)) + rng.normal(0, 0.05, t.size) + 0.05 * np.sin(2 * np.pi * 5.0 * t)
    f = np.linspace(0.02, 10, 5000)
    periods, power = 1 / f, LombScargle(t, y).power(f)
    level = sg.local_noise(f, dft(t, y, f))
    assert np.interp(0.05, f, level) > 3 * np.interp(5.0, f, level)  # the 1/f rise
    peak_periods, _ = sg.period_maxima(periods, power, 10)
    local = sg.peak_snrs_local(t, y, periods, power, 10)
    breger = sg.peak_snrs(t, y, periods, power, 10)
    sinusoid = np.argmin(np.abs(1 / peak_periods - 5.0))
    assert local[sinusoid] > 4
    bumps = [i for i, p in enumerate(peak_periods) if 1 / p < 0.5 and i > 0 and breger[i] > 4]  # below the top peak
    assert bumps and all(local[i] < 4 for i in bumps)
