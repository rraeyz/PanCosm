"""EXO-12: the prior table of a small synthetic transit fit (an archive Gaussian prior, uniform limits, fixed
values) in ECSV, Markdown and both LaTeX styles."""

import json

import numpy as np
import pytest
from astropy.table import Table

from astrowb.exoplanets import prior_table
from astrowb.occult.model import transit
from astrowb.photometry.transitfit import fit

REF = "NASA Exoplanet Archive, Beta & Co 2017"


@pytest.fixture(scope="module")
def rows():
    t = np.linspace(2459000.40, 2459000.60, 300)
    inc = float(np.degrees(np.arccos(0.3 / 8.0)))
    f = transit(t - t[0], 1.5, 0.1, 0.1, 8.0, inc, "quadratic", (0.4, 0.2))
    f = f * (1 + np.random.default_rng(1).normal(0, 1e-3, t.size))
    start = {"tc": 2459000.5, "k": 0.1, "a_rs": 8.0, "b": 0.3, "u1": 0.4, "u2": 0.2}
    out = fit(t, f, np.full(t.size, 1e-3), 1.5, start, ("tc", "k", "a_rs", "b"),
              priors={"a_rs": (8.0, 0.25, f"archive: {REF}")})  # fmt: skip
    json.dumps(out["priors"])  # the step output stays JSON-serialisable
    return out["priors"]


def test_rows_are_the_fit_priors(rows):
    by = {r["name"]: r for r in rows}
    assert list(by) == ["tc", "k", "a_rs", "b", "period", "u1", "u2", "baseline"]
    assert by["a_rs"] == {"name": "a_rs", "kind": "gaussian", "values": [8.0, 0.25, 1.01, 200.0],
                          "source": f"archive: {REF}"}  # fmt: skip
    assert by["k"] == {"name": "k", "kind": "uniform", "values": [1e-3, 0.5], "source": "default"}
    assert by["tc"]["values"] == pytest.approx([2459000.40 - 1, 2459000.60 + 1])  # absolute, not from t[0]
    assert by["period"]["kind"] == "fixed" and by["period"]["values"] == [1.5]
    assert by["u1"]["values"] == [0.4] and by["baseline"]["kind"] == "fixed"


def test_ecsv_and_markdown(rows):
    t = Table.read(prior_table.ecsv(rows), format="ascii.ecsv")
    a = t[list(t["name"]).index("a_rs")]
    assert (a["kind"], a["value"], a["sigma"], a["source"]) == ("gaussian", 8.0, 0.25, f"archive: {REF}")
    k = t[list(t["name"]).index("k")]
    assert k["kind"] == "uniform" and (k["lower"], k["upper"]) == (1e-3, 0.5) and np.isnan(k["value"])
    p = t[list(t["name"]).index("period")]
    assert p["kind"] == "fixed" and p["value"] == 1.5
    md = prior_table.markdown(rows)
    assert f"| $a/R_*$ | Semi-major axis in stellar radii | N(8.00, 0.25) in [1.01, 200] | archive: {REF} |" in md
    assert "| $R_P/R_*$ | Radius ratio | U(0.001, 0.5) | default |" in md
    assert "| $P$ | Period (days) | fixed at 1.5 | — |" in md
    assert len(md.splitlines()) == 2 + len(rows)


@pytest.mark.parametrize("style", ["aa", "aastex"])
def test_latex(rows, style):
    tex = prior_table.latex(rows, style)
    assert tex.count("{") == tex.count("}")
    assert "Beta \\& Co 2017" in tex and "$\\mathcal{N}$(8.00, 0.25)" in tex
    cols = 4
    assert "{llll}" in tex
    lines = [s for s in tex.splitlines() if s.endswith("\\\\")]
    assert len(lines) == len(rows) + (style == "aa")  # A&A: the header row as well
    for s in lines:
        assert s.replace("\\&", "").count("&") == cols - 1
    if style == "aastex":
        assert tex.split("\\tablehead{")[1].count("\\colhead") == cols
    with pytest.raises(ValueError):
        prior_table.latex(rows, "mnras")
