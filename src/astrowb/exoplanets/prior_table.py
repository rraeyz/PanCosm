"""The prior table for a paper (plans/exoplanets.md EXO-12): every parameter of the fit with the prior the fit used
(uniform within its limits, Gaussian inside the same limits, flat without limits, or fixed) and where it came from
("archive: <set>", "limb-darkening table: <tables>", "given" for a Gaussian prior without a recorded source,
"default" for the fit's own limits). photometry.transitfit records the rows in its output ("priors"); the writers
put them in the parameter table's forms (report.py): LaTeX (A&A and AASTeX), Markdown and ECSV."""

import io
import math

from ..core.inference.results import rounded
from .report import symbol

HEADER = ("Symbol", "Description", "Prior", "Source")


def used(fixed, free, lo, hi, priors, sources=None):
    """fixed: {name: value}; free: names in order; lo, hi: {name: limit} (missing or infinite: none); priors:
    {name: (centre, width)}; sources: {name: text}. Rows {"name", "kind", "values", "source"}, JSON-serialisable:
    gaussian [centre, width(, lower, upper)], uniform [lower, upper], flat [], fixed [value]."""
    rows = []
    for n in free:
        a, b = float(lo.get(n, -math.inf)), float(hi.get(n, math.inf))
        limits = [a, b] if math.isfinite(a) and math.isfinite(b) else []  # shortcut: one-sided limits read as flat
        if n in priors:
            kind, values, source = "gaussian", [float(v) for v in priors[n][:2]] + limits, "given"
        else:
            kind, values, source = ("uniform", limits, "default") if limits else ("flat", [], "default")
        rows.append({"name": n, "kind": kind, "values": values, "source": (sources or {}).get(n, source)})
    return rows + [{"name": n, "kind": "fixed", "values": [float(v)], "source": ""} for n, v in fixed.items()]


def _num(v):
    return f"{v:.10g}"


def prior_text(row, tex=False):
    """The prior as one cell: 𝒩(μ, σ) with σ's digits, 𝒰(a, b), flat, or fixed at the value."""
    v = row["values"]
    n, u = ("$\\mathcal{N}$", "$\\mathcal{U}$") if tex else ("N", "U")
    if row["kind"] == "gaussian":
        mu, sigma, _ = rounded(v[0], v[1], v[1])
        text = f"{n}({mu}, {sigma})"
        return text + (f" in [{_num(v[2])}, {_num(v[3])}]" if len(v) == 4 else "")
    if row["kind"] == "uniform":
        return f"{u}({_num(v[0])}, {_num(v[1])})"
    return "flat, no limits" if row["kind"] == "flat" else f"fixed at {_num(v[0])}"


def _tex(text):
    for c in "&%_#$":
        text = text.replace(c, "\\" + c)
    return text


def latex(rows, style="aa", caption="Priors of the fit", label="tab:priors"):
    if style not in ("aa", "aastex"):
        raise ValueError(f"unknown table style: {style}")
    body = [" & ".join([*symbol(r["name"]), prior_text(r, True), _tex(r["source"] or "—")]) + " \\\\" for r in rows]
    if style == "aastex":
        head = " & ".join(f"\\colhead{{{h}}}" for h in HEADER)
        return "\n".join(["\\begin{deluxetable}{llll}", f"\\tablecaption{{{caption}\\label{{{label}}}}}",
                          f"\\tablehead{{{head}}}", "\\startdata", *body, "\\enddata",
                          "\\end{deluxetable}"])  # fmt: skip
    return "\n".join(["\\begin{table}", f"\\caption{{{caption}}}", f"\\label{{{label}}}", "\\centering",
                      "\\begin{tabular}{llll}", "\\hline\\hline", " & ".join(HEADER) + " \\\\", "\\hline",
                      *body, "\\hline", "\\end{tabular}", "\\end{table}"])  # fmt: skip


def markdown(rows):
    out = ["| " + " | ".join(HEADER) + " |", "|---|---|---|---|"]
    return "\n".join(out + [f"| {' | '.join([*symbol(r['name']), prior_text(r), r['source'] or '—'])} |" for r in rows])


def ecsv(rows):
    """One row per parameter: name, symbol, description, kind, value (the centre or the fixed value), sigma, lower,
    upper (NaN where the kind has none) and source."""
    from astropy.table import Table

    def col(r, i):
        cells = [math.nan] * 4
        start = 2 if r["kind"] == "uniform" else 0  # a uniform row's values are its limits
        cells[start : start + len(r["values"])] = r["values"]
        return cells[i]

    t = Table()
    t["name"] = [r["name"] for r in rows]
    t["symbol"], t["description"] = [symbol(r["name"])[0] for r in rows], [symbol(r["name"])[1] for r in rows]
    t["kind"] = [r["kind"] for r in rows]
    for i, c in enumerate(("value", "sigma", "lower", "upper")):
        t[c] = [float(col(r, i)) for r in rows]
    t["source"] = [r["source"] for r in rows]
    buf = io.StringIO()
    t.write(buf, format="ascii.ecsv")
    return buf.getvalue()
