"""Starting values and Gaussian priors of the transit fit from one archive parameter set (plans/exoplanets.md EXO-10;
the sets come from services.exoplanet_archive).

The archive's epoch is carried to the observed night: n = round((t − Tc) / P), Tc_night = Tc + n P,
σ² = σ_Tc² + n² σ_P². P and Tc priors are off by default (a fit of a new transit should measure them); a/R★ is on
by default: with P it is the star's mean density, ρ★ = 3π (a/R★)³ / (G P²), the stellar prior of a light-curve fit.
"""

import math

STARTS = ("period", "tc", "k", "a_rs", "b")
PRIORS = ("tc", "k", "a_rs", "b")  # the transit fit's own parameters (P is fixed there)
ON_BY_DEFAULT = ("a_rs",)


def mid_time(s, t_ref):
    """(Tc, σ or None) of the set's transit nearest t_ref, or None without an epoch and a period."""
    v = s["values"]
    if "tc" not in v or "period" not in v:
        return None
    (tc, e_tc), (p, e_p) = v["tc"], v["period"]
    n = round((t_ref - tc) / p)
    err = None if e_tc is None and e_p is None else math.hypot(e_tc or 0.0, n * (e_p or 0.0))
    return tc + n * p, err


def value(s, name, t_ref=None):
    """(value, σ or None) of a parameter; tc carried to t_ref when given."""
    if name == "tc" and t_ref is not None:
        return mid_time(s, t_ref)
    return s["values"].get(name)


def starts(s, t_ref=None):
    """{name: value} for the transit fit's period, tc, k, a_rs, b that the set has."""
    return {n: v[0] for n in STARTS if (v := value(s, n, t_ref)) is not None}


def priors(s, chosen, t_ref=None):
    """{name: [centre, width]} for the chosen names that the set gives with an error (JSON-able for the step)."""
    return {n: [v[0], v[1]] for n in chosen if (v := value(s, n, t_ref)) is not None and v[1]}
