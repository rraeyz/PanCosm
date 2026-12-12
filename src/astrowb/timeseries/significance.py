"""Is the peak real? (plans/period.md PER-4): the aliases of each peak, its false-alarm probability and the error of
its frequency.

    peaks = peak_table(periods, power, t)        # rank, frequency, period, power, notes ("alias of peak 1 by 1 d⁻¹")
    fap = fap_baluev(t, y, err, power, f_min, f_max)  # LS-type periodograms: Baluev 2008 (MNRAS 385, 1279), via Astropy
    fap = fap_shuffled(t, y, search, best_power) # any method: the share of shuffled light curves that score as high
    sigma_f = frequency_error(t, amplitude, noise)   # Montgomery & O'Donoghue 1999 (DSSN 13, 28)
    sigma_f = frequency_error_bootstrap(t, y, err, f0) # the points resampled, the frequency refitted
    snr = peak_snrs_bk(t, y, periods, power, n)      # {snr, threshold}: Baran & Koen 2021 (AcA 71, 113)
    snr = peak_snrs_local(t, y, periods, power, n)   # over the local (red) noise of the residuals, ±0.05 dex
    s = sde(power)                                   # BLS: Kovács, Zucker & Mazeh 2002 (A&A 391, 369)
    rows = window_peaks(t, grid)                 # the sampling's own peaks: 1 d⁻¹, 1 yr⁻¹, gaps

Frequencies are in cycles per day.
"""

import numpy as np

SAMPLING = {"1 d⁻¹": 1.0, "1 yr⁻¹": 1 / 365.25}  # the windows of ground-based data


def local_peaks(freqs, power, n=8):
    """Indices of the n highest local maxima, highest first."""
    p = np.asarray(power, float)
    inner = np.flatnonzero((p[1:-1] >= p[:-2]) & (p[1:-1] >= p[2:])) + 1
    return inner[np.argsort(p[inner])[::-1][:n]]


def relation(f, g, tolerance):
    """How frequency g follows from f: "alias by 1 d⁻¹" (g = f ± k · window), "harmonic 2f", "subharmonic f/2",
    or None. tolerance in cycles per day (the peak width, about 1 / span)."""
    for name, w in SAMPLING.items():
        for k in (1, 2):
            if abs(abs(g - f) - k * w) < tolerance or abs(g + f - k * w) < tolerance:  # also the reflection at 0
                return f"alias by {name}" if k == 1 else f"alias by {k} × {name}"
    for k in (2, 3, 4):
        if abs(g - k * f) < k * tolerance:
            return f"harmonic {k}f"
        if abs(g - f / k) < tolerance:
            return f"subharmonic f/{k}"
    return None


def peak_table(periods, power, t, n=8):
    """[{rank, frequency, period, power, note}] for the n highest peaks; a peak that follows from a higher one is
    noted ("alias by 1 d⁻¹ of peak 1"), so the first unrelated peaks stand out."""
    freqs = 1 / np.asarray(periods, float)
    order = np.argsort(freqs)
    freqs, power = freqs[order], np.asarray(power, float)[order]
    tolerance = 1.5 / np.ptp(t)
    rows = []
    for rank, i in enumerate(local_peaks(freqs, power, n), 1):
        note = ""
        for earlier in rows:
            why = relation(earlier["frequency"], freqs[i], tolerance)
            if why:
                note = f"{why} of peak {earlier['rank']}"
                break
        rows.append({"rank": rank, "frequency": float(freqs[i]), "period": float(1 / freqs[i]),
                     "power": float(power[i]), "note": note})  # fmt: skip
    return rows


def window_peaks(t, grid, n=5):
    """[{frequency, amplitude}] of the n highest local maxima of the spectral window on grid (amplitude 1 at f = 0),
    highest first: the frequencies at which the sampling alone makes peaks (1 d⁻¹, 1 yr⁻¹, the gaps)."""
    from .fourier import spectral_window

    grid = np.sort(np.asarray(grid, float))
    window = spectral_window(t, grid)
    return [{"frequency": float(grid[i]), "amplitude": float(window[i])} for i in local_peaks(grid, window, n)]


