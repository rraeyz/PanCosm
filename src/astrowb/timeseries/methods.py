"""Period-search methods beyond period.py's (plans/period.md PER-3), each from its paper, each returning
(periods, power, best period) with higher power better, like period.lomb_scargle:

- gls: the generalised Lomb–Scargle with a floating mean, weights and n harmonics (Zechmeister & Kürster 2009,
  A&A 496, 577; VanderPlas & Ivezić 2015 for the harmonics) — Astropy's implementation;
- aovmh: multi-harmonic analysis of variance (Schwarzenberg-Czerny 1996, ApJ 460, L107): a Fourier series of n
  harmonics fitted at every frequency, Θ = (N − 2n − 1) · S_model / (2n · S_residual) — for any smooth shape
  (pulsators, eclipsing binaries);
- conditional_entropy: Graham et al. 2013 (MNRAS 434, 2629): the entropy of the magnitudes given the phase in a
  10 × 5 grid of the unit square, lower when the folded curve is thin; power = 1 − H / ln 5 — sparse survey data;
- string_length: Lafler & Kinman 1965: the sum of squared differences of neighbours in phase over the total
  variance (about 2 for no period), power = 1 − Θ / 2 — sharp eclipses, few points; two cycles folded on top of
  each other score the same, so the shortest of k · P within 3 % of the best is taken;
- pdm: Stellingwerf 1978 (ApJ 224, 953): θ = s² / σ², the variance pooled over 10 phase bins in 2 covers over the
  total variance, power = 1 − θ — any shape (period.pdm: 20 bins, no covers, with its GPU twin);
- jurkevich: Jurkevich 1971: the sum of squares about the bin means in 10 phase bins over the sum of squares about
  the mean (V_m² / V²), power = 1 − V_m² / V² — any shape;
- dcdft: Ferraz-Mello 1981 (AJ 86, 619): the date-compensated DFT, 1, cos and sin orthonormalised over the actual
  times (weights from the errors), power = the share of the variance of the fitted sinusoid — pulsators;
- acf: the autocorrelation at lag = period (McQuillan, Aigrain & Mazeh 2013) — spotted stars, continuous data;
- falc: Harris et al. 1989's Fourier fit with a zero point per set, power = its rms scaled to 0..1 — asteroids.
"""

import numpy as np

from ..core.citations import cites
from .period import _refine, search


def _prepare(t, y, err=None):
    order = np.argsort(t)
    t = np.asarray(t, float)[order]
    y = np.asarray(y, float)[order]
    w = np.ones_like(y) if err is None else 1 / np.asarray(err, float)[order] ** 2
    return t - t[0], y, w


@cites("zechmeister2009", "vanderplas2015")
def gls(t, y, err=None, p_min=0.05, p_max=None, nterms=1, oversample=5):
    from astropy.timeseries import LombScargle

    from .period import frequency_grid

    order = np.argsort(t)
    t = np.asarray(t, float)[order]
    t = t - t[0]
    e = None if err is None else np.asarray(err, float)[order]
    p_max = p_max or np.ptp(t) / 2
    ls = LombScargle(t, np.asarray(y, float)[order], e, nterms=nterms)
    freqs = frequency_grid(t, p_min, p_max, 1 / oversample / max(1, nterms))
    power = ls.power(freqs)
    return 1 / freqs, power, _refine(ls.power, freqs, power)


def _aovmh_power(t, y, w, freqs, n):
    out = np.empty(len(freqs))
    sw = np.sqrt(w)
    ym = np.sum(w * y) / np.sum(w)
    total = np.sum(w * (y - ym) ** 2)
    k = np.arange(1, n + 1)
    dof_model, dof_resid = 2 * n, len(y) - 2 * n - 1
    for i, f in enumerate(freqs):
        arg = 2 * np.pi * f * t[:, None] * k
        a = np.column_stack([np.ones_like(t), np.cos(arg), np.sin(arg)]) * sw[:, None]
        coef, *_ = np.linalg.lstsq(a, y * sw, rcond=None)
        resid = np.sum((a @ coef - y * sw) ** 2)
        out[i] = (dof_resid * (total - resid)) / (dof_model * max(resid, 1e-300))
    return out


