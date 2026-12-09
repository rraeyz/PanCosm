"""The period-search report's figure set (plans/period.md PER-16) as FigureSpecs written through ui/plot/publish: the
light curve, the periodogram with its significance levels and the spectral window, the folded curve with the binned
mean, and the amplitude spectrum before / after prewhitening. FigureSpec has no inset, so the window is a short panel
under the periodogram."""

from pathlib import Path

import numpy as np
from PySide6.QtCore import QCoreApplication

from ..timeseries.fourier import bin_phase
from .kit import tokens
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec

translate = QCoreApplication.translate


def figure_set(t, y, period, epoch, periodogram, levels=(), window=None, spectra=None, magnitudes=False, n_bins=50):
    """{name: FigureSpec}. periodogram: (frequencies c/d, power); levels: [(label, power)] drawn as dashed lines;
    window: (frequencies, amplitude) of the spectral window; spectra: (frequencies, amplitude before, amplitude after
    prewhitening). A figure whose data are not given is left out."""
    t, y = np.asarray(t, float), np.asarray(y, float)
    flux = AxisSpec(
        translate("PeriodReport", "Magnitude") if magnitudes else translate("PeriodReport", "Flux"), invert=magnitudes
    )
    freq = AxisSpec(translate("PeriodReport", "Frequency"), "c/d")
    accent = tokens.role("saturated")
    out = {
        "light_curve": FigureSpec(
            [
                PanelSpec(
                    AxisSpec(translate("PeriodReport", "Time"), "d"),
                    flux,
                    [SeriesSpec(translate("PeriodReport", "data"), t, y, size=2)],
                )
            ]
        )
    }
    f, power = (np.asarray(v, float) for v in periodogram)
    series = [SeriesSpec(translate("PeriodReport", "periodogram"), f, power, kind="line")]
    series += [SeriesSpec(label, [level], kind="hline", dash="dash", colour=accent) for label, level in levels]
    panels = [PanelSpec(freq, AxisSpec(translate("PeriodReport", "Power")), series, height_ratio=3)]
    if window is not None:
        wf, wa = (np.asarray(v, float) for v in window)
        panels.append(
            PanelSpec(
                freq,
                AxisSpec(translate("PeriodReport", "Window")),
                [SeriesSpec(translate("PeriodReport", "window"), wf, wa, kind="line")],
            )
        )
    out["periodogram"] = FigureSpec(panels, shared_x=False)
    phase = ((t - epoch) / period + 0.5) % 1 - 0.5
    centres, mean, err, _ = bin_phase(phase, y, n_bins)
    out["folded"] = FigureSpec(
        [
            PanelSpec(
                AxisSpec(translate("PeriodReport", "Phase")),
                flux,
                [
                    SeriesSpec(translate("PeriodReport", "data"), phase, y, size=2, alpha=0.5),
                    SeriesSpec(
                        translate("PeriodReport", "binned mean"), centres, mean, yerr=err, size=4, colour=accent
                    ),
                ],
            )
        ]
    )
    if spectra is not None:
        sf, before, after = (np.asarray(v, float) for v in spectra)
        amp = AxisSpec(translate("PeriodReport", "Amplitude"))
        out["prewhitening"] = FigureSpec(
            [
                PanelSpec(
                    freq, amp, [SeriesSpec(translate("PeriodReport", "before prewhitening"), sf, before, kind="line")]
                ),
                PanelSpec(
                    freq, amp, [SeriesSpec(translate("PeriodReport", "after prewhitening"), sf, after, kind="line")]
                ),
            ]
        )
    return out


def write_figure_set(figures, folder, style="aas", suffix=".pdf"):
    """Each figure as folder/<name><suffix> (plot/publish: journal widths, fonts embedded); the paths written."""
    from .plot.publish import publish

    return [publish(spec, Path(folder) / f"{name}{suffix}", style) for name, spec in figures.items()]


def _levels(page, f_min, f_max):
    """The powers of a 1 % and a 0.1 % false-alarm probability (Baluev 2008, the bound the search step uses) for a
    Lomb–Scargle-type search, which alone has a false-alarm probability; none for the other methods."""
    if page.periodogram.get("fap") is None:
        return []
    from astropy.timeseries import LombScargle

    ls = LombScargle(np.asarray(page.time, float), np.asarray(page.flux, float))
    powers = ls.false_alarm_level([0.01, 0.001], "baluev", minimum_frequency=f_min, maximum_frequency=f_max)
    return [("FAP 1 %", float(powers[0])), ("FAP 0.1 %", float(powers[1]))]


def report_text(page):
    """The peaks table (each period and its error from one sinusoid fitted at the peak, the error from the fit's
    covariance) and the methods paragraph of the page's last search."""
    from ..timeseries import report
    from ..timeseries.fourier import fourier_fit
    from ..timeseries.significance import period_maxima
    from .lightcurve_fold import peak_note

    out, t = page.periodogram, np.asarray(page.time, float)
    periods, power = period_maxima(out["periods"], out["power"], 10)
    faps = out.get("peak_faps") or [None] * len(periods)
    rows = []
    for p, pw, fap in zip(periods, power, faps, strict=False):
        fit = fourier_fit(t, np.asarray(page.flux, float), [1 / p])  # the peak between the grid's trial periods
        f, f_err = fit["freq"][0], fit["freq_err"][0]
        rows.append((float(1 / f), float(f_err / f**2), float(pw), fap, peak_note(out, p)))
    searched = np.asarray(out["periods"], float)
    grid = f"periods {searched.min():.4g} to {searched.max():.4g} d ({searched.size} trial periods)"
    significance = (
        "Baluev's (2008) analytic false-alarm probability"
        if out.get("fap") is not None
        else "the height of the peak alone (this method has no false-alarm probability)"
    )
    method = getattr(page, "_searched_method", None) or page.method.currentData()
    methods = report.methods_text(method, t.size, float(np.ptp(t)), grid, significance)
    return report.peaks_latex(rows) + "\n\n" + methods + "\n"


def write_report(page, folder, frequencies=None):
    """The figure set and report.txt into folder; frequencies: the Frequencies tab's result (its spectra before and
    after prewhitening), if any. The paths written."""
    t, out = np.asarray(page.time, float), page.periodogram
    freqs = 1 / np.asarray(out["periods"], float)
    order = np.argsort(freqs)
    freqs, power = freqs[order], np.asarray(out["power"], float)[order]
    from ..timeseries.fourier import spectral_window

    spectra = None
    if frequencies:
        spectra = (frequencies["grid"], frequencies["spectrum"], frequencies["residual_spectrum"])
    figures = figure_set(t, page.flux, page.best, page._t0(), (freqs, power), _levels(page, freqs[0], freqs[-1]),
                         (freqs, spectral_window(t, freqs)), spectra, page.magnitudes)  # fmt: skip
    paths = write_figure_set(figures, folder)
    text = Path(folder) / "report.txt"
    text.write_text(report_text(page), encoding="utf-8")
    return [*paths, text]
