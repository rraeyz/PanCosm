"""The folded plot stacked by band (plans/period.md PER-13): one folded panel per band, sharing the phase axis, each
with its own y range, at the main fold's period and T0."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QCheckBox

from .kit import tokens
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec

translate = QCoreApplication.translate


def set_bands(page, labels):
    """labels: one band (or set) name per point of the light curve just loaded, or None. Kept for this light curve
    only (like the Fold stage's T0) and while the points are the same in number."""
    page.fold_bands = None if labels is None else (page.original, [str(b) for b in labels])
    refresh(page)


def point_bands(page):
    """The current points' band names, or None when the light curve has none or they no longer match its points."""
    kept = getattr(page, "fold_bands", None)
    if not kept or kept[0] is not page.original or not page.time or len(kept[1]) != len(page.time):
        return None
    return kept[1]


def band_names(page):
    """The bands in the order they first appear; fewer than two: nothing to stack."""
    labels = point_bands(page)
    return list(dict.fromkeys(labels)) if labels else []


def refresh(page):
    """Enables the "Bands stacked" box only when the light curve has two bands or more, and says why when not."""
    box = getattr(page, "bands_stacked", None)
    if box is None:
        return
    several = len(band_names(page)) > 1
    box.setEnabled(several)
    box.setToolTip(
        translate("PeriodWindow", "Draws one folded panel per band, stacked, on the same phase axis, each with its "
                  "own vertical range, at the fold's period and T0")
        if several
        else translate("PeriodWindow", "The light curve has one band only: there is nothing to stack")
    )  # fmt: skip


def stacked_figure(page, phase, stride=1):
    """One panel per band of the points folded to phase (every stride-th point), the panels sharing the phase axis;
    colours from the series palette in band order."""
    labels = np.asarray(point_bands(page))[::stride]
    flux = np.asarray(page.flux, float)[::stride]
    err = None if page.err is None else np.asarray(page.err, float)[::stride]
    quantity = page._data_name()
    panels = []
    for i, band in enumerate(band_names(page)):
        sel = labels == band
        colour = tokens.SERIES[i % len(tokens.SERIES)]
        points = SeriesSpec(band, phase[sel], flux[sel], yerr=None if err is None else err[sel], colour=colour, size=4)
        y = AxisSpec(translate("PeriodWindow", "{quantity} ({band})").format(quantity=quantity, band=band),
                     invert=page.magnitudes)  # fmt: skip
        panels.append(PanelSpec(AxisSpec(translate("PeriodWindow", "Phase")), y, [points]))
    return FigureSpec(panels, shared_x=True)


def stacked_fold(page, phase, stride=1):
    """Draws the stacked fold instead of the page's own when the box is on and the light curve has bands; True then."""
    refresh(page)
    box = getattr(page, "bands_stacked", None)
    if box is None or not box.isChecked() or len(band_names(page)) < 2:
        return False
    page.plot.set_figure(stacked_figure(page, np.asarray(phase), stride))
    return True


def bands_checkbox(page, lay, parent):
    """The "Bands stacked" box, into the Fold stage's layout; toggling it refolds."""
    box = page.bands_stacked = QCheckBox(parent)
    box.setText(translate("PeriodWindow", "Bands stacked"))
    box.toggled.connect(lambda _: page.best and page.periodogram and page._plot_phase())
    lay.addWidget(box)
    refresh(page)
    return box