@cites("schwarzenbergczerny1996")
def aovmh(t, y, err=None, p_min=0.05, p_max=None, n_harmonics=8, oversample=5, budget=2e8):
    """n harmonics resolve eclipses as narrow as about 1 / (2n) of the cycle; k times the period fits as well as
    the period itself whenever its harmonics cover the shape — with gaps its spare harmonics fit some noise and it
    scored up to 9 % higher (sine, nightly data) — so the shortest period whose Θ is at least 0.8 of the best is
    taken (a true half period scored 0.01–0.1 of the period's own on sine, saw-tooth and Algol curves)."""
    t, y, w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2

    def score(f):
        return _aovmh_power(t, y, w, f, n_harmonics)

    res = 1 / (oversample * n_harmonics)
    freqs, power, best = search(t, p_min, p_max, res,
                                lambda i, f: _aovmh_power(t[i], y[i], w[i], f, n_harmonics), budget)  # fmt: skip
    step = res / np.ptp(t)
    best_f = 1 / _fine(score, best, step)
    return 1 / freqs, power, float(1 / _shortest(score, best_f, step, 1 / p_min, n_harmonics, 0.8))


def _ce_power(t, y, freqs, n_phase=10, n_mag=5):
    m = (y - y.min()) / max(np.ptp(y), 1e-300)
    mbin = np.minimum((m * n_mag).astype(int), n_mag - 1)
    out = np.empty(len(freqs))
    for i, f in enumerate(freqs):
        pbin = np.minimum(((t * f) % 1.0 * n_phase).astype(int), n_phase - 1)
        joint = np.bincount(pbin * n_mag + mbin, minlength=n_phase * n_mag).reshape(n_phase, n_mag) / len(t)
        phase = joint.sum(axis=1, keepdims=True)
        ok = joint > 0
        h = np.sum(joint[ok] * np.log(np.broadcast_to(phase, joint.shape)[ok] / joint[ok]))
        out[i] = 1 - h / np.log(n_mag)
    return out


@cites("graham2013")
def conditional_entropy(t, y, err=None, p_min=0.05, p_max=None, oversample=3, budget=2e8):
    t, y, _w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2
    res = 1 / (10 * oversample)
    freqs, power, best = search(t, p_min, p_max, res, lambda i, f: _ce_power(t[i], y[i], f), budget)
    return 1 / freqs, power, _fine(lambda f: _ce_power(t, y, f), best, res / np.ptp(t))


def _sl_power(t, y, freqs):
    total = np.sum((y - y.mean()) ** 2)
    out = np.empty(len(freqs))
    for i, f in enumerate(freqs):
        order = np.argsort((t * f) % 1.0)
        ys = y[order]
        out[i] = 1 - (np.sum(np.diff(ys) ** 2) + (ys[0] - ys[-1]) ** 2) / (2 * total)
    return out


@cites("lafler1965")
def string_length(t, y, err=None, p_min=0.05, p_max=None, oversample=3, budget=2e8):
    t, y, _w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2
    res = 1 / (len(t) ** 0.5 * oversample)  # the curve is resolved to about √N points per cycle
    freqs, power, best = search(t, p_min, p_max, res, lambda i, f: _sl_power(t[i], y[i], f), budget)

    def score(f):
        return _sl_power(t, y, f)

    step = res / np.ptp(t)
    best_f = 1 / _fine(score, best, step)
    return 1 / freqs, power, float(1 / _shortest(score, best_f, step, 1 / p_min, 4, 0.97))


def _binned(t, y, f, n_bins, shift=0.0):
    """Count, sum and sum of squares of y in n_bins phase bins at frequency f, the bins shifted by `shift` in phase."""
    bins = np.minimum(((t * f - shift) % 1.0 * n_bins).astype(int), n_bins - 1)
    return np.bincount(bins, minlength=n_bins), np.bincount(bins, y, n_bins), np.bincount(bins, y * y, n_bins)


def _pdm_power(t, y, freqs, n_bins=10, n_covers=2):
    """1 − θ; θ = s² / σ², s² = Σ (n_j − 1) s_j² / (Σ n_j − M) over the M = n_bins · n_covers samples with two
    points or more (each cover shifted by 1 / M in phase), σ² the variance of all points (Stellingwerf 1978)."""
    total = np.var(y, ddof=1)
    out = np.empty(len(freqs))
    for i, f in enumerate(freqs):
        n, s, s2 = np.hstack([_binned(t, y, f, n_bins, c / (n_bins * n_covers)) for c in range(n_covers)])
        ok = n > 1
        out[i] = 1 - (s2[ok] - s[ok] ** 2 / n[ok]).sum() / (n[ok] - 1).sum() / total
    return out


@cites("stellingwerf1978")
def pdm(t, y, err=None, p_min=0.05, p_max=None, n_bins=10, n_covers=2, oversample=3, budget=2e8):
    t, y, _w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2
    res = 1 / (n_bins * oversample)
    freqs, power, best = search(t, p_min, p_max, res, lambda i, f: _pdm_power(t[i], y[i], f, n_bins, n_covers), budget)
    return 1 / freqs, power, _fine(lambda f: _pdm_power(t, y, f, n_bins, n_covers), best, res / np.ptp(t))


