"""Light curves → Search → Detection limits… (plans/period.md PER-12): signals injected into the Period search tab's
light curve over a period × amplitude grid, the step `timeseries.detection_limits` run off the UI thread, and the
50 % and 90 % recovery contours drawn over the injected grid."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout

from .kit import tokens
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("DetectionLimits", "…") calls
LEVELS = ((0.5, "target"), (0.9, "comparison"))


def _spin(parent, value, low, high, tip):
    box = QSpinBox(parent)
    box.setRange(low, high)
    box.setValue(value)
    box.setToolTip(tip)
    return box


class DetectionLimitsDialog(QDialog):
    def __init__(self, main, period_page, parent=None):
        from .plot.toolbar import plot_box  # pyqtgraph is imported when a plot is first needed

        super().__init__(parent)
        self.main, self.period_page, self.result = main, period_page, None
        self.setWindowTitle(translate("DetectionLimits", "Detection limits"))
        self.resize(760, 560)
        lay, row = QVBoxLayout(self), QHBoxLayout()
        self.shape = QComboBox(self)
        for key, text in (
            ("sinusoid", translate("DetectionLimits", "Sinusoid")),
            ("transit", translate("DetectionLimits", "Transit")),
            ("eclipse", translate("DetectionLimits", "Eclipse")),
        ):
            self.shape.addItem(text, key)
        self.shape.setToolTip(
            translate(
                "DetectionLimits",
                "The injected signal: a sinusoid (searched with Lomb–Scargle), a box-shaped transit or two eclipses "
                "per period, the secondary half as deep (searched with box least squares; for eclipses half the "
                "period also counts)",
            )
        )
        self.size = _spin(self, 10, 2, 50, translate("DetectionLimits", "Periods and amplitudes tried, each"))
        self.n = _spin(self, 10, 1, 200, translate("DetectionLimits", "Signals injected per period and amplitude"))
        self.run_button = QPushButton(translate("DetectionLimits", "Run"), self)
        self.run_button.setToolTip(
            translate(
                "DetectionLimits",
                "Inject signals into the Period search tab's light curve and search each: the fraction found at "
                "the injected period",
            )
        )
        self.run_button.clicked.connect(self.run)
        for label, widget in (
            (translate("DetectionLimits", "Shape"), self.shape),
            (translate("DetectionLimits", "Grid size"), self.size),
            (translate("DetectionLimits", "Injections per cell"), self.n),
        ):
            row.addWidget(QLabel(label, self))
            row.addWidget(widget)
        row.addStretch(1)
        row.addWidget(self.run_button)
        lay.addLayout(row)
        self.status = QLabel(self)
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        box, self.plot = plot_box(self)
        lay.addWidget(box, 1)

    def run(self):
        pp = self.period_page
        if not pp.time or len(pp.time) < 10:
            self.status.setText(translate("DetectionLimits", "Load a light curve in the Period search tab first."))
            return
        params = {"shape": self.shape.currentData(), "size": self.size.value(), "injections": self.n.value()}
        self.run_button.setEnabled(False)
        self.status.setText(translate("DetectionLimits", "Injecting and searching…"))
        self.main.run_step_for(
            "timeseries",
            "timeseries.detection_limits",
            {"time": list(pp.time), "flux": list(pp.flux)},
            params,
            on_done=lambda out: self.show_result(out["limits"]),
            on_fail=self.show_error,
        )

    def show_error(self, message):
        self.run_button.setEnabled(True)
        self.status.setText(message)

    def show_result(self, result):
        from ..timeseries.injection import limit_curve

        self.run_button.setEnabled(True)
        self.result = result
        p, a = np.meshgrid(result["periods"], result["amplitudes"], indexing="ij")
        series = [
            SeriesSpec(
                translate("DetectionLimits", "Injected grid"),
                p.ravel(),
                a.ravel(),
                colour=tokens.role("rejected"),
                size=4,
                alpha=0.35,
            )
        ]
        for level, role in LEVELS:
            pts = np.array(limit_curve(result, level)).reshape(-1, 2)
            name = translate("DetectionLimits", "{n} % recovered").format(n=round(100 * level))
            series.append(SeriesSpec(name, pts[:, 0], pts[:, 1], kind="line", colour=tokens.role(role), width=2))
        axes = (
            AxisSpec(translate("DetectionLimits", "Period"), unit="d", scale="log"),
            AxisSpec(translate("DetectionLimits", "Amplitude or depth"), scale="log"),
        )
        self.plot.set_figure(FigureSpec([PanelSpec(*axes, series)]))
        self.status.setText(
            translate(
                "DetectionLimits",
                "Scatter of the light curve: {s:.3g}; the lines: the amplitude above which "
                "the signal is found that often",
            ).format(s=result["sigma"])  # fmt: skip
        )


def action(main, page, win):
    """The Search menu's Detection limits… entry: the dialog over the Period search tab's light curve."""
    act = QAction(translate("DetectionLimits", "Detection limits…"), win)
    act.setToolTip(
        translate(
            "DetectionLimits", "What could have been detected: injection and recovery over periods and amplitudes"
        )
    )
    act.triggered.connect(lambda: DetectionLimitsDialog(main, page.period_page, win).show())
    return act
