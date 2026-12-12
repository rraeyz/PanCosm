"""Rotation and flares (plans/period.md PER-15).

Rotation by the autocorrelation function (McQuillan, Aigrain & Mazeh 2013, MNRAS 432, 1203): the curve on a
regular grid (gaps as zeros after the mean), its ACF smoothed by a Gaussian of 56 % of the grid… scaled to the
lag, the first local maximum taken, and refined as the median spacing of the first peaks (several rotations
together: robust against a stronger half-period peak).

Flares: after a running median removes the rotation, a run of at least `n_points` consecutive points above
`n_sigma` robust σ; each flare's start, peak, end and equivalent duration ∫ (F / F_quiet − 1) dt.

Flare energies (Hawley et al. 2014, ApJ 797, 121, §2.2–2.3, after Gershberg 1972): the equivalent duration is "the
fractional flux integrated over the flare duration", ED = ∫ (F − F_q) / F_q dt; "multiplying it by the quiescent
luminosity of the star in the [observed] bandpass gives the flare energy" in that band, E = ED × L_q.
"""

import numpy as np

from ..core.citations import cites


def acf(t, y, step=None):
    """(lags, ACF) on a regular grid of the data's median cadence."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    step = step or np.median(np.diff(np.sort(t)))
    grid = np.arange(t.min(), t.max() + step, step)
    filled = np.zeros(grid.size)
    idx = np.clip(np.round((t - t.min()) / step).astype(int), 0, grid.size - 1)
    filled[idx] = y - np.mean(y)
    mask = np.zeros(grid.size)
    mask[idx] = 1
    n = 1 << int(np.ceil(np.log2(2 * grid.size)))
    num = np.fft.irfft(np.abs(np.fft.rfft(filled, n)) ** 2, n)[: grid.size]
    den = np.fft.irfft(np.abs(np.fft.rfft(mask, n)) ** 2, n)[: grid.size]
    out = np.where(den > 0.25 * den[0], num / np.maximum(den, 1e-12), 0.0)
    return np.arange(grid.size) * step, out / out[0]


def acf_period(t, y, max_lag=None):
    """The rotation period from the ACF's peaks (None when it shows none)."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks

    lags, r = acf(t, y)
    if max_lag:
        keep = lags <= max_lag
        lags, r = lags[keep], r[keep]
    smooth = gaussian_filter1d(r, max(len(r) / 200, 1.0))
    peaks, props = find_peaks(smooth, prominence=0.05)
    if not len(peaks):
        return None
    first = lags[peaks[0]]
    # a stronger second peak at about twice the first: the first was a half-period (two spots)
    if len(peaks) > 1 and abs(lags[peaks[1]] / first - 2) < 0.2 and smooth[peaks[1]] > 1.2 * smooth[peaks[0]]:
        first = lags[peaks[1]]
    ratio = lags[peaks[:6]] / first
    near = (np.round(ratio) >= 1) & (np.abs(ratio - np.round(ratio)) < 0.15)  # the rotation's own multiples only
    multiples = lags[peaks[:6]][near] / np.round(ratio[near])
    return float(np.median(multiples))


@cites("hawley2014")
def equivalent_duration(t, flux, start, end, quiescent, flux_err=None):
    """(ED, its error or None): the trapezoid integral of (F − F_q) / F_q over start ≤ t ≤ end, in t's unit.

    quiescent is a number or one value per point. The trapezoid is a weighted sum Σ w_i F_i / F_q,i, so with
    independent flux errors σ_i the error is √Σ (w_i σ_i / F_q,i)²; the quiescent level is taken as exact.
    """
    t, flux = np.asarray(t, float), np.asarray(flux, float)
    sel = (t >= start) & (t <= end)
    tt, q = t[sel], np.broadcast_to(np.asarray(quiescent, float), t.shape)[sel]
    w = np.zeros(tt.size)
    w[:-1] += np.diff(tt) / 2
    w[1:] += np.diff(tt) / 2
    ed = float(np.sum(w * (flux[sel] / q - 1)))
    if flux_err is None:
        return ed, None
    err = np.broadcast_to(np.asarray(flux_err, float), t.shape)[sel]
    return ed, float(np.sqrt(np.sum((w * err / q) ** 2)))


@cites("hawley2014")
def flare_energy(ed, l_quiescent):
    """E = ED × L_q: ED in seconds and L_q the star's quiescent luminosity in the same band (erg/s) give erg."""
    return float(ed) * float(l_quiescent)


def flares(t, y, n_sigma=3.0, n_points=3, window=None, flux_err=None, l_quiescent=None, seconds_per_unit=86400.0):
    """[{"start", "peak", "end", "amplitude", "ed", "ed_err"}] (ed: equivalent duration in the time unit).

    With l_quiescent (erg/s, the caller's) each flare also gets "energy" and "energy_err" (erg; L_q's own error is
    not propagated); seconds_per_unit turns t's unit into seconds (days by default).
    """
    from .clean import trend

    t, y = np.asarray(t, float), np.asarray(y, float)
    window = window or 20 * np.median(np.diff(t)) * 3
    quiet = trend(t, y, "median", window)
    rel = y / quiet - 1
    sd = 1.4826 * np.median(np.abs(rel - np.median(rel)))
    above = rel > n_sigma * sd
    out, i = [], 0
    while i < len(t):
        if not above[i]:
            i += 1
            continue
        j = i
        while j < len(t) and above[j]:
            j += 1
        if j - i >= n_points:
            a, b = max(i - 1, 0), min(j, len(t) - 1)
            seg = slice(a, b + 1)
            k = a + int(np.argmax(rel[seg]))
            ed, ed_err = equivalent_duration(t, y, t[a], t[b], quiet, flux_err)
            f = {"start": t[a], "peak": t[k], "end": t[b], "amplitude": float(rel[k]), "ed": ed, "ed_err": ed_err}
            if l_quiescent is not None:
                f["energy"] = flare_energy(ed * seconds_per_unit, l_quiescent)
                f["energy_err"] = None if ed_err is None else flare_energy(ed_err * seconds_per_unit, l_quiescent)
            out.append(f)
        i = j
    return out
