"""The Clean stage's high-pass and mission-quality rows of the Period search page (plans/period.md PER-2): each is
one undoable edit of the page, like Remove outliers and Bin in time."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QPushButton

from . import messages

translate = QCoreApplication.translate


def add_rows(page, grid):
    """The two rows under the page's edit grid; returns the grid."""
    row = grid.rowCount()
    page.highpass_cutoff = QDoubleSpinBox(page)
    page.highpass_cutoff.setRange(0.001, 1000.0)
    page.highpass_cutoff.setDecimals(3)
    page.highpass_cutoff.setValue(1.0)
    page.highpass_cutoff.setToolTip(translate("PeriodPage", "Cut-off frequency of High-pass in cycles per day"))
    hp = page.highpass_button = QPushButton(translate("PeriodPage", "High-pass (d⁻¹)"), page)
    hp.setToolTip(
        translate(
            "PeriodPage",
            "Removes variations slower than the cut-off (drifts, slow trends) in each part of the curve between "
            "gaps; pulsations well above it stay. Ctrl+Z brings the trend back",
        )
    )
    hp.clicked.connect(lambda: page.edit(translate("PeriodPage", "high-pass"), _high_pass, page))
    page.quality_preset = QComboBox(page)
    for text, key in (
        (translate("PeriodPage", "default flags"), "default"),
        (translate("PeriodPage", "hard flags"), "hard"),
        (translate("PeriodPage", "any flag set"), "any"),
    ):
        page.quality_preset.addItem(text, key)
    page.quality_preset.setToolTip(
        translate(
            "PeriodPage",
            "Which pipeline flags remove a point: default (cadences that are certainly bad, as lightkurve's default "
            "bitmask), hard (also flags that may mark useful ones), or any flag set",
        )
    )
    qb = page.quality_button = QPushButton(translate("PeriodPage", "Remove flagged (mission quality)"), page)
    qb.clicked.connect(lambda: page.edit(translate("PeriodPage", "remove flagged points"), _remove_flagged, page))
    grid.addWidget(hp, row, 0)
    grid.addWidget(page.highpass_cutoff, row, 1)
    grid.addWidget(qb, row + 1, 0)
    grid.addWidget(page.quality_preset, row + 1, 1)
    set_quality(page, {})
    return grid


def set_quality(page, lc):
    """Keep the QUALITY bits of a mission light curve by time (they then follow the points through every edit);
    without them the filter is off and its tooltip says why."""
    q = lc.get("quality")
    page.quality = dict(zip(lc["time"], q, strict=True)) if q else {}
    page.quality_flags = lc.get("quality_flags")
    on = bool(page.quality)
    for w in (page.quality_button, page.quality_preset):
        w.setEnabled(on)
    page.quality_button.setToolTip(
        translate("PeriodPage", "Removes the points the mission pipeline flagged in QUALITY; Ctrl+Z brings them back")
        if on
        else translate("PeriodPage", "Only for TESS / Kepler / K2 light curves: this one has no quality flags")
    )


def _high_pass(page):
    if not page.time:
        return
    from ..timeseries import clean

    try:
        y = clean.high_pass(page.time, page.flux, page.highpass_cutoff.value())
    except ValueError as e:
        page.source.setText(messages.translate(e))
        return
    page._edited(page.time, y, translate("PeriodPage", "high-pass"), page._errs())


def _remove_flagged(page):
    if not page.time or not page.quality:
        return
    from ..timeseries import archive

    bits = [page.quality.get(t, 0) for t in page.time]  # binned points have no flags
    keep = ~archive.flagged(bits, page.quality_flags, page.quality_preset.currentData())
    t, y = np.asarray(page.time)[keep], np.asarray(page.flux)[keep]
    page._edited(t, y, translate("PeriodPage", "flagged points removed"), page._errs(keep))
