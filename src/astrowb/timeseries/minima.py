"""Times of minimum (eclipses, transits) and O-C.

Kwee & van Woerden (1956, BAN 12, 327): the light curve is interpolated on an even grid,
folded about trial times T, and S(T) = sum of squared differences between the two branches
is fitted by a parabola; its minimum is the time of minimum with
    sigma^2 = (4ac - b^2) / (4a^2 (Z - 1)),   Z = number of independent point pairs.
Classic KvW uses Z = N/4; its error scatters widely and fails when 4ac < b^2 (Deeg 2021, Galaxies 9, 1),
so the default is Deeg's revised sigma^2 = 2 mu^2 / a (kwee_van_woerden). We also give a bootstrap error
(resampling residuals of a symmetric fit) and report the larger of the two by default.

Polynomial method: least-squares parabola around the minimum.

Trapezoid fit: symmetric trapezoid (mid-time, depth, total duration, ingress duration) times a
linear baseline, least squares; errors from the covariance scaled by the reduced chi^2 when it
is above 1. Best for flat-bottomed transits, where KvW's S(T) is shallow and noisy.
"""

import numpy as np

from ..core.citations import cites


def _s_curves(t, ys, trials, half_width, n_grid):
    """S(T) for every trial time and every light curve ys (m, n) on the same times t: the mean squared difference
    of the two branches interpolated on an even grid (np.interp for every trial and sample took 0.16 s per Kepler
    minimum with its bootstrap: 801 minima 125 s). The interpolation weights depend on t only, so they are found
    once and applied to every sample."""
    dt = np.linspace(0, half_width, n_grid)
    x = np.concatenate([trials[:, None] - dt, trials[:, None] + dt], axis=1)
    j = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(t) - 2)
    step = t[j + 1] - t[j]
    w = np.clip(np.divide(x - t[j], step, out=np.zeros_like(x), where=step > 0), 0.0, 1.0)  # outside: edge value
    v = ys[:, j] * (1 - w) + ys[:, j + 1] * w  # (m, n_trials, 2 n_grid)
    return np.mean((v[..., :n_grid] - v[..., n_grid:]) ** 2, axis=-1)


@cites("kwee1956", "deeg2021")
def kwee_van_woerden(t, y, n_trials=61, bootstrap=200, seed=0, noise=None, classic=False):
    """Return (t_min, sigma_kvw, sigma_bootstrap). t must cover both branches of the minimum.

    S(T) is computed on a grid of trial times spanning a third of the usable half-width; the
    parabola is fitted to the 9 grid points around the smallest S, where S is parabolic.
    sigma_kvw is Deeg's (2021, Galaxies 9, 1) revised error, eq. 9: sigma^2 = 2 mu^2 / a, with a the curvature of
    S summed over the n = N/2 point pairs and mu the noise of one point (`noise`, e.g. the mean of the measurement
    errors; when not given, the rms of y's second differences / sqrt(6)). classic=True gives KvW's own eq. 4
    instead. The time itself is KvW's either way."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    order = np.argsort(t)
    t, y = t[order], y[order]
    ys = _smooth(y)
    depth = np.clip(np.median(ys) - ys, 0, None)  # centroid of the dip: robust for flat-bottomed transits
    t0 = float(np.sum(depth * t) / np.sum(depth)) if depth.sum() > 0 else t[np.argmin(ys)]
    if min(t0 - t[0], t[-1] - t0) <= 0 or np.argmin(ys) in (0, len(y) - 1):
        raise ValueError("the minimum must have data on both sides")

    def grid(centre):
        half = min(centre - t[0], t[-1] - centre)
        span = half / 3
        hw = half - span  # same half-width for every trial, so the S values are comparable
        n_grid = max(8, int(np.sum(np.abs(t - centre) <= hw)))
        return centre + np.linspace(-span, span, n_trials), hw, n_grid

    def solve(yy, centre, tries=3):
        trials, hw, n_grid = grid(centre)
        s = _s_curves(t, yy[None], trials, hw, n_grid)[0]
        j = int(np.argmin(s))
        if not 4 <= j <= n_trials - 5:  # minimum at the grid edge: move the grid there and retry
            if tries == 0:
                raise ValueError("no minimum found: the window must hold one whole minimum with points on both sides")
            return solve(yy, trials[j], tries - 1)
        a, b, c = np.polyfit(trials[j - 4 : j + 5] - centre, s[j - 4 : j + 5], 2)
        if a <= 0:
            raise ValueError("no minimum found: the window must hold one whole minimum with points on both sides")
        n_w = np.sum(np.abs(t - centre) <= hw)
        if classic:
            z = n_w / 4  # independent pairs (KvW: N/4)
            var = (4 * a * c - b * b) / (4 * a * a * (z - 1))
        else:  # s is the mean over the pairs: S summed over the n = N/2 pairs is n s, so its curvature is n a
            var = 2 * mu**2 / (n_w / 2 * a)
        return centre - b / (2 * a), np.sqrt(max(var, 0.0))

    # mu from the second differences (free of the eclipse's slope); eq. 7 at the lowest S gave 0.82 x the true error
    # here, as the linear interpolation lowers the noise in S
    mu = noise if noise is not None else float(np.std(np.diff(y, 2)) / np.sqrt(6))
    tmin, sig = solve(y, t0)
    tmin, sig = solve(y, tmin)  # second pass centred on the first estimate
    boot = np.nan
    if bootstrap:
        rng = np.random.default_rng(seed)
        model = 0.5 * (y + np.interp(2 * tmin - t, t, y))  # symmetric about tmin
        resid = y - model
        samples = np.array([model + rng.choice(resid, len(resid)) for _ in range(bootstrap)])  # same draws as before
        trials, hw, n_grid = grid(tmin)
        s = _s_curves(t, samples, trials, hw, n_grid)  # every sample at once
        j = np.argmin(s, axis=1)
        inner = (j >= 4) & (j <= n_trials - 5)
        # the parabola through the 9 points around each minimum, all at once: u = -4..4 grid steps from point j
        u = np.arange(-4, 5)
        fit = np.linalg.pinv(np.vander(u, 3))  # rows: u^2, u, 1 coefficients
        jj = np.clip(j, 4, n_trials - 5)
        a2, b2, _ = fit @ s[np.arange(len(j))[:, None], jj[:, None] + u].T
        h = trials[1] - trials[0]
        ok = inner & (a2 > 0)
        times = list(trials[jj[ok]] - h * b2[ok] / (2 * a2[ok]))
        for k in np.flatnonzero(~inner):  # minimum at the grid edge: the grid moved there, one sample at a time
            try:
                times.append(solve(samples[k], tmin)[0])
            except ValueError:
                pass
        boot = float(np.std(times)) if len(times) > 10 else np.nan
    return float(tmin), float(sig), float(boot)


def polynomial_minimum(t, y):
    """Minimum of a least-squares parabola fitted to the points given (select them around the
    minimum first); returns (t_min, sigma) with sigma from the fit covariance."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    t0 = t[np.argmin(_smooth(y))]
    (a, b, _), cov = np.polyfit(t - t0, y, 2, cov=True)
    tm = -b / (2 * a)
    grad = np.array([b / (2 * a * a), -1 / (2 * a)])  # d tm / d(a, b)
    return float(t0 + tm), float(np.sqrt(grad @ cov[:2, :2] @ grad))


