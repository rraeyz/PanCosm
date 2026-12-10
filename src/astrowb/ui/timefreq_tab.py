"""The Light curves window's Time–frequency tab (PER-9): the step `timeseries.timefreq` (WWZ or the sliding GLS) on
the Period search tab's light curve, drawn under the light curve on a shared time axis, with its ridge."""

import numpy as np
from PySide6.QtCore import QCoreApplication, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from .kit import tokens
from .messages import translate as translate_message
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .plot.toolbar import plot_box

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("TimeFreq", "…") calls


def _spin(parent, low, high, decimals, value, tip):
    box = QDoubleSpinBox(parent)
    box.setRange(low, high)
    box.setDecimals(decimals)
    box.setValue(value)
    box.setToolTip(tip)
    return box


class TimeFreqTab(QWidget):
    """Method, frequency range, c (WWZ) or the window (sliding GLS); Compute; the two-panel figure."""

    run_requested = Signal(dict, dict)  # inputs, params: the window runs the step and calls show_result / show_error

    def __init__(self, period_page, parent=None):
        super().__init__(parent)
        self.period_page, self.result = period_page, None
        split = QSplitter(Qt.Horizontal, self)
        left = QWidget(self)
        lay = QVBoxLayout(left)
        self.form = form = QFormLayout()
        self.method = QComboBox(self)
        self.method.addItem(translate("TimeFreq", "Weighted wavelet Z-transform (WWZ)"), "wwz")
        self.method.addItem(translate("TimeFreq", "Sliding GLS periodogram"), "sliding_gls")
        self.method.setToolTip(
            translate(
                "TimeFreq",
                "WWZ (Foster 1996) suits uneven data; the sliding GLS is "
                "the periodogram of the points in a window moved along the light curve",
            )
        )
        self.f_min = _spin(self, 0.0001, 10000, 4, 0.1, translate("TimeFreq", "Lowest frequency of the map (c/d)"))
        self.f_max = _spin(self, 0.0001, 10000, 4, 5.0, translate("TimeFreq", "Highest frequency of the map (c/d)"))
        self.c = _spin(self, 0.0001, 1, 4, 0.0125, translate("TimeFreq", "Smaller c: sharper in frequency, blurrier "
                                                             "in time (Foster: 0.0125)"))  # fmt: skip
        self.window = _spin(self, 0, 1e6, 2, 0, translate("TimeFreq", "Longer window: sharper in frequency, blurrier "
                                                          "in time; 0: a tenth of the time span"))  # fmt: skip
        form.addRow(translate("TimeFreq", "Method"), self.method)
        form.addRow(translate("TimeFreq", "Lowest frequency (c/d)"), self.f_min)
        form.addRow(translate("TimeFreq", "Highest frequency (c/d)"), self.f_max)
        form.addRow(translate("TimeFreq", "Decay constant c"), self.c)
        form.addRow(translate("TimeFreq", "Window (d)"), self.window)
        lay.addLayout(form)
        self.method.currentIndexChanged.connect(self._method_changed)
        self._method_changed()
        self.run_button = QPushButton(translate("TimeFreq", "Compute"), self)
        self.run_button.setToolTip(translate("TimeFreq", "The time–frequency map of the Period search tab's light "
                                             "curve and its ridge (the strongest frequency at each time)"))  # fmt: skip
        self.run_button.clicked.connect(self._run)
        lay.addWidget(self.run_button)
        self.status = QLabel(translate("TimeFreq", "Load a light curve in the Period search tab."), self)
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        lay.addStretch(1)
        split.addWidget(left)
        box, self.plot = plot_box(self, "timefreq")
        split.addWidget(box)
        split.setSizes([320, 800])
        QVBoxLayout(self).addWidget(split)

    def _method_changed(self):
        wwz = self.method.currentData() == "wwz"
        self.form.setRowVisible(self.c, wwz)
        self.form.setRowVisible(self.window, not wwz)

    def _run(self):
        pp = self.period_page
        if not pp.time:
            return self.show_error(translate("TimeFreq", "Load a light curve in the Period search tab first."))
        params = {"method": self.method.currentData(), "f_min": self.f_min.value(), "f_max": self.f_max.value(),
                  "c": self.c.value(), "window": self.window.value()}  # fmt: skip
        self.status.setText(translate("TimeFreq", "Computing the map…"))
        self.run_requested.emit({"time": list(pp.time), "flux": list(pp.flux)}, params)

    def show_error(self, message):
        self.status.setText(translate_message(message))

    def show_result(self, out):
        self.result = r = out["timefreq"]
        pp = self.period_page
        times, freqs = np.asarray(r["times"], float), np.asarray(r["freqs"], float)
        grid, ridge = np.asarray(r["map"], float), np.asarray(r["ridge"], float)
        time = AxisSpec(translate("TimeFreq", "Time"), unit="d", time="bjd")
        flux = AxisSpec(translate("TimeFreq", "Magnitude") if pp.magnitudes else translate("TimeFreq", "Relative flux"),
                        invert=bool(pp.magnitudes))  # fmt: skip
        z = translate("TimeFreq", "WWZ") if r["method"] == "wwz" else translate("TimeFreq", "GLS power")
        ridge_name = translate("TimeFreq", "Ridge")
        self.plot.set_figure(FigureSpec([
            PanelSpec(time, flux, [SeriesSpec(translate("TimeFreq", "Light curve"), pp.time, pp.flux, size=3)]),
            PanelSpec(time, AxisSpec(translate("TimeFreq", "Frequency"), unit="c/d"), [
                SeriesSpec(z, times, freqs, kind="image", values=grid),
                SeriesSpec(ridge_name, times, ridge, kind="line", colour=tokens.role("saturated"), width=2, z=2),
            ], height_ratio=2.0, colourbar=z),
        ]))  # fmt: skip
        self.status.setText("; ".join(translate_message(n) for n in r["notes"]) or translate("TimeFreq", "Done."))


def connect(main, tab):
    """The step run off the interface thread by the window."""
    tab.run_requested.connect(
        lambda inputs, params: main.run_step_for(
            "timeseries", "timeseries.timefreq", inputs, params, on_done=tab.show_result, on_fail=tab.show_error
        )
    )
