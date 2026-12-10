"""The Fold stage's period slider, keys, colour by cycle, T0 choices and "P or 2P?" (plans/period.md PER-5)."""

import numpy as np
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QFormLayout, QPushButton, QSlider

from .fold_bands import bands_checkbox
from .kit.fields import ChoiceField, NumberField
from .messages import translate as message
from .plot.spec import SeriesSpec

translate = QCoreApplication.translate

SLIDER_STEPS = 50  # the slider spans ± this many resolution elements around the period it was centred on
DRAG_POINTS = 20_000  # at most this many points are folded while the slider is dragged; all on release


def resolution_step(time, period):
    """One resolution element of the data (1 / time span in frequency) as a step in period: P² / T."""
    t = np.asarray(time, float)
    return period**2 / max(float(np.ptp(t)), 1e-9)


def colourbar_label(series):
    """The colour bar's label of a panel whose points are coloured by cycle; None otherwise."""
    return translate("PeriodWindow", "Cycle") if any(s.values is not None for s in series) else None


def folded_series(page, phase, stride=1):
    """The data points against phase, every stride-th one (ids stay the full indices, for clicks), coloured by
    cycle number when the Fold stage asks for it."""
    n = len(page.time)
    idx = np.arange(0, n, stride)
    cycles = None
    if getattr(page, "fold_colour", "set") == "cycle":
        cycles = np.floor((np.asarray(page.time, float)[idx] - page._t0()) / page.best)
    return SeriesSpec(page._data_name(), phase, np.asarray(page.flux)[idx],
                      yerr=None if page.err is None else np.asarray(page.err)[idx],
                      alpha=0.5 if page.phase_bins.value() else 1, size=4, pickable=True, ids=idx,
                      values=cycles)  # fmt: skip


def fold_key(page, key, modifiers):
    """Keys over the plot: ← → one resolution element (Shift: a tenth), Ctrl+← → the neighbouring peak, 2 double,
    H half, 3 three times the period. True when the key was used."""
    factors = {Qt.Key_2: 2.0, Qt.Key_H: 0.5, Qt.Key_3: 3.0}
    if key in factors:
        page.fold_times(factors[key])
        return True
    if key not in (Qt.Key_Left, Qt.Key_Right) or not getattr(page, "periodogram", None):
        return False
    sign = 1 if key == Qt.Key_Right else -1
    if modifiers & Qt.ControlModifier:
        page.step_peak(sign)
        return True
    step = resolution_step(page.time, page.best) / (10 if modifiers & Qt.ShiftModifier else 1)
    page.fold_times((page.best + sign * step) / page.best)
    return True