def fap_baluev(t, y, err, power, f_min, f_max):
    """False-alarm probability of a Lomb–Scargle power (Astropy's power normalisation) searched over f_min … f_max."""
    from astropy.timeseries import LombScargle

    ls = LombScargle(np.asarray(t, float), np.asarray(y, float), None if err is None else err)
    return float(ls.false_alarm_probability(power, method="baluev", minimum_frequency=f_min, maximum_frequency=f_max))


def frequency_faps(t, y, freqs, f_max):
    """FAP of each frequency's Lomb–Scargle peak in the data as they are (Baluev 2008, MNRAS 385, 1279; the standard
    normalisation both use), searched over 1 / span … f_max. For a frequency found after others were prewhitened
    this is the FAP of its peak before they were removed (the other terms add to the noise)."""
    from astropy.timeseries import LombScargle

    t, y = np.asarray(t, float), np.asarray(y, float)
    power = LombScargle(t, y).power(np.asarray(freqs, float))
    return [fap_baluev(t, y, None, float(p), 1 / np.ptp(t), f_max) for p in np.atleast_1d(power)]


def period_maxima(periods, power, n):
    """(periods, power) of the n highest local maxima of a periodogram, highest first."""
    p, power = np.asarray(periods, float), np.asarray(power, float)
    order = np.argsort(p)
    p, power = p[order], power[order]
    k = np.flatnonzero((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:])) + 1
    k = k[np.argsort(power[k])[::-1][:n]]
    return p[k], power[k]


def peak_faps(t, y, periods, power, f_max, n):
    """FAP of each of the n highest local maxima (the order of `period_maxima`), as floats; Lomb–Scargle only."""
    peak_periods, _ = period_maxima(periods, power, n)
    return frequency_faps(t, y, (1 / peak_periods).tolist(), f_max) if len(peak_periods) else []


def peak_snrs(t, y, periods, power, n, box=2.0):
    """S/N of each of the n highest local maxima (the order of `period_maxima`), as the Frequencies table gives it
    (Breger et al. 1993): the amplitude of a sinusoid fitted at the peak over the mean amplitude of the residual
    spectrum within +-box/2 c/d of it."""
    from .fourier import dft, evaluate, fourier_fit, noise_at

    t, y = np.asarray(t, float), np.asarray(y, float)
    peak_periods, _ = period_maxima(periods, power, n)
    step = 1 / (4 * np.ptp(t))  # coarser than the Frequencies table's grid: only a local mean is needed
    out = []
    for f in 1 / peak_periods:
        fit = fourier_fit(t, y, [f])
        f0 = fit["freq"][0]
        grid = np.arange(max(f0 - box / 2, step), f0 + box / 2, step)
        out.append(float(fit["amp"][0] / noise_at(grid, dft(t, y - evaluate(fit, t), grid), f0, box)))
    return out


def local_noise(freq, power, width_dex=0.1):
    """The local noise level at each frequency: the running median of the spectrum over ±width_dex/2 in log
    frequency, so it follows a red (1/f) rise. 0.1 dex is our choice. The medians are taken at centres a tenth of
    the width apart and interpolated in log frequency (a median at every point of a fine grid is slow)."""
    f, p = np.asarray(freq, float), np.asarray(power, float)
    order = np.argsort(f)
    logf, p = np.log10(f[order]), p[order]
    centres = np.arange(logf[0], logf[-1] + width_dex / 10, width_dex / 10)
    lo, hi = np.searchsorted(logf, centres - width_dex / 2), np.searchsorted(logf, centres + width_dex / 2)
    medians = np.array([np.median(p[a:b]) if b > a else np.nan for a, b in zip(lo, hi, strict=True)])
    ok = np.isfinite(medians)
    level = np.empty_like(p)
    level[order] = np.interp(logf, centres[ok], medians[ok])
    return level


def peak_snrs_local(t, y, periods, power, n, width_dex=0.1):
    """S/N of each of the n highest local maxima (the order of `period_maxima`) over the local noise: the amplitude
    spectrum at the peak over `local_noise` of the residual amplitude spectrum (the top peak's sinusoid removed, as
    `peak_snrs` removes it) on the searched grid. Red-noise aware: a low-frequency bump of a 1/f spectrum stays low."""
    from .fourier import dft, evaluate, fourier_fit

    t, y = np.asarray(t, float), np.asarray(y, float)
    peak_periods, _ = period_maxima(periods, power, n)
    if not len(peak_periods):
        return []
    grid = np.sort(1 / np.asarray(periods, float))
    fit = fourier_fit(t, y, [1 / peak_periods[0]])
    level = local_noise(grid, dft(t, y - evaluate(fit, t), grid), width_dex)
    f = 1 / peak_periods
    return [float(v) for v in dft(t, y, f) / np.interp(f, grid, level)]


