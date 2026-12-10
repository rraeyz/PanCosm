"""The third-body fit on the O−C diagram (plans/oc.md OC-6.5): the model alone or with its polynomial (ephemeris) and
light-time parts, the 1σ band of the posterior's draws, and the curves extended into the future (dashed)."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel

from .kit import tokens
from .plot.spec import SeriesSpec

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("OcLtteView", "…") calls
YEAR = 365.25
# oc_models' chain names → ltte.parts' row names (one orbit)
NAMES = {"t0": "T0", "period": "P", "amplitude": "A_1", "p3": "P3_1", "t3": "T3_1", "e": "e_1", "omega": "omega_1"}


def add_controls(page):
    """The "Show" and "Extend by" choices under the O−C plot, with the band's note; a change redraws a third body."""
    row = QHBoxLayout()
    page.ltte_show = QComboBox(page)
    page.ltte_show.addItems(
        [translate("OcLtteView", "Model"), translate("OcLtteView", "Model, polynomial and LTTE parts")]
    )
    page.ltte_show.setToolTip(
        translate(
            "OcLtteView",
            "The third-body model alone, or with its parts: the polynomial ephemeris and the light-time term "
            "(they sum to the model)",
        )
    )
    page.ltte_extend = QDoubleSpinBox(page)
    page.ltte_extend.setRange(0, 50)
    page.ltte_extend.setDecimals(1)
    page.ltte_extend.setSuffix(translate("OcLtteView", " yr"))
    page.ltte_extend.setToolTip(
        translate("OcLtteView", "Draws the model past the last minimum by this many years (dashed: a prediction)")
    )
    page.ltte_note = QLabel(page)
    page.ltte_note.setWordWrap(True)
    for w in (page.ltte_show, page.ltte_extend):
        w.setEnabled(False)  # until a third-body fit
    row.addWidget(QLabel(translate("OcLtteView", "Show"), page))
    row.addWidget(page.ltte_show)
    row.addWidget(QLabel(translate("OcLtteView", "Extend by"), page))
    row.addWidget(page.ltte_extend)
    row.addWidget(page.ltte_note, 1)
    page.plot.parentWidget().layout().addLayout(row)

    def redraw():
        f = page.fit_result
        if f is not None and hasattr(f, "p3"):
            page._show_oc_model(f, page.fit_minima)

    page.ltte_show.currentIndexChanged.connect(redraw)
    page.ltte_extend.valueChanged.connect(redraw)


def _row(f):
    return {new: float(getattr(f, old)) for old, new in NAMES.items()}


def _samples(f):
    """The posterior's draws as ltte.parts rows, or [] without a posterior."""
    chain = (f.mcmc or {}).get("chain") or {}
    names = chain.get("names", [])
    return [{NAMES[n]: v for n, v in zip(names, s, strict=True) if n in NAMES} for s in chain.get("samples", [])]


def series(page, f):
    """The model curve(s) of a third-body fit as SeriesSpecs (O−C in minutes), as the page's controls ask."""
    from ..timeseries.ltte import band, parts

    for w in (page.ltte_show, page.ltte_extend):
        w.setEnabled(True)
    last = f.epochs.max()
    inside = np.linspace(f.epochs.min(), last, 600)
    future = np.linspace(last, last + page.ltte_extend.value() * YEAR / f.ref_period, 300)
    grids = [(inside, "")] + ([(future, "dash")] if future[-1] > last else [])
    names = [(translate("OcLtteView", "model"), "saturated")]
    if page.ltte_show.currentIndex() == 1:
        names += [(translate("OcLtteView", "polynomial ephemeris"), "check"),
                  (translate("OcLtteView", "LTTE"), "non_linear")]  # fmt: skip
    out = []
    for grid, dash in grids:
        curves = parts(_row(f), grid, f.ref_t0, f.ref_period)
        for (name, role), y in zip(names, curves, strict=False):
            label = name if not dash else translate("OcLtteView", "{name} (prediction)").format(name=name)
            out.append(SeriesSpec(label, grid, y * 1440, kind="line", colour=tokens.role(role), dash=dash))
    samples = _samples(f)
    page.ltte_note.setText(
        "" if samples else translate("OcLtteView", "No posterior yet: run the posterior (MCMC) for the 1σ band.")
    )
    if samples:
        grid = np.concatenate([g for g, _ in grids])
        low, high = band(samples, grid, f.ref_t0, f.ref_period)
        out.append(SeriesSpec(translate("OcLtteView", "1σ band (posterior)"), grid, (low + high) * 720,
                              yerr=(high - low) * 720, kind="band", colour=tokens.role("saturated")))  # fmt: skip
    return out
