"""exoplanets.global_fit (plans/exoplanets.md EXO-7, the Exoplanets window's Global fit): one planet fitted to several
transit nights and, if given, one set of radial velocities, with exoplanets.global_fit."""

import numpy as np

from ..core.errors import AppError
from ..engine.params import QT_TRANSLATE_NOOP, P
from ..engine.steps import step


def table(got):
    """{"names", "values", "errors"} of the planet in the window's terms: tc absolute, a/R★ and the jitter instead of
    their logarithms; errors from the posterior (the mean of its two 1σ sides) when there is one, else first order."""
    post = got["posterior"].summary() if got["posterior"] is not None else None
    t_ref = got["model"].t_ref
    names, values, errors = [], {}, {}
    for key in got["best"]:
        if not got["model"].rv and key.startswith(("secosw_", "sesinw_", "K_")):
            continue  # held at the start (circular) without velocities: not measured
        v = post[key]["median"] if post else got["best"][key]
        e = (post[key]["minus"] + post[key]["plus"]) / 2 if post else got["errors"].get(key)
        name = key.replace("ln_a", "a_rs").replace("ln_jitter", "jitter")
        if key.startswith("tc_"):
            v += t_ref
        if key.startswith(("ln_a", "ln_jitter")):
            v = np.exp(v)
            e = None if e is None else v * e
        if key.startswith("ln_jitter") and not post:
            continue  # the jitter is only sampled, never least-squares fitted
        names.append(name)
        values[name] = float(v)
        if e is not None:
            errors[name] = float(e)
    return {"names": names, "values": values, "errors": errors}


@step(
    "exoplanets.global_fit",
    inputs=("light_curves",),
    optional=("velocities",),
    outputs=("global_fit",),
    params=[
        P("period", "float", 1.0, unit="d", min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Period (start)"),
          help=QT_TRANSLATE_NOOP("Steps", "Close enough that the nights' transits are counted right")),
        P("tc", "float", 0.0, unit="d", label=QT_TRANSLATE_NOOP("Steps", "Mid-transit time (start)"),
          help=QT_TRANSLATE_NOOP("Steps", "0: the middle of the first light curve")),
        P("k", "float", 0.1, min=0.0, max=0.5, label=QT_TRANSLATE_NOOP("Steps", "Radius ratio (start)"),
          help=QT_TRANSLATE_NOOP("Steps", "Rp/R★; the square root of the depth")),
        P("a_rs", "float", 8.0, min=1.0, label=QT_TRANSLATE_NOOP("Steps", "Scaled distance (start)"),
          help=QT_TRANSLATE_NOOP("Steps", "a/R★")),
        P("b", "float", 0.3, min=0.0, max=1.5, label=QT_TRANSLATE_NOOP("Steps", "Impact parameter (start)"),
          help=QT_TRANSLATE_NOOP("Steps", "0: across the centre of the star")),
        P("u1", "float", 0.4, label=QT_TRANSLATE_NOOP("Steps", "Limb darkening u1"),
          help=QT_TRANSLATE_NOOP("Steps", "Quadratic law, fixed")),
        P("u2", "float", 0.2, label=QT_TRANSLATE_NOOP("Steps", "Limb darkening u2"),
          help=QT_TRANSLATE_NOOP("Steps", "Quadratic law, fixed")),
        P("mcmc_steps", "int", 0, min=0, max=100000, label=QT_TRANSLATE_NOOP("Steps", "MCMC steps"), advanced=True,
          help=QT_TRANSLATE_NOOP("Steps", "Posterior errors after the fit; 0: first-order errors of the fit")),
    ],
)  # fmt: skip
def global_fit_step(inputs, params, ctx):
    """One planet fitted to every transit night (a straight-line baseline per night) and the radial velocities (a
    zero point and a jitter); its values with their errors."""
    from .global_fit import fit

    lcs = inputs["light_curves"]
    if not lcs:
        raise AppError("the global fit needs at least one light curve")
    nights = [(lc["time"], lc["rel_flux"], lc["rel_flux_err"], "") for lc in lcs]
    rv = inputs.get("velocities")
    rv_sets = [(rv["time"], rv["rv"], rv["rv_err"])] if rv else []
    start = {"period": params["period"], "tc": params["tc"] or float(np.median(lcs[0]["time"])), "k": params["k"],
             "a_rs": params["a_rs"], "b": params["b"]}  # fmt: skip
    if rv:
        start["K"] = float(np.ptp(rv["rv"]) / 2) or 1.0  # half the velocities' range: a start in their own unit
    ld = {"": ("quadratic", (params["u1"], params["u2"]))}
    got = fit(nights, rv_sets, [start], ld, steps=params["mcmc_steps"])
    out = table(got) | {"nights": len(nights), "velocities": len(rv_sets[0][0]) if rv else 0}
    if rv and len(rv_sets[0][0]) > 5:  # fewer: more parameters than points, a periodogram of nothing (NaN FAP)
        out["rv_periodogram"] = rv_periodogram(got, *rv_sets[0])
    out["depth_by_band"] = by_band(lcs, out["values"], (params["u1"], params["u2"]))
    return {"global_fit": out}


def by_band(lcs, v, coeffs):
    """EXO-9: the depth in each band (the light-curve file's filter; "" when it names none), started at the global
    fit's planet; None when all nights are in one band."""
    from .multi_night import depth_by_band

    nights = [(lc["time"], lc["rel_flux"], lc["rel_flux_err"]) for lc in lcs]
    start = {"t0": v["tc_1"], "k": v["k_1"], "a_rs": v["a_rs_1"], "b": v["b_1"]}
    return depth_by_band(nights, [lc.get("filter") or "" for lc in lcs], v["period_1"], start, coeffs=coeffs)


def rv_periodogram(got, t, v, err):
    """exoplanets.rv.residual_periodogram of the velocities after the global fit's planet; the zero point solved as in
    the fit (the weighted mean of the residuals), the jitter the posterior's median (none without a posterior)."""
    from .rv import Planet, model, residual_periodogram

    b, t_ref = got["best"], got["model"].t_ref
    jit = float(np.exp(got["posterior"].summary()["ln_jitter_1"]["median"])) if got["posterior"] is not None else 0.0
    pl = [Planet(b["period_1"], b["tc_1"] + t_ref, b["secosw_1"], b["sesinw_1"], b["K_1"])]
    t, v, err = (np.asarray(a, float) for a in (t, v, err))
    w = 1 / (err**2 + jit**2)
    gamma = float(np.sum(w * (v - model(t, pl, np.zeros(len(t), int), [0.0]))) / np.sum(w))
    return residual_periodogram(t, v, err, {"planets": pl, "gammas": [gamma], "jitters": [jit]})
