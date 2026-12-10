"""What could I have detected? (plans/period.md PER-12): signals of given periods and amplitudes injected into the
residuals (or any data), the chosen search run on each, the recovered fraction mapped; and the analytic 50 % level
of a sinusoid under the Lomb–Scargle search in white noise for comparison.

A signal counts as recovered when the search's best frequency is within `tolerance` (default half the frequency
resolution, 0.5 / span) of the injected one (or of its double / half when `aliases` is set, for eclipses).
"""

from concurrent.futures import ThreadPoolExecutor
from functools import partial

import numpy as np

DURATION = 0.05  # the transit / eclipse duration as a fraction of the period: a default chosen for PER-12


def sinusoid(t, period, amplitude, phase):
    return amplitude * np.sin(2 * np.pi * (t / period + phase))


def transit(t, period, depth, phase, duration=DURATION):
    """A box-shaped dip (the trapezoid of minima.py with no ingress) of the given depth, duration in phase."""
    from .minima import _trapezoid

    x = (np.asarray(t, float) / period + phase) % 1.0 - 0.5
    return _trapezoid(x, 0.0, depth, duration, 0.0, 1.0, 0.0) - 1.0


def eclipse(t, period, depth, phase, duration=DURATION):
    """Two dips per period: the primary of the given depth and a secondary half as deep at phase 0.5."""
    return transit(t, period, depth, phase, duration) + transit(t, period, depth / 2, phase + 0.5, duration)


SHAPES = {"sinusoid": sinusoid, "transit": transit, "eclipse": eclipse}


def recovery(t, base, periods, amplitudes, search, n=20, signal=None, tolerance=None, aliases=None, seed=1,
             workers=4, shape="sinusoid", duration=DURATION):  # fmt: skip
    """The recovered fraction on the grid (periods × amplitudes). search(t, y) → best period. The signal is the
    given function or the named shape; aliases (P/2 and 2P count) default to on for eclipses only."""
    if signal is None:
        signal = sinusoid if shape == "sinusoid" else partial(SHAPES[shape], duration=duration)
    aliases = shape == "eclipse" if aliases is None else aliases
    t, base = np.asarray(t, float), np.asarray(base, float)
    tol = 0.5 / np.ptp(t) if tolerance is None else tolerance
    rng = np.random.default_rng(seed)
    jobs = [(i, j, p, a, rng.uniform()) for i, p in enumerate(periods) for j, a in enumerate(amplitudes)
            for _ in range(n)]  # fmt: skip

    def one(job):
        i, j, p, a, ph = job
        best = search(t, base + signal(t, p, a, ph))
        ratios = [1.0, 0.5, 2.0] if aliases else [1.0]
        return i, j, any(abs(1 / best - 1 / (p * r)) < tol for r in ratios)

    hits = np.zeros((len(periods), len(amplitudes)))
    with ThreadPoolExecutor(workers) as pool:
        for i, j, ok in pool.map(one, jobs):
            hits[i, j] += ok
    return hits / n


def gls_half_amplitude(n_points, sigma, span, f_max):
    """The amplitude a sinusoid needs for its Lomb–Scargle peak to beat the highest noise peak half of the time:
    the noise maximum over M ≈ span · f_max independent frequencies has the median z with
    M (1 − z)^((N − 3)/2) = ln 2 (Scargle 1982 / Baluev 2008, the standard normalisation), and a sinusoid of
    amplitude A has the power z = (A²/2) / (σ² + A²/2), so A = σ √(2 z / (1 − z))."""
    m = span * f_max
    z = 1 - (np.log(2) / m) ** (2 / (n_points - 3))
    return float(sigma * np.sqrt(2 * z / (1 - z)))


def _search(shape, p_min, p_max):
    """The period window's search for the shape: Lomb–Scargle for sinusoids, box least squares for dips."""
    from . import period

    func = period.lomb_scargle if shape == "sinusoid" else period.bls
    return lambda t, y: func(t, y, p_min=p_min, p_max=p_max)[2]


def detection_map(t, y, shape="sinusoid", size=10, n=10, duration=DURATION, seed=1):
    """The recovery-fraction map of a light curve, JSON-ready: {"shape", "periods", "amplitudes", "fraction"
    [period][amplitude], "sigma"}. The grid: `size` periods from 0.5 d to a quarter of the span and `size`
    amplitudes (depths) from 0.05 to 5 times the scatter (1.4826 MAD), both logarithmic (defaults chosen here);
    the search window reaches P/2.2 and 2.2 P (eclipse aliases), at most half the span."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok] - np.median(y[ok])
    span = float(np.ptp(t)) if len(t) else 0.0
    if span / 4 <= 0.5:
        raise ValueError(f"the light curve spans {24 * span:.2g} h: too short to search for periods")
    sigma = 1.4826 * float(np.median(np.abs(y))) or float(np.std(y)) or 1.0
    periods = np.geomspace(0.5, span / 4, size)
    amplitudes = sigma * np.geomspace(0.05, 5, size)
    search = _search(shape, periods[0] / 2.2, min(2.2 * periods[-1], span / 2))
    frac = recovery(t, y, periods, amplitudes, search, n=n, seed=seed, shape=shape, duration=duration)
    return {"shape": shape, "periods": periods.tolist(), "amplitudes": amplitudes.tolist(),
            "fraction": frac.tolist(), "sigma": sigma}  # fmt: skip


def limit_curve(result, level):
    """[(period, amplitude)] where the recovered fraction first reaches `level` at each period (log-interpolated
    in amplitude): the map's contour at that level, as the fraction grows with the amplitude. Periods that never
    reach it are left out."""
    amps = np.log(result["amplitudes"])
    out = []
    for p, row in zip(result["periods"], result["fraction"], strict=True):
        f = np.maximum.accumulate(np.asarray(row, float))  # noise can make a row dip; the limit is the first reach
        if f[-1] < level:
            continue
        k = int(np.argmax(f >= level))
        a = amps[0] if k == 0 else np.interp(level, f[k - 1 : k + 1], amps[k - 1 : k + 1])
        out.append((float(p), float(np.exp(a))))
    return out