class PeriodSlider(QSlider):
    """± SLIDER_STEPS resolution elements around the period it was last centred on; the plot refolds while dragging
    on at most DRAG_POINTS points (every k-th one) and on all of them when the slider is let go."""

    def __init__(self, page, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.page, self.anchor = page, None
        self.setRange(-SLIDER_STEPS, SLIDER_STEPS)
        self.setPageStep(5)
        self.setToolTip(translate("PeriodWindow", "Fine-tunes the folding period by ± 50 resolution elements "
                                  "(1 / time span in frequency); the plot refolds as you drag"))  # fmt: skip
        self.valueChanged.connect(self._moved)
        self.sliderReleased.connect(lambda: self._ready() and self.page._plot_phase())
        draw = page._plot_phase

        def plot_phase(stride=1):  # every refold, whatever moved the period, recentres the slider on it
            draw(stride)
            self.centre()

        page._plot_phase = plot_phase

    def _ready(self):
        return bool(self.page.best and getattr(self.page, "periodogram", None) and self.page.time)

    def step(self):
        return resolution_step(self.page.time, self.anchor)

    def period(self):
        return self.anchor + self.value() * self.step()

    def centre(self):
        if self.anchor is None or not np.isclose(self.period(), self.page.best, rtol=1e-12, atol=0):
            self.anchor = self.page.best
            self.blockSignals(True)
            self.setValue(0)
            self.blockSignals(False)

    def _moved(self, _value):
        if not self._ready() or self.anchor is None:
            return
        self.page.best = self.period()
        stride = -(-len(self.page.time) // DRAG_POINTS) if self.isSliderDown() else 1
        self.page.result.setText(translate("PeriodWindow", "Folded at {p:.6f} d.").format(p=self.page.best))
        self.page._plot_phase(stride)


def t0_choice(page, choice, typed):
    """The reference time of phase 0: the faintest point (None, the page's own), the time of the primary minimum
    (fold.eclipses on the folded curve), of the binned maximum, or typed. Kept until another star is loaded."""
    from ..timeseries import fold

    page.fold_t0 = None
    if choice == "point" or not page.time:
        return None
    if choice == "typed":
        page.fold_t0 = (page.original, float(typed))
        return page.fold_t0[1]
    if not page.best:
        return None
    t, y = np.asarray(page.time, float), np.asarray(page.flux, float)
    dips = -y if page.magnitudes else y  # minima as dips in either unit
    t0 = page._t0()
    if choice == "min":
        phase = fold.eclipses(t, dips, page.best, t0)["primary_phase"]
    else:
        centres, med, _ = fold.binned(t, dips, page.best, t0)
        phase = centres[np.nanargmax(med)]
    page.fold_t0 = (page.original, float(t0 + phase * page.best))
    return page.fold_t0[1]


def p_or_2p_text(page):
    """Runs fold.p_or_2p on the folded period; its verdict with the odd / even depth difference and significance."""
    from ..timeseries import fold

    t, y = np.asarray(page.time, float), np.asarray(page.flux, float)
    try:
        out = fold.p_or_2p(t, -y if page.magnitudes else y, page.best, page._t0())
    except (ValueError, np.linalg.LinAlgError) as e:
        page.result.setText(message(e))
        return page.result.text(), None
    odd, even = out["depths"]
    text = translate("PeriodWindow", "P or 2P? Folded on 2P the odd and even minima differ by {d:.3g} ({z:.1f} σ).")
    text = text.format(d=abs(odd - even), z=out["z"]) + " " + (
        translate("PeriodWindow", "Beyond 3 σ: the orbital period is 2P = {p:.6f} d.").format(p=out["period"])
        if out["period"] > page.best
        else translate("PeriodWindow", "Within 3 σ: P = {p:.6f} d stands.").format(p=page.best)
    )  # fmt: skip
    page.result.setText(text)
    return text, out["period"]


def add_fold_controls(page, lay, box):
    """The slider, the colour and T0 choices and the "P or 2P?" buttons, into the Fold stage's layout."""
    form = QFormLayout()
    page.period_slider = PeriodSlider(page, box)
    form.addRow(translate("PeriodWindow", "Period"), page.period_slider)
    colour = ChoiceField([("set", translate("PeriodWindow", "Set / band")),
                          ("cycle", translate("PeriodWindow", "Cycle number"))], "set", box)  # fmt: skip
    colour.setToolTip(translate("PeriodWindow", "Colours the folded points by their cycle number: a wrong period "
                                "shows as a drift of colour across the phase"))  # fmt: skip
    form.addRow(translate("PeriodWindow", "Colour by"), colour)
    t0 = ChoiceField([("point", translate("PeriodWindow", "Faintest point")),
                      ("min", translate("PeriodWindow", "Time of minimum")),
                      ("max", translate("PeriodWindow", "Time of maximum")),
                      ("typed", translate("PeriodWindow", "Typed"))], "point", box)  # fmt: skip
    t0.setToolTip(translate("PeriodWindow", "Phase 0: the faintest point, the primary minimum of the folded curve, "
                            "its binned maximum, or the time typed below"))  # fmt: skip
    form.addRow(translate("PeriodWindow", "T0"), t0)
    typed = NumberField(0.0, 0.0, 1e8, 0.001, 5, "d", parent=box)
    typed.setToolTip(translate("PeriodWindow", "The time of phase 0 when T0 is “Typed” (the data's time scale)"))
    form.addRow(translate("PeriodWindow", "Typed T0"), typed)
    lay.addLayout(form)
    bands_checkbox(page, lay, box)  # PER-13
    both = QPushButton(translate("PeriodWindow", "P or 2P?"), box)
    both.setToolTip(translate("PeriodWindow", "Folds on twice the period and compares the odd and even minima: "
                              "different depths (beyond 3 σ) make 2P the orbital period"))  # fmt: skip
    use = QPushButton(translate("PeriodWindow", "Use 2P"), box)
    use.setToolTip(translate("PeriodWindow", 'Folds on twice the period, as "P or 2P?" advised'))
    use.setEnabled(False)
    lay.addWidget(both)
    lay.addWidget(use)

    def refold():
        if page.period_slider._ready():
            page._plot_phase()

    def set_colour():
        page.fold_colour = colour.value()
        refold()

    def set_t0():
        try:
            t0_choice(page, t0.value(), typed.value())
        except (ValueError, np.linalg.LinAlgError) as e:
            page.result.setText(message(e))
        refold()

    def judge():
        if page.period_slider._ready():
            use.setEnabled(p_or_2p_text(page)[1] not in (None, page.best))

    colour.currentIndexChanged.connect(set_colour)
    t0.currentIndexChanged.connect(set_t0)
    typed.valueChanged.connect(lambda _v: t0.value() == "typed" and set_t0())
    both.clicked.connect(judge)
    use.clicked.connect(lambda: page.best and (use.setEnabled(False), page.fold_times(2.0)))
    return colour, t0, typed, both, use
