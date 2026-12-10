"""The Light curves window's Eclipse times tab (OC-3): every eclipse of the Period search tab's light curve timed by
the step `timeseries.eclipse_times` (the star's own template), shown in a table and sent to the O−C list."""

from PySide6.QtCore import QCoreApplication, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .kit.table_view import DataTable
from .messages import translate as translate_message

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("EclipseTimes", "…") calls


def _number(edit):
    try:
        return float(edit.text().replace(",", "."))
    except ValueError:
        return None


class EclipseTimesTab(QWidget):
    """Ephemeris (from the period search or typed), data mode, odd/even averaging; Run; the times; Send to O−C."""

    run_requested = Signal(dict, dict)  # inputs, params: the window runs the step and calls show_result / show_error
    send_requested = Signal(list)  # [(time, error, kind)] for the O−C list

    def __init__(self, period_page, parent=None):
        super().__init__(parent)
        self.period_page, self.result, self._filled, self._averaged = period_page, None, None, False
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.t0, self.period = QLineEdit(self), QLineEdit(self)
        self.t0.setToolTip(translate("EclipseTimes", "Time of a primary minimum (the light curve's time unit)"))
        self.period.setToolTip(
            translate("EclipseTimes", "Period in days; filled from the Period search tab's result when there is one")
        )
        self.mode = QComboBox(self)
        for text, key in (
            (translate("EclipseTimes", "Automatic"), "auto"),
            (translate("EclipseTimes", "Dense (one time per eclipse)"), "dense"),
            (translate("EclipseTimes", "Sparse (one time per chunk)"), "sparse"),
        ):
            self.mode.addItem(text, key)
        self.mode.setToolTip(
            translate(
                "EclipseTimes",
                "Dense: continuous data (TESS, Kepler); sparse: surveys, the points near eclipses taken in chunks of "
                "ten; automatic: dense when the points are closer than 1/50 of the period",
            )
        )
        self.odd_even = QCheckBox(translate("EclipseTimes", "Average odd and even cycles"), self)
        self.odd_even.setToolTip(
            translate("EclipseTimes", "Cycles 2n and 2n+1 as one point, so a spot's alternating shift cancels")
        )
        form.addRow(translate("EclipseTimes", "T0"), self.t0)
        form.addRow(translate("EclipseTimes", "Period (d)"), self.period)
        form.addRow(translate("EclipseTimes", "Data"), self.mode)
        form.addRow(self.odd_even)
        lay.addLayout(form)
        row = QHBoxLayout()
        self.run_button = QPushButton(translate("EclipseTimes", "Time all eclipses"), self)
        self.run_button.setToolTip(
            translate("EclipseTimes", "Times every eclipse of the Period search tab's light curve by its own template")
        )
        self.run_button.clicked.connect(self._run)
        self.send_button = QPushButton(translate("EclipseTimes", "Send to O−C"), self)
        self.send_button.setToolTip(translate("EclipseTimes", "The times into the O−C window's list of minima"))
        self.send_button.setEnabled(False)
        self.send_button.clicked.connect(self._send)
        row.addWidget(self.run_button)
        row.addWidget(self.send_button)
        row.addStretch(1)
        lay.addLayout(row)
        self.status = QLabel(translate("EclipseTimes", "Load a light curve in the Period search tab."), self)
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        self.table = DataTable(self)
        lay.addWidget(self.table, 1)

    def showEvent(self, event):  # noqa: N802 (Qt)
        """The ephemeris from the period search, again whenever that search found a new period."""
        pp = self.period_page
        if pp.best and pp.time and pp.best != self._filled:
            self._filled = pp.best
            self.period.setText(f"{pp.best:.8f}")
            self.t0.setText(f"{float(pp._t0()):.6f}")
        super().showEvent(event)

    def _run(self):
        pp = self.period_page
        t0, period = _number(self.t0), _number(self.period)
        if not pp.time:
            return self.show_error(translate("EclipseTimes", "Load a light curve in the Period search tab first."))
        if t0 is None or not period or period <= 0:
            return self.show_error(translate("EclipseTimes", "Give T0 and a period above zero."))
        params = {"t0": t0, "period": period, "mode": self.mode.currentData(),
                  "odd_even": self.odd_even.isChecked(), "magnitudes": bool(pp.magnitudes)}  # fmt: skip
        self._averaged = params["odd_even"]
        self.status.setText(translate("EclipseTimes", "Timing the eclipses…"))
        self.run_requested.emit({"time": list(pp.time), "flux": list(pp.flux)}, params)

    def show_error(self, message):
        self.status.setText(translate_message(message))

    def show_result(self, out):
        self.result = r = out["eclipses"]
        rows = [[c, round(t, 6), round(e * 86400, 1), k]
                for c, t, e, k in zip(r["cycle"], r["time"], r["error"], r["kind"], strict=True)]  # fmt: skip
        self.table.set_data(
            [
                translate("EclipseTimes", "Cycle"),
                translate("EclipseTimes", "Time (BJD)"),
                translate("EclipseTimes", "Error (s)"),
                translate("EclipseTimes", "Kind"),
            ],
            rows,
        )
        mode = translate("EclipseTimes", "dense") if r["mode"] == "dense" else translate("EclipseTimes", "sparse")
        text = translate("EclipseTimes", "{n} eclipses timed ({mode} data).").format(n=len(rows), mode=mode)
        averaged = self._averaged
        if averaged:  # half cycles: the O−C list counts cycles from each time, so an average would land P/2 off
            text += " " + translate(
                "EclipseTimes", "{d} cycles without a partner left out; averages are not sent to O−C."
            ).format(d=r["dropped"])
        self.send_button.setEnabled(bool(rows) and not averaged)
        self.status.setText(text)

    def _send(self):
        r = self.result or {}
        self.send_requested.emit(list(zip(r.get("time", []), r.get("error", []), r.get("kind", []), strict=True)))


def connect(main, tab):
    """The step run off the interface thread by the window; the times into the O−C list, its window opened."""
    tab.run_requested.connect(
        lambda inputs, params: main.run_step_for(
            "timeseries", "timeseries.eclipse_times", inputs, params, on_done=tab.show_result, on_fail=tab.show_error
        )
    )
    tab.send_requested.connect(  # the Period search tab does not keep the light curve's time scale: sent as given
        lambda rows: (
            [main.oc_page.add_minimum(t, e, "this work (template)", k) for t, e, k in rows],
            main.open_area("oc"),
        )
    )