def _trapezoid(t, t0, depth, t14, tin, base, slope):
    x = np.abs(t - t0)
    shape = np.clip((t14 / 2 - x) / max(tin, 1e-9), 0, 1)
    return base * (1 + slope * (t - t0)) * (1 - depth * shape)


def trapezoid_fit(t, y, err=None, covariates=None):
    """Return dict: t0, t0_err, depth, depth_err, t14, t14_err, tin, chi2r (meaningful only with err), bic.
    covariates: {name: per-point values} fitted together with the transit (plans/photometry.md item 16, as
    AstroImageJ): the model is the trapezoid times exp(sum c_k (z_k - mean z_k)), so a trend in airmass, FWHM, sky …
    cannot pull the depth or the mid-time; their coefficients are returned in "coefficients"."""
    from scipy.optimize import least_squares

    t_abs, y = np.asarray(t, float), np.asarray(y, float)
    tref = float(np.round(t_abs.mean(), 1))
    t = t_abs - tref  # a JD of 2.4e6 would make the numerical derivative step ~1 hour
    w = np.ones_like(y) if err is None else 1 / np.asarray(err, float)
    names = list(covariates or {})
    z = np.column_stack([np.asarray(covariates[k], float) for k in names]) if names else np.zeros((len(y), 0))
    z = z - z.mean(axis=0)
    c0 = np.zeros(len(names))
    y_start = y
    if names:  # a first guess with the trend divided out: the trend can be deeper than the transit
        a = np.column_stack([np.ones(len(y)), z])
        c0 = np.linalg.lstsq(a, np.log(np.clip(y, 1e-12, None)), rcond=None)[0][1:]
        y_start = y / np.exp(z @ c0)
    ys = _smooth(y_start)
    base = np.median(y_start)
    depth = np.clip(base - ys, 0, None)
    t0 = float(np.sum(depth * t) / np.sum(depth)) if depth.sum() > 0 else t[np.argmin(ys)]
    span = t[-1] - t[0]
    p0 = [t0, max(1 - ys.min() / base, 1e-3), span / 2, span / 12, base, 0.0] + list(c0)
    lo = [t[0], 0, span / 50, span / 500, 0, -np.inf] + [-np.inf] * len(names)
    hi = [t[-1], 1, 2 * span, span, np.inf, np.inf] + [np.inf] * len(names)

    def model(p):
        return _trapezoid(t, *p[:6]) * np.exp(z @ np.asarray(p[6:]))

    res = least_squares(lambda p: (model(p) - y) * w, p0, bounds=(lo, hi), x_scale="jac")
    n, k = len(y), len(p0)
    dof = max(1, n - k)
    chi2 = float(np.sum(res.fun**2))
    chi2r = chi2 / dof
    bic = chi2 + k * np.log(n) if err is not None else n * np.log(max(chi2, 1e-300) / n) + k * np.log(n)
    # without given errors the residual variance is the noise estimate; with errors, only inflate
    cov = np.linalg.pinv(res.jac.T @ res.jac) * (chi2r if err is None else max(chi2r, 1.0))
    e = np.sqrt(np.diag(cov))
    p = res.x.copy()
    p[0] += tref
    return {
        "t0": float(p[0]),
        "t0_err": float(e[0]),
        "depth": float(p[1]),
        "depth_err": float(e[1]),
        "t14": float(p[2]),
        "t14_err": float(e[2]),
        "tin": float(p[3]),
        "chi2r": chi2r,
        "bic": float(bic),
        "coefficients": {name: float(c) for name, c in zip(names, p[6:], strict=True)},
    }


