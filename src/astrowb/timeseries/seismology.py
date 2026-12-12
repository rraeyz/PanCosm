"""Seismology basics for solar-like oscillators (plans/period.md PER-14), after Huber et al. 2009's pipeline:
the power density spectrum, the granulation background divided out by a wide running median in log frequency,
νmax as the peak of the heavily smoothed excess, Δν from the autocorrelation of the spectrum around νmax (searched
near Stello et al. 2009's Δν ≈ 0.263 νmax^0.772), and the scaling relations (Kjeldsen & Bedding 1995) with Huber
et al. 2011's solar values νmax☉ = 3090 µHz, Δν☉ = 135.1 µHz, Teff☉ = 5777 K.

Times in days; flux relative (1 = mean); frequencies in µHz.
"""

import numpy as np

NUMAX_SUN, DNU_SUN, TEFF_SUN = 3090.0, 135.1, 5777.0


def psd(t, flux, f_max=None, oversample=1):
    """(frequencies µHz, power density ppm² / µHz), normalised so that the integral is the variance (Parseval)."""
    from astropy.timeseries import LombScargle

    t_s = (np.asarray(t, float) - np.min(t)) * 86400
    y = (np.asarray(flux, float) / np.mean(flux) - 1) * 1e6
    nyq = 0.5 / np.median(np.diff(np.sort(t_s))) * 1e6
    df = 1e6 / np.ptp(t_s) / oversample
    f = np.arange(df, (f_max or nyq) + df, df)
    p = LombScargle(t_s, y, normalization="psd").power(f * 1e-6)
    # astropy's psd: power = 0.5 · (fit amplitude² · N / 2)…; scale to Parseval: Σ P df = variance
    p = p * np.var(y) / np.sum(p * df)
    return f, p


def _running_median_log(f, p, width_dex):
    lf = np.log10(f)
    out = np.empty_like(p)
    for i, x in enumerate(lf):
        sel = np.abs(lf - x) < width_dex / 2
        out[i] = np.median(p[sel])
    return out


def numax(f, p, f_min=None, f_max=None, background_dex=0.4):
    """νmax: the peak of the background-divided spectrum smoothed by a Gaussian of a quarter of the expected Δν
    envelope (here 0.07 dex in frequency)."""
    from scipy.ndimage import gaussian_filter1d

    bg = _running_median_log(f, p, background_dex)
    snr = p / bg
    sel = np.ones_like(f, bool) if f_min is None else (f >= f_min) & (f <= (f_max or f.max()))
    sigma_pts = max(int(0.07 * np.median(f[sel]) / np.median(np.diff(f))), 1)
    smooth = gaussian_filter1d(snr, sigma_pts)
    return float(f[sel][int(np.argmax(smooth[sel]))])


def dnu(f, p, nu_max, background_dex=0.4):
    """Δν from the autocorrelation of the background-divided spectrum within νmax ± 0.25 νmax, the highest peak
    within a factor 1.5 of Stello et al.'s expectation, refined by a parabola."""
    bg = _running_median_log(f, p, background_dex)
    sel = np.abs(f - nu_max) < 0.25 * nu_max
    x = p[sel] / bg[sel] - 1
    step = np.median(np.diff(f))
    n = x.size
    ac = np.correlate(x, x, "full")[n - 1 :] / np.arange(n, 0, -1)
    lags = np.arange(n) * step
    guess = 0.263 * nu_max**0.772
    window = (lags > guess / 1.5) & (lags < guess * 1.5)
    k = int(np.flatnonzero(window)[np.argmax(ac[window])])
    a, b, c = ac[k - 1 : k + 2]
    shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return float((k + shift) * step)


def scaling(nu_max, delta_nu, teff):
    """(M, R) in solar units from the scaling relations."""
    m = (nu_max / NUMAX_SUN) ** 3 * (delta_nu / DNU_SUN) ** -4 * (teff / TEFF_SUN) ** 1.5
    r = (nu_max / NUMAX_SUN) * (delta_nu / DNU_SUN) ** -2 * (teff / TEFF_SUN) ** 0.5
    return float(m), float(r)


# Kallinger et al. 2014 (A&A 570, A41) §4.4: the ranges of the characteristic frequencies in units of the initial
# νmax, lowest component first (the first one is their long-period component).
_B_RANGES = ((0.01, 0.3), (0.1, 0.7), (0.7, 2.0))
_XI4 = 2 * np.sqrt(2) / np.pi  # ξ for the exponent c = 4 (Kallinger et al. 2014, below Eq. 2)


