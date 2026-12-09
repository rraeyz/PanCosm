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
