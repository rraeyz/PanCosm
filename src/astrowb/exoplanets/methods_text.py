"""The methods text of a transit fit for a paper (plans/exoplanets.md EXO-12, ARC-11): the model and its ingredients
(limb darkening and where its coefficients came from, detrending, red noise), every prior with its source, the
sampler with its convergence numbers or the least-squares errors, and the catalogues and archives asked — written
only from what the fit recorded (photometry.transitfit); a piece the record lacks is left out. English only, as
the other methods texts; plain text or LaTeX."""

from ..core import citations
from ..photometry.transitfit import NAMES
from .prior_table import _tex, prior_text
from .report import symbol


def _cite(key, esc, words):
    """words + 'Mandel & Agol (2002)', or "" when the bundled BibTeX lacks the entry (the phrase is left out)."""
    return f"{words}{esc(citations.short(key))}" if key in citations.entries() else ""


def _priors(rows, tex):
    def one(r):
        sym, desc = symbol(r["name"])
        source = f" ({_tex(r['source']) if tex else r['source']})" if r["source"] else ""
        return f"{sym if tex else desc} {prior_text(r, tex)}{source}"

    return "; ".join(one(r) for r in rows)


def _sampler(m, tex):
    rhat = "$\\hat{R}$" if tex else "R-hat"
    # the sampler of core.inference.mcmc, the only one the transit fit uses; its references are in its docstring
    first = ("Starting from the least-squares answer, the posterior was sampled by differential-evolution Markov "
             "chains with snooker moves (ter Braak 2006; ter Braak & Vrugt 2008)")  # fmt: skip
    parts = [_tex(first) if tex else first]
    if m.get("chains"):
        parts.append(f" with {len(m['chains'])} chains")
    if m.get("steps"):
        parts.append(f" for {m['steps']} generations")
    if m.get("burn") is not None and m.get("steps"):
        parts.append(f", the first {m['burn']} discarded as burn-in")
    if "converged" in m:
        parts.append(", converged" if m["converged"] else ", stopped before converging")
    numbers = [f"the largest {rhat} was {max(m['rhat'].values()):.3f}"] if m.get("rhat") else []
    for key, what in (("ess_bulk", "bulk"), ("ess_tail", "tail")):
        if m.get(key):
            numbers.append(f"the smallest {what} effective sample size {min(m[key].values()):.0f}")
    return "".join(parts) + ("; " + ", ".join(numbers) if numbers else "") + "."


def methods(out, tex=False):
    """The paragraph for one transit fit (photometry.transitfit's output, with its "priors"; "mcmc" when it ran;
    "services" {name: ISO date} when the record has them)."""
    esc = _tex if tex else str
    rows = {r["name"]: r for r in out.get("priors", [])}
    what = "secondary eclipse" if out.get("eclipse") else "transit"
    model = (f"The {what} was fitted with the quadratically limb-darkened model{_cite('mandel2002', esc, ' of ')}, "
             "the hidden flux integrated numerically over the stellar disc")  # fmt: skip
    trend = [n for n in out.get("values", {}) if n not in NAMES]
    if trend:
        model += f", times an exponential trend in {esc(', '.join(trend))}"
    ld = rows.get("u1")
    if ld:
        how = (
            "fitted"
            if ld["kind"] != "fixed"
            else f"fixed at u1 = {ld['values'][0]:g}, u2 = {rows['u2']['values'][0]:g}"
        )
        source = f" (prior source: {esc(ld['source'])})" if ld["source"] not in ("", "default", "given") else ""
        model += f"; the limb-darkening coefficients {how}{source}"
    parts = [model + "."]
    if out.get("red_noise_scale"):
        beta = "$\\beta$" if tex else "β"
        parts.append(f"The errors were multiplied by the time-averaging factor {beta} = {out['red_noise_scale']:.2f}"
                     f"{_cite('winn2008', esc, ' of ')}.")  # fmt: skip
    if rows:
        parts.append(f"Priors: {_priors(list(rows.values()), tex)}.")
    if out.get("mcmc"):
        parts.append(_sampler(out["mcmc"], tex))
    else:
        parts.append("The parameters were found by bounded least squares, with errors from the covariance matrix "
                     "scaled by the reduced chi-square when it is above one.")  # fmt: skip
    if out.get("services"):
        asked = ", ".join(f"{esc(name)} (answer of {date[:10]})" for name, date in out["services"].items())
        parts.append(f"Catalogues and archives queried: {asked}.")
    return " ".join(parts)
