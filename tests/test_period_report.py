"""PER-16: the peaks table, the methods paragraph, the VSX sheet."""

from astrowb.timeseries import report


def test_report_texts():
    table = report.peaks_latex([(0.3651234, 0.0000021, 0.812, 1.2e-30, "best"), (0.18256, 0.00001, 0.3, None, "P/2")])
    assert "$0.3651234(21)$ & 0.812 & 1.2e-30 & best" in table and "& -- &" in table
    text = report.methods_text("GLS", 1500, 87.25, "0.05–40 d in steps of 1/(5T)", "Baluev's approximation",
                               ["TESS", "ZTF"])  # fmt: skip
    assert "1500 points spanning 87.2 days" in text or "87.3 days" in text
    sheet = report.vsx_sheet("ASASSN-V J000000", "EW", 0.3651234, 0.0000021, 2459000.12345, 0.00012, 12.1, 12.6,
                             "V", 25, eclipsing=True)  # fmt: skip
    assert "Period: 0.3651234(21) d" in sheet and "Epoch: 2459000.12345(12) (minimum)" in sheet
    assert sheet.endswith("Eclipse duration: 25 %")


def _figures_written(tmp_path, t, y, period, epoch, spectra=None):
    from astrowb.timeseries.fourier import default_grid, spectral_window
    from astrowb.timeseries.period import lomb_scargle
    from astrowb.ui.period_report import figure_set, write_figure_set

    periods, power, _ = lomb_scargle(t, y)
    grid = default_grid(t, 3.0)
    figs = figure_set(t, y, period, epoch, (1 / periods, power), [("FAP 0.1 %", 0.05)],
                      (grid, spectral_window(t, grid)), spectra, magnitudes=True)  # fmt: skip
    paths = write_figure_set(figs, tmp_path)
    assert all(p.stat().st_size > 1000 for p in paths)
    return figs


def _printed(text, value, err):
    """The value as paren prints it is in the text and equals the value to its last printed digit."""
    from astrowb.timeseries.oc_report import paren

    shown = paren(value, err)
    assert shown in text, shown
    digits = shown.split("(")[0]
    assert abs(float(digits) - value) <= 0.5 * 10 ** -len(digits.split(".")[1])


def test_w_uma_set_report(tmp_path):
    """A synthetic W UMa: Lomb–Scargle finds half the period; the report carries the doubled one with its error."""
    import numpy as np

    from astrowb.timeseries import significance
    from astrowb.timeseries.period import lomb_scargle

    rng = np.random.default_rng(3)
    p_true, epoch = 0.3651234, 2459000.12345
    t = np.sort(2459000 + rng.uniform(0, 60, 900))
    phase = (t - epoch) / p_true
    y = 12.35 + 0.25 * (1 - np.cos(4 * np.pi * phase)) / 2 + 0.03 * (1 - np.cos(2 * np.pi * phase)) / 2
    y += rng.normal(0, 0.01, t.size)
    periods, power, best = lomb_scargle(t, y)
    assert abs(2 * best - p_true) < 1e-5
    f_err = significance.frequency_error(t, 0.125, 0.01)
    period, period_err = 2 * best, 2 * f_err * best**2
    rows = [(r["period"], f_err * r["period"] ** 2, r["power"], None, r["note"])
            for r in significance.peak_table(periods, power, t, n=3)]  # fmt: skip
    table = report.peaks_latex(rows)
    sheet = report.vsx_sheet("Synthetic EW", "EW", period, period_err, epoch, 0.0002, 12.35, 12.65, "V", 30,
                             eclipsing=True)  # fmt: skip
    for p, e, *_ in rows:
        _printed(table, p, e)
    _printed(sheet, period, period_err)
    _printed(sheet, epoch, 0.0002)
    figs = _figures_written(tmp_path, t, y, period, epoch)
    assert set(figs) == {"light_curve", "periodogram", "folded"}
    assert len(figs["periodogram"].panels) == 2  # the window under the periodogram


def test_delta_scuti_set_report(tmp_path):
    """A synthetic δ Scuti with three modes: the prewhitened frequencies, their table and the four figures."""
    import io

    import numpy as np

    from astrowb.timeseries import fourier, frequency

    rng = np.random.default_rng(5)
    t = np.sort(2459000 + rng.uniform(0, 20, 1500))
    modes = ((12.3456, 0.020), (15.8765, 0.012), (9.4321, 0.008))
    y = sum(a * np.sin(2 * np.pi * f * (t - t[0]) + k) for k, (f, a) in enumerate(modes))
    y = y + rng.normal(0, 0.002, t.size)
    fit, grid, before, after, _ = fourier.prewhiten(t, y, 30.0, n_max=5)
    found = sorted(fit["freq"])
    assert len(found) == 3 and all(abs(f - g) < 0.002 for f, g in zip(found, sorted(m[0] for m in modes), strict=True))
    terms = [frequency.term(f"f{i + 1}", f, a) for i, (f, a) in enumerate(zip(fit["freq"], fit["amp"], strict=True))]
    terms, info, *_ = frequency.improve_all(t, y, terms)
    table = frequency.to_table(terms, info)
    out = io.StringIO()
    table.write(out, format="ascii.latex")
    latex = out.getvalue()
    assert latex.startswith("\\begin{table}") and latex.rstrip().endswith("\\end{table}")
    for v in terms:  # every number at the session's precision: the full float, not a rounded copy
        assert repr(v["freq"]) in latex or f"{v['freq']:.16g}" in latex, v["freq"]
    rows = [(1 / v["freq"], v["freq_err"] / v["freq"] ** 2, v["amp"], None, v["name"]) for v in terms]
    peaks = report.peaks_latex(rows)
    for p, e, *_ in rows:
        _printed(peaks, p, e)
    figs = _figures_written(tmp_path, t, y + 7.5, 1 / terms[0]["freq"], t[0], (grid, before, after))
    assert set(figs) == {"light_curve", "periodogram", "folded", "prewhitening"}
