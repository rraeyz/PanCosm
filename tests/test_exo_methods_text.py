"""EXO-12: the methods text of a transit fit, written only from the fit's record (exoplanets.methods_text)."""

from astrowb.core import citations
from astrowb.exoplanets import methods_text
from astrowb.exoplanets.prior_table import used


def record(mcmc=False, services=None):
    priors = used({"period": 1.42, "u1": 0.4, "u2": 0.2}, ["tc", "k", "a_rs", "b", "baseline", "airmass"],
                  {"k": 0.001, "a_rs": 1.01}, {"k": 0.5, "a_rs": 200.0}, {"a_rs": (6.3, 0.4)},
                  {"a_rs": "archive: Smith_2020 100%"})  # fmt: skip
    out = {"values": {"tc": 1.0, "k": 0.1, "a_rs": 6.3, "b": 0.5, "u1": 0.4, "u2": 0.2, "baseline": 1.0, "occ": 0.0,
                      "airmass": 0.01}, "priors": priors, "eclipse": False}  # fmt: skip
    if mcmc:
        out["mcmc"] = {"chains": [[[0.0]]] * 24, "steps": 3000, "burn": 700, "converged": True,
                       "rhat": {"k": 1.004, "b": 1.009}, "ess_bulk": {"k": 1500.0, "b": 1210.0},
                       "ess_tail": {"k": 1100.0, "b": 1340.0}}  # fmt: skip
    if services:
        out["services"] = services
    return out


def test_with_mcmc_the_text_has_the_sampler_its_convergence_and_every_prior():
    text = methods_text.methods(record(mcmc=True, services={"NASA Exoplanet Archive": "2026-12-01T10:00:00+00:00"}))
    assert "24 chains for 3000 generations, the first 700 discarded as burn-in, converged" in text
    assert "largest R-hat was 1.009" in text and "bulk effective sample size 1210" in text
    assert "tail effective sample size 1100" in text and "least squares, with errors" not in text
    assert "Semi-major axis in stellar radii N(6.30, 0.40) in [1.01, 200] (archive: Smith_2020 100%)" in text
    assert "Radius ratio U(0.001, 0.5) (default)" in text and "Period (days) fixed at 1.42" in text
    assert "fixed at u1 = 0.4, u2 = 0.2" in text and "exponential trend in airmass" in text
    assert "Mandel & Agol (2002)" in text
    assert "NASA Exoplanet Archive (answer of 2026-12-01)" in text


def test_without_mcmc_it_says_least_squares_and_leaves_out_what_is_not_recorded(monkeypatch):
    monkeypatch.setattr(citations, "entries", lambda: {})  # a citation missing from the bundled BibTeX
    text = methods_text.methods(record())
    assert "bounded least squares" in text and "R-hat" not in text and "chains" not in text
    assert "Catalogues" not in text and "model, the hidden flux" in text and "Mandel" not in text


def test_latex_escapes_the_text_and_keeps_the_symbols():
    tex = methods_text.methods(record(mcmc=True), tex=True)
    assert "archive: Smith\\_2020 100\\%" in tex and "ter Braak \\& Vrugt" in tex and "Mandel \\& Agol" in tex
    assert "$a/R_*$ $\\mathcal{N}$(6.30, 0.40)" in tex and "$\\hat{R}$" in tex
