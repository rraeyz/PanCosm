"""The spectral window on the Period search periodogram (plans/period.md PER-4): the window shifted to the best peak
and scaled to its height, so the peaks the sampling alone makes around it stand out from real ones."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QCheckBox

from .kit import tokens
from .plot.spec import SeriesSpec

translate = QCoreApplication.translate


def window_checkbox(page, row):
    """The "Show the spectral window" box at the end of the plot toolbar's row; toggling it redraws the plot."""
    box = page.show_window = QCheckBox(page)
    box.setText(translate("PeriodWindow", "Show the spectral window"))
    box.setToolTip(
        translate(
            "PeriodWindow",
            "Draws the periodogram of the sampling alone, moved to the best peak and scaled to its height: peaks of "
            "the data that it also has (1 d⁻¹, 1 yr⁻¹, gaps) are aliases of the best peak, not new periods",
        )
    )
    box.toggled.connect(lambda _: page.best and page._plot_phase())
    row.addWidget(box)


def shifted_window(t, periods, power, best):
    """window(|f − f_best|) × the best peak's height on the periodogram's own periods."""
    from ..timeseries.fourier import spectral_window

    freqs = 1 / np.asarray(periods, float)
    return spectral_window(t, np.abs(freqs - 1 / best)) * float(np.max(power))


def window_series(page, periods, power):
    """[the window line] when the box is on, else []; its name lists the sampling's own highest peaks."""
    if not page.show_window.isChecked():
        return []
    key = (id(page.periodogram), page.best, len(page.time))
    if getattr(page, "_window_cache", (None,))[0] != key:  # a DFT of the sampling: not redone on every refold
        page._window_cache = (key, _window_line(np.asarray(page.time, float), periods, power, page.best))
    return [page._window_cache[1]]


def _window_line(t, periods, power, best):
    from ..timeseries.significance import window_peaks

    peaks = window_peaks(t, 1 / np.asarray(periods, float), 3)
    name = translate("PeriodWindow", "spectral window")
    if peaks:
        listed = ", ".join(f"{p['frequency']:.4g}" for p in peaks)
        name += " " + translate("PeriodWindow", "(sampling peaks at {f} d⁻¹)").format(f=listed)
    y = shifted_window(t, periods, power, best)
    return SeriesSpec(name, periods, y, kind="line", width=0.7, alpha=0.6, colour=tokens.role("comparison"))
