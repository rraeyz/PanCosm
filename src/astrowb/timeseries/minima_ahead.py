"""The next minima from the fitted ephemeris (plans/oc.md OC-14): their times with the uncertainty the fit's
covariance gives them, and which of them can be observed from the site, answered by Planning's own night and
events (planning.visibility) for each night.

The ephemeris is T(E) = Σ c_k E^k (c = T0, P, Q of ephemeris.fit); a prediction's variance is J C Jᵀ with
J = (1, E, E², …) — for a line σ² = σ_T0² + E² σ_P² + 2E cov(T0, P), as planning/events.sigma.
"""

import numpy as np

from .oc_report import next_minima

MIN_PER_DAY = 1440.0


def _at(coef, epoch):
    return float(np.polyval(np.asarray(coef, float)[::-1], epoch))


def sigma_days(cov, epoch):
    """σ (days) of T(E) for the polynomial's covariance."""
    j = np.asarray(epoch, float) ** np.arange(len(cov))
    return float(np.sqrt(j @ np.asarray(cov, float) @ j))


def tangent(coef, cov, epoch):
    """The linear ephemeris touching T(E) at `epoch`, numbered from there: (T0, P, σ_T0, σ_P, cov(T0, P))."""
    k = len(coef)
    jac = np.array([[epoch**j for j in range(k)], [j * epoch ** (j - 1) if j else 0.0 for j in range(k)]])
    c = jac @ np.asarray(cov, float) @ jac.T
    t0, p = jac @ np.asarray(coef, float)
    return float(t0), float(p), float(np.sqrt(c[0, 0])), float(np.sqrt(c[1, 1])), float(c[0, 1])


def predicted(coef, cov, start, end, secondary=True):
    """The minima of T(E) between start and end (the fit's time standard): [{epoch, kind ("I"/"II"), time,
    sigma_min}]."""
    rows = next_minima(coef[0], coef[1], start, end, secondary, lambda e: [_at(coef, x) for x in e])
    return [{"epoch": e, "kind": k, "time": t, "sigma_min": sigma_days(cov, e) * MIN_PER_DAY} for e, t, k in rows]


def at_site(coef, cov, coord, site, date, nights=30, min_alt=20.0, secondary=True):
    """The minima in the astronomical night at `site` (planning.visibility.Site) on `nights` nights from the
    night of `date` (YYYY-MM-DD): Planning's events of each night, given the fitted ephemeris' tangent at that
    night (times taken as BJD_TDB, as Planning does). Each: {date, kind, epoch, time (the fit's T(E)),
    sigma_min, mid (JD UTC), alt (deg at mid), observable (above min_alt in the dark)}."""
    import astropy.units as u
    from astropy.time import Time

    from ..planning.visibility import events, night

    out, first = [], Time(f"{date}T12:00:00")
    for d in range(nights):
        day = (first + d * u.day).strftime("%Y-%m-%d")
        dusk, dawn = night(site, day)
        if dusk is None or dawn is None:
            continue
        e0 = float(np.round((dusk.jd - coef[0]) / coef[1]))
        t0, p, *_ = tangent(coef, cov, e0)
        for ev in events(t0, p, coord, site, dusk, dawn, None, secondary, min_alt):
            epoch = e0 + np.round(2 * (ev.mid.jd - t0) / p) / 2  # UTC vs BJD (≤ 8.3 min) is far below P/2
            out.append({"date": day, "kind": "I" if ev.kind == "primary" else "II", "epoch": float(epoch),
                        "time": _at(coef, epoch), "sigma_min": sigma_days(cov, epoch) * MIN_PER_DAY,
                        "mid": float(ev.mid.jd), "alt": ev.alt_mid, "observable": ev.fully_observable})  # fmt: skip
    return out
