"""Residual diagnostics after a fit (plans/models.md MOD-12 item 7), one data set at a time.

The residuals' scatter, their autocorrelation and Durbin–Watson statistic (correlated residuals: a model that misses
something), a normality test, and the phase ranges where the binned mean residual is off zero by more than 3 of its
standard errors. The ranges are named by phase and sign only: no rule linking a pattern to a physical cause is
written down here, so none is guessed."""

import numpy as np
from scipy import stats


def diagnose(phase, residual, err=None, bins=20, time=None, lags=20, n_free=0):
    """{rms, chi2r (None without errors), acf (lags 1..N), dw, normality, p, patterns, bins} for one data set.

    The autocorrelation and Durbin–Watson use the points in time order when `time` is given, else in phase order.
    The normality test is Shapiro–Wilk below 5000 points, else D'Agostino–Pearson (scipy normaltest), on the
    residuals divided by their errors when errors are given; χ²ᵣ divides by n − n_free. patterns: [start, end,
    mean] phase ranges of adjacent bins of one sign whose mean differs from zero by more than 3 standard errors;
    bins: [centre, mean, stderr]."""
    phase, r = np.asarray(phase, float), np.asarray(residual, float)
    keep = np.isfinite(phase) & np.isfinite(r)
    e = None if err is None else np.asarray(err, float)[keep]
    phase, r = phase[keep], r[keep]
    order = np.argsort(np.asarray(time, float)[keep] if time is not None else phase, kind="stable")
    s = r[order]
    d = s - s.mean()
    acf = [float(d[:-k] @ d[k:] / (d @ d)) for k in range(1, min(lags, len(d) - 1) + 1)]
    dw = float(np.sum(np.diff(s) ** 2) / (s @ s))
    z = r / e if e is not None else r
    name, p = ("shapiro", stats.shapiro(z).pvalue) if len(z) < 5000 else ("normaltest", stats.normaltest(z).pvalue)
    edges = np.linspace(phase.min(), phase.max(), bins + 1)
    which = np.clip(np.searchsorted(edges, phase, side="right") - 1, 0, bins - 1)
    table, flagged = [], []  # flagged: (bin, sign)
    for b in range(bins):
        x = r[which == b]
        if len(x) < 2:
            continue
        mean, se = float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))
        table.append([float(edges[b] + edges[b + 1]) / 2, mean, se])
        if se > 0 and abs(mean) > 3 * se:
            flagged.append((b, np.sign(mean)))
    runs = []
    for b, sign in flagged:
        if runs and b == runs[-1][-1][0] + 1 and sign == runs[-1][-1][1]:
            runs[-1].append((b, sign))
        else:
            runs.append([(b, sign)])
    patterns = []
    for run in runs:
        first, last = run[0][0], run[-1][0]
        patterns.append(
            [float(edges[first]), float(edges[last + 1]), float(r[(which >= first) & (which <= last)].mean())]
        )
    chi2r = float(np.sum(z**2) / max(len(z) - n_free, 1)) if e is not None else None
    rms = float(np.sqrt(np.mean(r**2)))
    return {"n": int(len(r)), "rms": rms, "chi2r": chi2r, "acf": acf, "dw": dw, "normality": name,
            "p": float(p), "patterns": patterns, "bins": table}  # fmt: skip