def _jurkevich_power(t, y, freqs, n_bins=10):
    """1 − V_m² / V²: V_m² the sum over the bins of Σ y² − n ȳ² (each bin's sum of squares about its mean), V² the
    same about the mean of all points (Jurkevich 1971)."""
    total = np.sum((y - y.mean()) ** 2)
    out = np.empty(len(freqs))
    for i, f in enumerate(freqs):
        n, s, s2 = _binned(t, y, f, n_bins)
        ok = n > 0
        out[i] = 1 - (s2[ok] - s[ok] ** 2 / n[ok]).sum() / total
    return out


@cites("jurkevich1971")
def jurkevich(t, y, err=None, p_min=0.05, p_max=None, n_bins=10, oversample=3, budget=2e8):
    t, y, _w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2
    res = 1 / (n_bins * oversample)
    freqs, power, best = search(t, p_min, p_max, res, lambda i, f: _jurkevich_power(t[i], y[i], f, n_bins), budget)
    return 1 / freqs, power, _fine(lambda f: _jurkevich_power(t, y, f, n_bins), best, res / np.ptp(t))


def _dcdft_power(t, y, w, freqs):
    """Ferraz-Mello 1981: under ⟨u, v⟩ = Σ w u v / Σ w, 1, cos and sin are made orthonormal (Gram–Schmidt) over the
    times observed; power = (⟨y, h_cos⟩² + ⟨y, h_sin⟩²) / ⟨y − ȳ, y − ȳ⟩, the fitted sinusoid's share of the
    variance."""
    w = w / w.sum()
    y = y - w @ y
    var = w @ y**2
    out = np.empty(len(freqs))
    chunk = max(1, int(2e6 // len(t)))  # frequencies × points arrays of a few tens of MB
    for a in range(0, len(freqs), chunk):
        arg = 2 * np.pi * freqs[a : a + chunk, None] * t[None, :]
        h1 = np.cos(arg)
        h1 -= (h1 @ w)[:, None]
        h1 /= np.sqrt(np.maximum(h1**2 @ w, 1e-300))[:, None]
        h2 = np.sin(arg)
        h2 -= (h2 @ w)[:, None]
        h2 -= ((h2 * h1) @ w)[:, None] * h1
        h2 /= np.sqrt(np.maximum(h2**2 @ w, 1e-300))[:, None]
        out[a : a + chunk] = (((h1 * y) @ w) ** 2 + ((h2 * y) @ w) ** 2) / var
    return out


@cites("ferrazmello1981")
def dcdft(t, y, err=None, p_min=0.05, p_max=None, oversample=5, budget=2e8):
    t, y, w = _prepare(t, y, err)
    p_max = p_max or np.ptp(t) / 2
    freqs, power, best = search(t, p_min, p_max, 1 / oversample, lambda i, f: _dcdft_power(t[i], y[i], w[i], f), budget)
    return 1 / freqs, power, _fine(lambda f: _dcdft_power(t, y, w, f), best, 1 / oversample / np.ptp(t))


def _shortest(score, best_f, step, f_max, k_max, ratio):
    """A fold statistic scores k times the period about as well as the period (the cycles lie on top of each
    other): the highest k ≤ k_max whose k · best_f scores at least `ratio` of best_f's, as a frequency."""
    top = score(np.array([best_f]))[0]
    for k in range(k_max, 1, -1):
        f = k * best_f
        if f <= f_max:  # the error of best_f grows k times at k · best_f
            fine = np.linspace(f - k * step, f + k * step, 20 * k + 1)
            got = score(fine)
            if got.max() >= ratio * top:
                return 1 / _fine(score, fine[int(np.argmax(got))], step)
    return best_f


def _fine(score, best, step):
    fine = np.linspace(best - step, best + step, 41)
    fine = fine[fine > 0]
    return float(1 / fine[int(np.argmax(score(fine)))])


def _multiband_power(t, y, w, band_idx, n_bands, freqs, n_base, n_band, chunk=500):
    """1 − χ²(f) / χ²₀ of the shared-shape model: a mean per band, n_base harmonics shared by all bands and
    n_band harmonics of each band's own (VanderPlas & Ivezić 2015, ApJ 812, 18); χ²₀ with the band means only."""
    onehot = (band_idx[:, None] == np.arange(n_bands)[None, :]).astype(float)
    sw = np.sqrt(w)
    means = np.array([np.sum(w[band_idx == b] * y[band_idx == b]) / np.sum(w[band_idx == b]) for b in range(n_bands)])
    chi0 = np.sum(w * (y - means[band_idx]) ** 2)
    out = np.empty(len(freqs))
    for a in range(0, len(freqs), chunk):
        f = freqs[a : a + chunk]
        cols = [np.broadcast_to(onehot, (len(f), *onehot.shape))]
        for k in range(1, max(n_base, n_band) + 1):
            arg = 2 * np.pi * k * f[:, None] * t[None, :]
            s, c = np.sin(arg)[..., None], np.cos(arg)[..., None]
            if k <= n_base:
                cols += [s, c]
            if k <= n_band:
                cols += [s * onehot, c * onehot]
        m = np.concatenate(cols, axis=2) * sw[None, :, None]
        ata = np.einsum("fnp,fnq->fpq", m, m)
        atb = np.einsum("fnp,n->fp", m, y * sw)
        coef = np.linalg.solve(ata + 1e-12 * np.eye(ata.shape[1]), atb[..., None])[..., 0]
        chi = np.sum((y * sw)[None, :] ** 2, axis=1) - np.einsum("fp,fp->f", coef, atb)
        out[a : a + chunk] = 1 - chi / chi0
    return out


@cites("vanderplas2015")
def multiband(t, y, band, err=None, p_min=0.05, p_max=None, n_base=1, n_band=0, oversample=5, budget=2e8):
    """The multiband Lomb–Scargle periodogram (VanderPlas & Ivezić 2015): bands sampled at different times
    (ZTF g / r, Gaia G / BP / RP, ATLAS o / c) searched together; band: a label per point."""
    order = np.argsort(t)
    tt, yy, w = _prepare(t, y, err)
    labels = np.asarray(band)[order]
    names, idx = np.unique(labels, return_inverse=True)
    p_max = p_max or np.ptp(tt) / 2

    def power(sel, freqs):
        return _multiband_power(tt[sel], yy[sel], w[sel], idx[sel], len(names), freqs, n_base, n_band)

    freqs, pw, best = search(tt, p_min, p_max, 1 / oversample / max(n_base, 1), power, budget)
    return 1 / freqs, pw, _fine(lambda f: power(slice(None), f), best, 1 / oversample / np.ptp(tt) / 2)


@cites("mcquillan2013")
def acf(t, y, err=None, p_min=0.05, p_max=None, oversample=5):
    """The autocorrelation function (McQuillan, Aigrain & Mazeh 2013, MNRAS 432, 1203; rotation.acf) at lag = each
    trial period, 0 inside the lobe around lag 0 (before the ACF first turns negative: no period, it is the data's
    own smoothness) and beyond the longest lag; best: rotation.acf_period's first-peak pick when it is in range,
    else the highest ACF on the grid. Spotted stars from continuous data (TESS, Kepler); nightly gaps leave the ACF
    blank at lags far from whole days."""
    from . import rotation
    from .period import frequency_grid

    t, y, _w = _prepare(t, y)
    p_max = p_max or np.ptp(t) / 2
    periods = 1 / frequency_grid(t, p_min, p_max, 1 / oversample)
    lags, r = rotation.acf(t, y)
    lobe = lags[np.argmax(r < 0)] if (r < 0).any() else lags[-1]
    power = np.where((periods > lobe) & (periods <= lags[-1]), np.interp(periods, lags, r), 0.0)
    pick = rotation.acf_period(t, y)
    best = pick if pick is not None and p_min <= pick <= p_max else float(periods[int(np.argmax(power))])
    return periods, power, best


@cites("harris1989")
def falc(t, y, err=None, p_min=0.05, p_max=None, band=None, order=4, oversample=5, budget=2e7):
    """FALC (Harris et al. 1989, Icarus 77, 171; falc.fit): a Fourier series of `order` harmonics and a free zero
    point per set (band: a label per point; without it one set) fitted at every trial period; power = the rms
    of the fit scaled to 0..1 over the grid, 1 at the lowest rms. k times the period fits as well whenever its
    harmonics cover the shape, so the shortest period with an rms within 3 % of the best is taken."""
    from . import falc as fourier

    order_idx = np.argsort(t)
    tt, yy, w = _prepare(t, y, err)
    e = 1 / np.sqrt(w)
    sets = np.zeros(tt.size) if band is None else np.asarray(band)[order_idx]
    p_max = p_max or np.ptp(tt) / 2

    def score(sel, f):  # 1 / rms: higher is better and positive, as _shortest's ratio needs
        return 1 / np.maximum(fourier.spectrum(tt[sel], yy[sel], e[sel], sets[sel], 1 / f, order), 1e-300)

    res = 1 / (oversample * order)
    freqs, power, best = search(tt, p_min, p_max, res, score, budget)
    step = res / np.ptp(tt)

    def whole(f):
        return score(slice(None), f)

    best_f = _shortest(whole, 1 / _fine(whole, best, step), step, 1 / p_min, order, 1 / 1.03)
    rms = 1 / power
    return 1 / freqs, (rms.max() - rms) / max(np.ptp(rms), 1e-300), float(1 / best_f)
