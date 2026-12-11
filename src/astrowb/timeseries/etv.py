"""Many minima from long or sparse series, by a template of the star's own eclipse (plans/oc.md OC-3; Zasche et al.
2014: a template fitted to chunks of data; Gies et al. 2012, Conroy et al. 2014: one template per star for Kepler).

    minima = eclipse_times(t, flux, t0, period)                  # dense data (TESS, Kepler): one time per eclipse
    minima = chunk_times(t, flux, t0, period)                    # sparse surveys: one time per chunk and kind

The template is the folded curve around each kind of minimum, its binned median smoothed; an eclipse is timed by
shifting the template, scaling its depth and fitting a straight baseline under it (least squares; the error from the
fit's covariance scaled by χ²ᵣ). Dense data are timed twice: the template is rebuilt from the curve folded on the
first pass's own times, so a varying period does not blur it. Returns [(time, error, kind)] like
minima.each_minimum.

    pairs = odd_even_average(cycles, times, errors, kinds)        # cycles 2n and 2n+1 as one point (Borkovits+ 2016)
"""

import numpy as np

from .minima import _smooth, kwee_van_woerden


def template_from_fold(t, y, t0, period, kind="I", half_width=0.08, times=None, bins=None):
    """(x, flux): the eclipse of this kind as a function of the time from its mid-point (days), from every cycle;
    with `times` (the mid-points of the eclipses, one per cycle), each cycle is folded on its own time."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    shift = 0.0 if kind == "I" else 0.5
    if times is None:
        x = ((t - t0) / period - shift + 0.5) % 1.0 - 0.5
        x *= period
    else:
        times = np.sort(np.asarray(times, float))
        k = np.clip(np.searchsorted(times, t), 1, len(times) - 1)
        nearest = np.where(np.abs(t - times[k - 1]) < np.abs(t - times[k]), times[k - 1], times[k])
        x = t - nearest
    sel = np.abs(x) <= half_width * period
    x, yy = x[sel], y[sel]
    n = bins or int(np.clip(np.sqrt(sel.sum()) * 2, 30, 400))
    edges = np.linspace(-half_width * period, half_width * period, n + 1)
    which = np.digitize(x, edges) - 1
    centres, values = [], []
    for b in range(n):
        inside = yy[which == b]
        if inside.size >= 2:
            centres.append(0.5 * (edges[b] + edges[b + 1]))
            values.append(np.median(inside))
    if len(centres) < 10:
        raise ValueError("too few points around this kind of minimum to make its template")
    x, v = np.array(centres), _smooth(np.array(values), 3)
    try:  # zero at the template's own minimum (KvW): else every time carries the error of the t0 it was folded on
        x = x - kwee_van_woerden(x, v, bootstrap=0)[0]
    except ValueError:
        pass
    return x, v


def time_by_template(t, y, template, guess, err=None):
    """(time, error) of one eclipse: the template shifted by δ, its depth scaled by s, over a straight baseline
    a + b (t − guess). Raises ValueError when the fit does not converge or lands outside the window."""
    from scipy.optimize import least_squares

    x0, f0 = template
    top = float(np.median(np.r_[f0[: len(f0) // 6], f0[-len(f0) // 6 :]]))
    t, y = np.asarray(t, float), np.asarray(y, float)
    u = t - guess
    w = np.ones_like(y) if err is None else 1 / np.asarray(err, float)

    def model(p):
        d, s, a, b = p
        shape = np.interp(u - d, x0, f0, left=top, right=top) - top
        return a + b * u + s * shape

    span = x0[-1] - x0[0]
    res = least_squares(lambda p: (model(p) - y) * w, [0.0, 1.0, top, 0.0], x_scale="jac",
                        bounds=([-span / 4, 0.1, -np.inf, -np.inf], [span / 4, 10, np.inf, np.inf]))  # fmt: skip
    if not res.success or abs(res.x[0]) >= span / 4 * 0.999:
        raise ValueError("the template does not match this eclipse")
    dof = max(1, len(y) - 4)
    cov = np.linalg.pinv(res.jac.T @ res.jac) * float(np.sum(res.fun**2)) / dof
    return guess + float(res.x[0]), float(np.sqrt(max(cov[0, 0], 0.0)))


def _each(t, y, t0, period, templates, window):
    """Every eclipse each_minimum finds, timed by the template of its kind."""
    from .minima import each_minimum

    def timer(tw, yw):
        centre = 0.5 * (tw[0] + tw[-1])
        kind = "II" if abs((centre - t0) / period % 1.0 - 0.5) < 0.25 else "I"
        if kind not in templates:
            raise ValueError("no template for this kind of minimum")
        shift = 0.5 if kind == "II" else 0.0
        guess = t0 + (round((centre - t0) / period - shift) + shift) * period
        return time_by_template(tw, yw, templates[kind], guess)

    return each_minimum(t, y, t0, period, timer, window)[0]


def eclipse_times(t, y, t0, period, window=0.08, kinds=("I", "II")):
    """Dense data: one time per eclipse covered on both sides, by the star's own template, built again from the
    first pass's times. Returns [(time, error, kind)]."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    order = np.argsort(t)
    t, y = t[order], y[order] / np.median(y)
    templates = {}
    for kind in kinds:
        try:
            templates[kind] = template_from_fold(t, y, t0, period, kind, window)
        except ValueError:
            continue
    first = _each(t, y, t0, period, templates, window)
    for kind in list(templates):
        times = [tm for tm, _e, k in first if k == kind]
        if len(times) >= 3:
            shift = 0.0 if kind == "I" else 0.5
            templates[kind] = template_from_fold(t, y, t0 + shift * period, period, "I", window, times=times)
    return _each(t, y, t0, period, templates, window)