def fap_shuffled(t, y, search, best_power, n=100, seed=0):
    """The share of n light curves with their values shuffled among the times (the sampling kept, any period
    destroyed) whose highest power reaches best_power; search(t, y) → (periods, power, best). The smallest
    reportable value is 1 / (n + 1)."""
    rng = np.random.default_rng(seed)
    hits = sum(np.max(search(t, rng.permutation(y))[1]) >= best_power for _ in range(n))
    return (hits + 1) / (n + 1)


def frequency_error(t, amplitude, noise):
    """σ_f = √(6 / N) σ / (π T A) for a sinusoid of amplitude A in white noise σ over the span T (M&O 1999)."""
    t = np.asarray(t, float)
    return float(np.sqrt(6 / len(t)) * noise / (np.pi * np.ptp(t) * amplitude))


def frequency_error_bootstrap(t, y, err, f0, n=200, seed=0):
    """σ of the frequency refitted (from the fit at f0, weights 1/err²) to n sets of the points drawn with
    replacement."""
    from .frequency import improve_all, term

    t, y = np.asarray(t, float), np.asarray(y, float)
    e = None if err is None else np.asarray(err, float)
    fit, info = improve_all(t, y, [term("F1", f0)], e, linear_start=True)
    rng = np.random.default_rng(seed)
    found = []
    for _ in range(n):
        i = rng.integers(0, t.size, t.size)
        got, _ = improve_all(t[i], y[i], fit, None if e is None else e[i], info["t_ref"])
        found.append(got[0]["freq"])
    return float(np.std(found, ddof=1))


def bk_threshold(n_eff, fap=0.001):
    """The S/N (peak over the median of the amplitude spectrum) that the highest noise peak exceeds with probability
    fap: Baran & Koen 2021 Eq. 5, u_p = (2c/√π) {μ ln N − σ ln[−ln(1 − p)]}^½, μ = 1.05, σ = 1.04,
    c = √(π / (4 ln 2))."""
    c = np.sqrt(np.pi / (4 * np.log(2)))
    return float(2 * c / np.sqrt(np.pi) * np.sqrt(1.05 * np.log(n_eff) - 1.04 * np.log(-np.log1p(-fap))))


def peak_snrs_bk(t, y, periods, power, n, fap=0.001):
    """{"snr": S/N of each of the n highest local maxima (the order of `period_maxima`), "threshold"}, Baran & Koen
    2021 (AcA 71, 113): the amplitude spectrum at the peak over its median on the searched grid, against bk_threshold
    with N_eff = 2 T (f_max − f_min) (their N_p · searched share of the range up to Nyquist, for even sampling)."""
    from .fourier import dft

    t, y = np.asarray(t, float), np.asarray(y, float)
    grid = np.sort(1 / np.asarray(periods, float))
    peak_periods, _ = period_maxima(periods, power, n)
    median = np.median(dft(t, y, grid))
    snr = dft(t, y, 1 / peak_periods) / median if len(peak_periods) else []
    n_eff = 2 * np.ptp(t) * (grid[-1] - grid[0])
    return {"snr": [float(v) for v in snr], "threshold": bk_threshold(n_eff, fap)}


def sde(power):
    """Signal Detection Efficiency, Kovács, Zucker & Mazeh 2002 (A&A 391, 369) Eq. 6: (peak − mean) / standard
    deviation of the spectrum over the frequency band tested."""
    p = np.asarray(power, float)
    p = p[np.isfinite(p)]
    return float((p.max() - p.mean()) / p.std())


def verdict(row, fap=None):
    """The top peak in words (English, translated in the interface)."""
    words = []
    if fap is not None:
        words.append("significant" if fap < 0.001 else "marginal" if fap < 0.01 else "not significant")
        words[-1] += f" (FAP {fap:.2g})"
    if row.get("note"):
        words.append(row["note"])
    else:
        words.append("not an alias of the sampling; its double is also plausible: check the folded curve")
    return "; ".join(words)