def _smooth(y, k=5):
    """Running mean (odd width, edges padded with edge values) to locate the minimum robustly."""
    k = max(1, min(k, len(y) // 5))
    k -= 1 - k % 2  # odd width keeps the length
    return np.convolve(np.pad(y, k // 2, mode="edge"), np.ones(k) / k, mode="valid")


def o_minus_c(times, t0, period):
    """Epoch (nearest integer) and O-C in the units of the inputs (days)."""
    times = np.asarray(times, float)
    epoch = np.round((times - t0) / period)
    return epoch.astype(int), times - (t0 + epoch * period)


def dips(t, y):
    """How many separate dips (eclipses, transits) a normalised light curve shows. The curve is smoothed enough
    for its noise; a dip is a run of points below half the deepest dip, and runs merge unless the curve stays out
    of the dip for longer than the dips last (or a gap in time, e.g. the next night, lies between them): a real
    2.4 % transit in 1.3 % scatter with a slow drift (LCO, Qatar-1 b) was counted as three or four."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    ok = np.isfinite(t) & np.isfinite(y)
    order = np.argsort(t[ok])
    t, y = t[ok][order], y[ok][order]
    if t.size < 3:
        return 0
    sigma = 1.4826 * np.median(np.abs(np.diff(y))) / np.sqrt(2)
    ys = _smooth(y)
    depth = np.median(ys[ys >= np.median(ys)]) - np.percentile(ys, 1)
    if depth <= 0:
        return 0
    width = int(np.clip((10 * sigma / depth) ** 2, 5, len(y) // 5))
    ys = _smooth(y, width)
    base = np.median(ys[ys >= np.median(ys)])  # the median of all points lies inside a long transit
    if base - np.percentile(ys, 1) < 5 * sigma / np.sqrt(max(width, 1)):  # the lowest points are only noise
        return 0  # (the last 20 min of a real LCO night, after the transit, were "3 eclipses")
    low = ys < base - 0.5 * (base - np.percentile(ys, 1))
    edges = np.flatnonzero(np.diff(np.r_[0, low.astype(int), 0]))
    runs = [(t[a], t[b - 1]) for a, b in zip(edges[::2], edges[1::2], strict=True)]
    gap = max(10 * np.median(np.diff(t)), 0.05 * np.ptp(t))
    merged = []
    for start, end in runs:
        if merged:
            p_start, p_end = merged[-1]
            between = t[(t > p_end) & (t < start)]
            steps = np.diff(np.r_[p_end, between, start])
            if start - p_end < max(p_end - p_start, end - start) and steps.max() <= gap:
                merged[-1] = (p_start, end)
                continue
        merged.append((start, end))
    return len(merged)


def each_minimum(t, y, t0, period, timer, window=0.1):
    """Time every primary (I) and secondary (II) minimum the light curve covers, each in the points within
    window x period of its predicted time, with timer(t, y) -> (time, error). Minima that the data do not cover
    on both sides, or that show no dip there, are left out. Returns [(time, error, kind)] and the count left out."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    found, skipped = [], 0
    scatter = 1.4826 * np.nanmedian(np.abs(np.diff(y))) / np.sqrt(2)
    for shift, kind in ((0.0, "I"), (0.5, "II")):
        first = np.ceil((t.min() - t0) / period - shift - window)
        last = np.floor((t.max() - t0) / period - shift + window)
        for e in np.arange(first, last + 1):
            centre = t0 + (e + shift) * period
            sel = np.abs(t - centre) <= window * period
            if sel.sum() < 8:
                continue
            tw, yw = t[sel], y[sel]
            edge = np.median(np.r_[yw[: max(2, sel.sum() // 8)], yw[-max(2, sel.sum() // 8) :]])
            if edge - np.min(_smooth(yw)) < 5 * scatter:  # no eclipse here (a shallow secondary, a gap)
                skipped += 1
                continue
            try:
                tm, err = timer(tw, yw)
            except ValueError:  # the window cuts the minimum: only one branch observed
                skipped += 1
                continue
            if not (np.isfinite(tm) and np.isfinite(err) and err > 0):  # a fit without an error is no timing
                skipped += 1
                continue
            found.append((float(tm), float(err), kind))
    return sorted(found), skipped
