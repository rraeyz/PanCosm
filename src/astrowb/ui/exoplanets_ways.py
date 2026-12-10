"""The Exoplanets window's three ways in (plans/interface.md UI-16.7, plans/exoplanets.md EXO-W), offered by its
empty state: One transit (a light curve → the transit fit), Ephemeris (several light curves fitted one after the
other → the Mid-times tab's linear ephemeris and O−C) and Global fit (several transit nights and optional radial
velocities → exoplanets.global_fit, one planet for all of them)."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication, Qt, QTimer
from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton

from . import photometry_transit as transit
from .kit.empty import EmptyState
from .messages import translate as message

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsWays", "…") calls


def ways_in(page):
    """The empty state: each way a button with its one-line explanation under it."""
    w = EmptyState("open", translate("ExoplanetsWays", "No light curves yet"),
                   translate("ExoplanetsWays", "Choose how to begin; files can be added later in Data."),
                   (translate("ExoplanetsWays", "One transit"), lambda: page.add_files(None)),
                   (translate("ExoplanetsWays", "Ephemeris"), lambda: ephemeris(page)), parent=page)  # fmt: skip
    third = QPushButton(translate("ExoplanetsWays", "Global fit"), w)
    third.clicked.connect(lambda: global_way(page))
    w.buttons.append(third)
    lines = (
        translate("ExoplanetsWays", "A light curve of one night: fit its transit."),
        translate(
            "ExoplanetsWays", "Several transits: each one fitted, then the ephemeris and O−C of their mid-times."
        ),
        translate("ExoplanetsWays", "Transit nights and radial velocities: one planet fitted to all of them."),
    )
    for b, name in zip(w.buttons, ("one_transit", "ephemeris_way", "global_way"), strict=True):
        b.setObjectName(name)
    lay = w.layout()
    for b in w.buttons:
        lay.removeWidget(b)
    for b, line in zip(w.buttons, lines, strict=True):
        b.setToolTip(line)
        label = QLabel(line, w)
        label.setWordWrap(True)
        label.setProperty("muted", True)
        label.setMaximumWidth(420)
        lay.insertWidget(lay.count() - 1, b, 0, Qt.AlignHCenter)
        lay.insertWidget(lay.count() - 1, label, 0, Qt.AlignHCenter)
    return w


def follow(page):
    """The empty state while no light curve is open; the plot and the values table after."""
    page.ways.setVisible(not page.sets)
    for widget in (page.plot_widget, page.values):
        widget.setVisible(bool(page.sets))


def ephemeris(page):
    first = len(page.sets)
    page.add_files(None)
    page.queue[:] = range(first, len(page.sets))
    fit_next(page)


def fit_next(page):
    """The next file of the Ephemeris queue chosen and fitted; show_fit calls it again after each fit."""
    if page.queue:
        page.current = page.queue.pop(0)
        page.table.table.selectRow(page.current)
        page.fit()


def after_fit(page):
    if page.queue:
        QTimer.singleShot(0, lambda: fit_next(page))  # after the result tabs have shown this fit


def global_way(page):
    page.add_files(None)
    if page.sets:
        add_velocities(page)
        page.result.setText(
            translate("ExoplanetsWays", "Set the period (or fill from the archive), then press Global fit.")
        )


def add_velocities(page, path=None):
    """A radial-velocity table (time and velocity columns, an error column if there is one) for the global fit."""
    from .velocity_table import read

    path = path or QFileDialog.getOpenFileName(page, translate("ExoplanetsWays", "Radial velocities (optional)"), "",
                                               "Tables (*.csv *.txt *.dat);;*")[0]  # fmt: skip
    if not path:
        return
    try:
        rows = read(path)
    except (OSError, ValueError, KeyError) as e:
        page.result.setText(
            translate("ExoplanetsWays", "Cannot read {file}: {error}").format(file=Path(path).name, error=message(e))
        )
        return
    page.velocities = {"time": [r["bjd"] for r in rows], "rv": [r["rv"] for r in rows],
                       "rv_err": [r["rv_err"] for r in rows]}  # fmt: skip
    page.rv_button.setText(translate("ExoplanetsWays", "Radial velocities: {n} points").format(n=len(rows)))


def global_fit(page):
    if not page.sets:
        page.result.setText(translate("ExoplanetsPage", "Open a light curve first."))
        return
    t0, k0 = transit.starts(page.sets[0][1])
    params = {"period": page.period.value(), "tc": page.tc.value() or t0, "k": page.k.value() or k0,
              "a_rs": page.a_rs.value(), "b": page.b.value(), "u1": page.u1.value(), "u2": page.u2.value(),
              "mcmc_steps": page.mcmc.value()}  # fmt: skip
    inputs = {"light_curves": [lc for _, lc in page.sets]}
    if page.velocities:
        inputs["velocities"] = page.velocities
    page.result.setText(translate("ExoplanetsWays", "Fitting the transits and velocities together…"))
    page.global_fit_requested.emit(inputs, params)


def show_global(page, out):
    g = out.get("global_fit", out)
    header = [translate("ExoplanetsPage", "Parameter"), translate("ExoplanetsPage", "Value"),
              translate("ExoplanetsPage", "Error")]  # fmt: skip
    page.values.set_data(header, [[n, g["values"][n], g["errors"].get(n, "")] for n in g["names"]])
    page.result.setText(
        translate("ExoplanetsWays", "Global fit: {n} transit nights, {m} radial velocities.").format(
            n=g["nights"], m=g["velocities"]
        )
    )
    if hasattr(page, "show_rv_periodogram"):  # the window's tab (ui/exoplanets_rv); a bare page has none
        page.show_rv_periodogram(g)
    if g.get("depth_by_band") and hasattr(page, "show_depth_by_band"):  # ui/exoplanets_bands
        page.show_depth_by_band(g["depth_by_band"])
    elif "depth_by_band" in g and g["nights"] > 1:  # an older run has no key
        page.result.setText(
            page.result.text() + "\n" + translate("ExoplanetsWays", "All nights are in one band: no depth by band.")
        )
    for key in ("fit", "results"):
        page.stage_done.emit(key)