def background_model(f, a, b, white, height=0.0, nu_max=1.0, sigma=1.0):
    """Kallinger et al. 2014 Eq. 2 with c = 4 and η = 1: P(ν) = Pn + Σ ξ a²/b / (1 + (ν/b)⁴) + Pg exp(−(ν − νmax)²
    / 2σ²); a the rms amplitudes (ppm), b the characteristic frequencies (µHz), Pn the white noise (ppm² / µHz)."""
    f = np.asarray(f, float)
    m = np.full(f.shape, float(white))
    for ai, bi in zip(a, b, strict=True):
        m += _XI4 * ai**2 / bi / (1 + (f / bi) ** 4)
    return m + height * np.exp(-((f - nu_max) ** 2) / (2 * sigma**2))


def _hessian(fun, x, h=1e-4):
    n = x.size
    hes = np.empty((n, n))
    for i in range(n):
        for j in range(i, n):
            e_i, e_j = np.eye(n)[i] * h, np.eye(n)[j] * h
            d = fun(x + e_i + e_j) - fun(x + e_i - e_j) - fun(x - e_i + e_j) + fun(x - e_i - e_j)
            hes[i, j] = hes[j, i] = d / (4 * h * h)
    return hes


def fit_background(freq, psd, n_components=2, with_envelope=True):
    """Fit Kallinger et al. 2014's Eq. 2 (c = 4, η = 1, white noise only) by maximum likelihood for a χ²₂ spectrum:
    minimise S = Σ ln M + P / M (Anderson et al. 1990, ApJ 364, 699, Eqs. 9–11) within the parameter ranges of
    Kallinger et al.'s §4.4 around this module's νmax; errors from the inverse Hessian of S (NaN where it is not
    finite or positive). n_components is 2 or 3 (§4.4 names the ranges of three)."""
    from scipy.optimize import minimize

    if n_components not in (2, 3):
        raise ValueError("n_components must be 2 or 3")
    f, p = np.asarray(freq, float), np.asarray(psd, float)
    nu0 = numax(f, p)
    rms = np.sqrt(np.sum(p) * np.median(np.diff(f)))
    ranges = _B_RANGES[-n_components:]
    # starting values: Kallinger et al. 2014 Table 2 (b1, b2, a against νmax), the third inside its range
    b_start = [0.1 * nu0, 0.317 * nu0**0.970, 0.948 * nu0**0.992][-n_components:]
    a_start = min(3382 * nu0**-0.609, rms / 2)
    x0 = [a_start] * n_components + b_start + [np.median(p[f > 0.9 * f.max()])]
    lo = [0.0] * n_components + [r[0] * nu0 for r in ranges] + [1e-6 * np.median(p)]
    hi = [rms] * n_components + [r[1] * nu0 for r in ranges] + [np.max(p)]
    if with_envelope:
        sig0 = 0.12 * nu0  # inside §4.4's 0.05–0.3 νmax
        x0 += [np.median(p[np.abs(f - nu0) < sig0]) / 2, nu0, sig0]
        lo += [0.0, 0.9 * nu0, 0.05 * nu0]
        hi += [np.max(p) / 2, 1.1 * nu0, 0.3 * nu0]
    scale = np.asarray(hi)
    k = n_components

    def model(x):
        x = x * scale
        return background_model(f, x[:k], x[k : 2 * k], x[2 * k], *x[2 * k + 1 :])

    def neg_log_like(x):
        m = model(x)
        return float(np.sum(np.log(m) + p / m)) if np.all(m > 0) else np.inf

    lo = np.asarray(lo) / scale
    bounds = [(v, 1.0) for v in lo]
    res = minimize(neg_log_like, np.clip(np.asarray(x0) / scale, lo, 1.0), method="L-BFGS-B", bounds=bounds)
    if not res.success:
        raise ValueError(f"background fit did not converge: {res.message}")
    with np.errstate(all="ignore"):
        try:
            cov = np.linalg.inv(_hessian(neg_log_like, res.x))
            var = np.diag(cov)
        except np.linalg.LinAlgError:
            var = np.full(scale.size, np.nan)
    err = np.where(np.isfinite(var) & (var > 0), np.sqrt(np.abs(var)), np.nan) * scale
    val = res.x * scale
    names = [f"a{i + 1}" for i in range(k)] + [f"b{i + 1}" for i in range(k)] + ["white"]
    names += ["height", "nu_max", "sigma"] if with_envelope else []
    out = {n: float(v) for n, v in zip(names, val, strict=True)}
    out |= {f"{n}_err": float(e) for n, e in zip(names, err, strict=True)}
    out["model"] = model(res.x).tolist()
    return out
