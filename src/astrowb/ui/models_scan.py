"""Scan a parameter of the light-curve model (plans/models.md MOD-13): one fitted parameter held on a grid, the
other ticked ones refitted at each value (the models.eb_scan step, off the GUI thread); χ² against the parameter
with the minimum and its 1σ range, and the best value taken back into the table as the new start."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..models.fit import BOUNDS, NAMES
from . import models_bounds
from .kit import tokens
from .messages import translate as translate_message
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .plot.toolbar import plot_box

translate = QCoreApplication.translate


def attach(page, run):
    """A "Scan a parameter…" button beside Fit; run(inputs, params, on_done, on_fail) starts the step."""
    button = page.scan_button = QPushButton(translate("ModelsScan", "Scan a parameter…"), page)
    button.setToolTip(
        translate(
            "ModelsScan",
            "χ² against one fitted parameter held at each value of a grid, the other ticked parameters refitted: "
            "how sharply the data decide it",
        )
    )
    grid = next(g for g in page.findChildren(QGridLayout) if g.indexOf(page.fit_button) >= 0)
    grid.addWidget(button, grid.rowCount(), 0)
    page.scan_run = run
    button.clicked.connect(lambda: open_dialog(page))


def open_dialog(page):
    dlg = getattr(page, "scan_dialog", None) or _dialog(page)
    page.scan_dialog = dlg
    key = dlg.key.currentData()
    dlg.key.clear()
    for r, name in enumerate(NAMES):
        if page.checks[name].isChecked():
            dlg.key.addItem(page.table.item(r, 0).text(), name)
    if key in NAMES and dlg.key.findData(key) >= 0:
        dlg.key.setCurrentIndex(dlg.key.findData(key))
    dlg.open()
    return dlg


def _dialog(page):
    dlg = QDialog(page)
    dlg.setWindowTitle(translate("ModelsScan", "Scan a parameter"))
    dlg.resize(640, 520)
    lay = QVBoxLayout(dlg)
    row = QHBoxLayout()
    dlg.key = QComboBox(dlg)
    dlg.low, dlg.high = QDoubleSpinBox(dlg), QDoubleSpinBox(dlg)
    for box in (dlg.low, dlg.high):
        box.setRange(-1e9, 1e9)
        box.setDecimals(6)
    dlg.steps = QSpinBox(dlg)
    dlg.steps.setRange(3, 201)
    dlg.steps.setValue(11)
    dlg.steps.setToolTip(translate("ModelsScan", "Grid values; each one is a full fit of the other parameters"))
    labels = (translate("ModelsScan", "Parameter"), translate("ModelsScan", "From"), translate("ModelsScan", "To"),
              translate("ModelsScan", "Steps"))  # fmt: skip
    for text, w in zip(labels, (dlg.key, dlg.low, dlg.high, dlg.steps), strict=True):
        row.addWidget(QLabel(text, dlg))
        row.addWidget(w)
    dlg.run = QPushButton(translate("ModelsScan", "Scan"), dlg)
    row.addWidget(dlg.run)
    lay.addLayout(row)
    box, dlg.plot = plot_box(dlg)
    lay.addWidget(box, 1)
    dlg.status = QLabel(dlg)
    dlg.status.setWordWrap(True)
    lay.addWidget(dlg.status)
    dlg.use = QPushButton(translate("ModelsScan", "Use the best value as the start"), dlg)
    dlg.use.setEnabled(False)
    lay.addWidget(dlg.use)
    dlg.result = None
    dlg.key.currentIndexChanged.connect(lambda _i: _default_range(page, dlg))
    dlg.run.clicked.connect(lambda: request(page, dlg))
    dlg.use.clicked.connect(lambda: use_best(page, dlg))
    return dlg


def _default_range(page, dlg):
    """The start value ± 20 % (± 0.1 at zero), inside the engine's limits of the parameter."""
    key = dlg.key.currentData()
    if key is None:
        return
    try:
        value = float(page.table.item(NAMES.index(key), 1).text())
    except ValueError:
        return
    half = 0.2 * abs(value) or 0.1
    lo, hi = BOUNDS[key]
    dlg.low.setValue(max(value - half, lo))
    dlg.high.setValue(min(value + half, hi))


def request(page, dlg):
    key = dlg.key.currentData()
    if key is None or not page.file.text():
        dlg.status.setText(translate("ModelsScan", "Choose a light-curve file and tick the parameter to scan."))
        return
    try:
        start = page._start()
        bounds = models_bounds.read(page.table, NAMES)
        models_bounds.check(page.table, NAMES, start, bounds)
    except ValueError as e:
        dlg.status.setText(translate_message(e))
        return
    if not dlg.low.value() < dlg.high.value():
        dlg.status.setText(translate("ModelsScan", "The scan needs From below To."))
        return
    inputs = {"light_curve": page.file.text(), "start": start}
    params = {"key": key, "low": dlg.low.value(), "high": dlg.high.value(), "steps": dlg.steps.value(),
              "free": [n for n in NAMES if page.checks[n].isChecked()], "ld1": [s.value() for s in page.ld[0]],
              "ld2": [s.value() for s in page.ld[1]], "exposure": page.exposure.value(), "bounds": bounds}  # fmt: skip
    dlg.status.setText(translate("ModelsScan", "Scanning…"))
    dlg.use.setEnabled(False)
    page.scan_run(inputs, params, lambda out: show(dlg, out["scan"]), dlg.status.setText)


def show(dlg, r):
    dlg.result = r
    name = dlg.key.itemText(max(dlg.key.findData(r["key"]), 0)) or r["key"]
    series = [
        SeriesSpec("χ²", r["grid"], r["chi2"], kind="line"),
        SeriesSpec("χ²", r["grid"], r["chi2"], size=5),
        SeriesSpec(
            translate("ModelsScan", "1σ range"),
            [r["low"]],
            [r["high"]],
            kind="span",
            alpha=0.15,
            colour=tokens.role("target"),
        ),  # fmt: skip
        SeriesSpec(translate("ModelsScan", "minimum"), [r["best"]], kind="vline", colour=tokens.role("saturated")),
    ]
    dlg.plot.set_figure(FigureSpec([PanelSpec(AxisSpec(name), AxisSpec("χ²"), series)]))
    sharp = r["verdict"] == "sharp"
    verdict = (translate("ModelsScan", "the data decide it sharply") if sharp
               else translate("ModelsScan", "the data decide it only weakly"))  # fmt: skip
    dlg.status.setText(
        translate("ModelsScan", "Best {name} = {best:.6g}, 1σ range on the grid {low:.6g} to {high:.6g}; {verdict} "
                  "(χ² rises by {rise:.0f} χ²ᵣ across the grid).").format(
            name=name, best=r["best"], low=r["low"], high=r["high"], verdict=verdict, rise=r["depth"])
    )  # fmt: skip
    dlg.use.setEnabled(True)


def use_best(page, dlg):
    r = dlg.result
    row = NAMES.index(r["key"])
    page.edit(translate("ModelsScan", "scanned value"), lambda: page.table.item(row, 1).setText(f"{r['best']:.8g}"))
