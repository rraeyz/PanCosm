"""PER-4: the sampling's own window peaks, the window overlay on the periodogram, S/N of DFT peaks (Breger 1993)."""

import numpy as np

from astrowb.timeseries import significance


def _nightly(rng, n=400, nights=40):
    """n points over `nights` nights, 6 h of each night observed."""
    return np.sort(rng.integers(0, nights, n) + rng.uniform(0, 0.25, n))


def test_nightly_sampling_has_its_window_peak_at_one_per_day():
    t = _nightly(np.random.default_rng(1))
    grid = np.arange(0.2, 5, 1 / (10 * np.ptp(t)))
    peaks = significance.window_peaks(t, grid)
    assert abs(peaks[0]["frequency"] - 1.0) < 1 / np.ptp(t) and peaks[0]["amplitude"] > 0.5


def test_the_overlay_peaks_at_the_best_frequency(qtbot):
    from astrowb.ui.period_page import PeriodPage

    rng = np.random.default_rng(2)
    t = _nightly(rng)
    page = PeriodPage()
    qtbot.addWidget(page)
    page.set_light_curve(t.tolist(), (np.sin(2 * np.pi * 2.7 * t) + rng.normal(0, 0.3, t.size)).tolist(), "test")
    periods = 1 / np.arange(0.1, 6, 1 / (10 * np.ptp(t)))
    power = np.exp(-(((1 / periods - 2.7) * np.ptp(t)) ** 2))
    page.show_result({"best": 1 / 2.7, "periods": periods.tolist(), "power": power.tolist()})
    page.show_window.setChecked(True)
    (line,) = [s for p in page.plot.figure.panels for s in p.series if s.name.startswith("spectral window")]
    assert abs(1 / line.x[np.argmax(line.y)] - 2.7) < 1 / np.ptp(t) and np.isclose(line.y.max(), 1, atol=0.02)
    page.show_window.setChecked(False)
    assert not [s for p in page.plot.figure.panels for s in p.series if s.name.startswith("spectral window")]


def _snr_of_top_peak(t, y):
    from astropy.timeseries import LombScargle

    freqs = np.arange(0.05, 10, 1 / (10 * np.ptp(t)))
    power = LombScargle(t, y).power(freqs)
    return significance.peak_snrs(t, y, 1 / freqs, power, 1)[0]


def test_snr_of_a_sinusoid_matches_the_noise_level():
    sigma, n, snrs = 0.05, 500, []
    # white noise σ gives a mean DFT amplitude √(π / N) σ (Rayleigh): choose A for S/N 8
    amp = 8 * np.sqrt(np.pi / n) * sigma
    for seed in range(10):  # one realisation scatters by about 12 % (the fitted amplitude has noise too)
        rng = np.random.default_rng(seed)
        t = np.sort(rng.uniform(0, 30, n))
        snrs.append(_snr_of_top_peak(t, amp * np.sin(2 * np.pi * 3.7 * t) + rng.normal(0, sigma, n)))
    assert abs(np.mean(snrs) - 8) / 8 < 0.2 and abs(np.median(snrs) - 8) / 8 < 0.2


def test_pure_noise_rarely_passes_snr_four():
    t = np.sort(np.random.default_rng(4).uniform(0, 30, 300))
    passed = sum(_snr_of_top_peak(t, np.random.default_rng(s).normal(0, 1, t.size)) >= 4 for s in range(50))
    assert passed <= 2  # ≥ 95 % of 50
