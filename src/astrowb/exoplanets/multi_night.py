"""Many transits of one planet (plans/exoplanets.md EXO-9): nights fitted together with a shared planet (k = Rp/R★,
a/R★, impact parameter b) and a baseline per night — the transit model times a polynomial in time, its
coefficients solved linearly inside every evaluation — on a linear ephemeris (T0, P) or with a free mid-time per
night (then the O−C machinery, OC-13, refines the ephemeris).

A night: (time, flux, error). Parameters returned with errors from the covariance (scaled by √χ²ᵣ when > 1).
"""

import numpy as np
from scipy.optimize import least_squares

from ..occult.model import transit


def _baseline(t, model, f, w, order):
    """The best polynomial baseline (multiplying the model) and its values."""
    x = t - t.mean()
    a = np.column_stack([model * x**k for k in range(order + 1)]) * w[:, None]
    coef, *_ = np.linalg.lstsq(a, f * w, rcond=None)
    return a @ coef / w


def fit(
    nights, period, start, law="quadratic", coeffs=(0.4, 0.2), order=1, free_midtimes=False, exposure=None, bands=None
):
    """start: {"t0", "k", "a_rs", "b"} (t0 a mid-time near the data). Returns {"k", "a_rs", "b", "inc", "t0",
    "period" (or "midtimes": one per night) with "_err" entries, "chi2r", "residuals" (per night)}.
    bands: one name per night; then k is free per band ("k_<band>" in place of "k"), the rest stays shared."""
    data = [tuple(np.asarray(v, float) for v in night) for night in nights]
    n_cyc = [np.round((d[0].mean() - start["t0"]) / period) for d in data]
    names_k = [f"k_{b}" for b in dict.fromkeys(bands)] if bands else ["k"]
    which = [names_k.index(f"k_{b}") for b in bands] if bands else [0] * len(data)
    nk = len(names_k)
    names = names_k + ["a_rs", "b"] + ([f"tc{i}" for i in range(len(data))] if free_midtimes else ["t0", "period"])
    t_ref = start["t0"]  # times are parameters relative to it: at 2.46e6 a finite-difference step is 0.04 d
    p0 = [start["k"]] * nk + [start["a_rs"], start["b"]]
    p0 += [c * period for c in n_cyc] if free_midtimes else [0.0, period]

    def resid(p, keep=False):
        ks, (a_rs, b), rest = p[:nk], p[nk : nk + 2], p[nk + 2 :]
        if not (np.all((ks > 0) & (ks < 0.5)) and a_rs > 1 and 0 <= b < 1 + ks.min()):
            return np.full(sum(len(d[0]) for d in data), 1e6)
        inc = np.degrees(np.arccos(b / a_rs))
        out = []
        for i, (t, f, e) in enumerate(data):
            tc, per = (rest[i], period) if free_midtimes else (rest[0], rest[1])
            m = transit(t - t_ref, per, tc, ks[which[i]], a_rs, inc, law, coeffs, exposure=exposure)
            out.append((f - _baseline(t, m, f, 1 / e, order)) / e)
        return out if keep else np.concatenate(out)

    p0 = np.array(p0, float)
    sols = []  # b and a/R★ trade off along a valley: started at several impact parameters, the best kept
    for b0 in dict.fromkeys([start["b"], 0.1, 0.5, 0.8]):
        trial = p0.copy()
        trial[nk + 1] = b0
        sols.append(least_squares(resid, trial, x_scale="jac", xtol=1e-12, ftol=1e-12))
    sol = min(sols, key=lambda r: r.cost)
    chi2r = float(np.sum(sol.fun**2) / max(sol.fun.size - len(p0), 1))
    cov = np.linalg.pinv(sol.jac.T @ sol.jac) * max(chi2r, 1.0)  # one night: T0 and P are one parameter
    err = np.sqrt(np.diag(cov))
    best = sol.x.copy()
    best[nk + 2 : len(best) if free_midtimes else nk + 3] += t_ref
    out = {n: float(v) for n, v in zip(names, best, strict=True)}
    out |= {n + "_err": float(v) for n, v in zip(names, err, strict=True)}
    out["inc"] = float(np.degrees(np.arccos(out["b"] / out["a_rs"])))
    if free_midtimes:
        out["midtimes"] = [out[f"tc{i}"] for i in range(len(data))]
        out["midtimes_err"] = [out[f"tc{i}_err"] for i in range(len(data))]
    out["chi2r"], out["residuals"] = chi2r, resid(sol.x, keep=True)
    return out


def depth_by_band(nights, bands, period, start, **kw):
    """The transit depth in each band (k free per band, a/R★, b and the ephemeris shared) and the constant-depth
    line through them: {"bands": [{"band", "nights", "k", "k_err", "depth", "depth_err"}], "constant": {"depth",
    "depth_err", "chi2", "dof", "p"}}; None when the nights are in fewer than two bands."""
    from scipy.stats import chi2

    names = list(dict.fromkeys(bands))
    if len(names) < 2:
        return None
    got = fit(nights, period, start, bands=bands, **kw)
    rows = []
    for b in names:
        k, e = got[f"k_{b}"], got[f"k_{b}_err"]
        rows.append({"band": b, "nights": bands.count(b), "k": k, "k_err": e, "depth": k * k, "depth_err": 2 * k * e})
    d, s = np.array([r["depth"] for r in rows]), np.array([r["depth_err"] for r in rows])
    # shortcut: the depths' errors taken as independent (shared a/R★, b ignored), upgrade with the covariance
    w = 1 / s**2
    mean = float(np.sum(w * d) / np.sum(w))
    c2, dof = float(np.sum(w * (d - mean) ** 2)), len(rows) - 1
    constant = {
        "depth": mean,
        "depth_err": float(np.sum(w) ** -0.5),
        "chi2": c2,
        "dof": dof,
        "p": float(chi2.sf(c2, dof)),
    }
    return {"bands": rows, "constant": constant}
