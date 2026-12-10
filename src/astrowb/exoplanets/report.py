"""Results for a paper (plans/exoplanets.md EXO-12, the table): parameters grouped as EXOFAST lays them out
(stellar, planetary, wavelength, transit…), each with its symbol, description and units, the median and the 68 %
interval as ^{+a}_{−b} with the digits of the smaller error (core.inference.results.rounded)."""

import io

from ..core.inference.results import rounded

# name -> (symbol, description with units) of the transit fit's parameters (photometry.transitfit), for the tables
SYMBOLS = {"period": ("$P$", "Period (days)"), "tc": ("$T_C$", "Mid-transit time (days)"),
           "k": ("$R_P/R_*$", "Radius ratio"), "a_rs": ("$a/R_*$", "Semi-major axis in stellar radii"),
           "b": ("$b$", "Impact parameter"), "u1": ("$u_1$", "Linear limb-darkening coefficient"),
           "u2": ("$u_2$", "Quadratic limb-darkening coefficient"), "baseline": ("$F_0$", "Baseline flux"),
           "occ": ("$\\delta_S$", "Eclipse depth (fraction of the star's light)")}  # fmt: skip


def symbol(name):
    """(symbol, description); a detrending series' name gives its coefficient."""
    return SYMBOLS.get(name) or (f"$c_{{\\rm {name}}}$", f"Detrending coefficient on {name}")


def _cell(median, minus, plus):
    v, lo, hi = rounded(median, minus, plus)
    return f"${v}^{{+{hi}}}_{{-{lo}}}$"


def latex(rows, style="aa", caption="Median values and 68 \\% intervals", label="tab:planet"):
    """rows: [(group, symbol, description, (median, minus, plus))] in order; the groups become sub-headings."""
    if style not in ("aa", "aastex"):
        raise ValueError(f"unknown table style: {style}")
    body, group = [], None
    for g, sym, desc, (m, lo, hi) in rows:
        if g != group:
            body.append(f"\\multicolumn{{3}}{{l}}{{\\textit{{{g}}}}} \\\\")
            group = g
        body.append(f"{sym} & {desc} & {_cell(m, lo, hi)} \\\\")
    if style == "aastex":
        return "\n".join(["\\begin{deluxetable}{llc}", f"\\tablecaption{{{caption}\\label{{{label}}}}}",
                          "\\tablehead{\\colhead{Symbol} & \\colhead{Description} & \\colhead{Value}}",
                          "\\startdata", *body, "\\enddata", "\\end{deluxetable}"])  # fmt: skip
    return "\n".join(["\\begin{table}", f"\\caption{{{caption}}}", f"\\label{{{label}}}", "\\centering",
                      "\\begin{tabular}{llc}", "\\hline\\hline", "Symbol & Description & Value \\\\", "\\hline",
                      *body, "\\hline", "\\end{tabular}", "\\end{table}"])  # fmt: skip


def markdown(rows):
    out = ["| Symbol | Description | Value |", "|---|---|---|"]
    group = None
    for g, sym, desc, (m, lo, hi) in rows:
        if g != group:
            out.append(f"| **{g}** | | |")
            group = g
        v, a, b = rounded(m, lo, hi)
        out.append(f"| {sym} | {desc} | {v} +{b} −{a} |")
    return "\n".join(out)


def fit_rows(out):
    """The table rows of a transit fit (photometry.transitfit): each fitted parameter with the posterior's median and
    68 % interval when MCMC ran, else value ± error; "Transit" for the model's parameters, "Detrending" for the
    coefficients."""
    post = (out.get("mcmc") or {}).get("params", {})
    rows = []
    for name, err in out["errors"].items():
        m, lo, hi = post.get(name) or (out["values"][name], err, err)
        rows.append(("Transit" if name in SYMBOLS else "Detrending", *symbol(name), (float(m), float(lo), float(hi))))
    return rows


def ecsv(rows):
    """The parameter table as ECSV: group, symbol, description, median, minus, plus."""
    from astropy.table import Table

    t = Table()
    for i, c in enumerate(("group", "symbol", "description")):
        t[c] = [r[i] for r in rows]
    for i, c in enumerate(("median", "minus", "plus")):
        t[c] = [float(r[3][i]) for r in rows]
    buf = io.StringIO()
    t.write(buf, format="ascii.ecsv")
    return buf.getvalue()