def chunk_times(t, y, t0, period, window=0.08, kinds=("I", "II"), min_points=10):
    """Sparse data: for each kind, the points within `window` × period of an eclipse are taken in time order and cut
    into chunks of `min_points` (the last chunk keeps the remainder when it has at least half that); each chunk's
    points are moved to its middle cycle and the template's shift fitted, giving one time per chunk and kind."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    order = np.argsort(t)
    t, y = t[order], y[order] / np.median(y)
    out = []
    for kind in kinds:
        shift = 0.0 if kind == "I" else 0.5
        try:
            template = template_from_fold(t, y, t0, period, kind, window)
        except ValueError:
            continue
        cycles = np.round((t - t0) / period - shift)
        x = t - (t0 + (cycles + shift) * period)
        near = np.flatnonzero(np.abs(x) <= window * period)
        groups = [near[i : i + min_points] for i in range(0, len(near), min_points)]
        if len(groups) > 1 and len(groups[-1]) < min_points // 2:
            groups[-2] = np.r_[groups[-2], groups.pop()]
        for g in groups:
            if len(g) < min_points // 2:
                continue
            middle = float(np.round(np.median(cycles[g])))
            centre = t0 + (middle + shift) * period
            try:  # the chunk's eclipses as one, at its middle cycle
                tm, e = time_by_template(centre + x[g], y[g], template, centre)
            except ValueError:
                continue
            out.append((tm, e, kind))
    return sorted(out)


def odd_even_average(cycles, times, errors, kinds=None):
    """Borkovits et al. 2016: the times of cycles 2n and 2n+1 (same kind) averaged into one point, so a spot's timing
    shift that alternates from one cycle to the next cancels. The inverse-variance mean of the two times, its cycle
    the same weighted mean (2n+½ for equal errors, so its O−C is the weighted mean O−C), its error
    1/sqrt(1/e₁² + 1/e₂²). A cycle whose partner is missing is dropped and counted.
    Returns {"cycle", "time", "error", "kind": lists, "dropped": int}."""
    c, t, e = (np.asarray(v, float) for v in (cycles, times, errors))
    k = [None] * len(c) if kinds is None else list(kinds)
    groups = {}
    for i in range(len(c)):
        groups.setdefault((k[i], int(np.floor(c[i]) // 2)), []).append(i)
    out = {"cycle": [], "time": [], "error": [], "kind": [], "dropped": 0}
    for (kind, _n), idx in sorted(groups.items(), key=lambda g: c[g[1][0]]):
        if len(idx) != 2 or np.floor(c[idx[0]]) == np.floor(c[idx[1]]):
            out["dropped"] += len(idx)
            continue
        w = 1 / e[idx] ** 2
        out["cycle"].append(float(np.sum(w * c[idx]) / w.sum()))
        out["time"].append(float(np.sum(w * t[idx]) / w.sum()))
        out["error"].append(float(1 / np.sqrt(w.sum())))
        out["kind"].append(kind)
    return out


def all_eclipses(t, y, t0, period, mode="auto", window=0.08, odd_even=False):
    """Every eclipse of a light curve (flux) as a table: `mode` "dense" (eclipse_times, one time per eclipse),
    "sparse" (chunk_times, one time per chunk and kind) or "auto": dense when the median spacing of the points is
    below 1/50 of the period (an eclipse then has enough points of its own), else sparse. The cycle of a primary is
    whole, of a secondary whole + ½. With `odd_even`, cycles 2n and 2n+1 are averaged (odd_even_average) and
    "dropped" counts the cycles without a partner (else 0).
    Returns {"cycle", "time", "error", "kind": lists, "dropped": int, "mode": the mode used}."""
    t = np.asarray(t, float)
    if mode == "auto":
        mode = "dense" if np.median(np.diff(np.sort(t))) < period / 50 else "sparse"
    found = (eclipse_times if mode == "dense" else chunk_times)(t, y, t0, period, window)
    if not found:
        raise ValueError("no eclipse could be timed with this ephemeris")
    times, errors, kinds = (list(v) for v in zip(*found, strict=True))
    shift = np.where(np.array(kinds) == "II", 0.5, 0.0)
    cycles = (np.round((np.array(times) - t0) / period - shift) + shift).tolist()
    if odd_even:
        out = odd_even_average(cycles, times, errors, kinds)
    else:
        out = {"cycle": cycles, "time": times, "error": errors, "kind": kinds, "dropped": 0}
    return {**out, "mode": mode}
