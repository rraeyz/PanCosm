"""The Exoplanets window's "RV residuals" result tab (plans/exoplanets.md EXO-2): the GLS periodogram of the radial
velocities after the global fit's planet, its highest peak with the false-alarm probability, and the fitted planets'
periods as dashed lines, so a peak at one of them (or its alias) is told from a new signal."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from .kit import tokens
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .plot.toolbar import plot_box

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsRv", "…") calls


def rv_figure(pg, planet_periods):
    """Power against period (log) with the highest peak and the planets' periods marked."""
    series = [SeriesSpec(translate("ExoplanetsRv", "power"), pg["period"], pg["power"], kind="line"),
              SeriesSpec(translate("ExoplanetsRv", "highest peak"), [pg["best_period"]], kind="vline",
                         colour=tokens.role("saturated"))]  # fmt: skip
    series += [SeriesSpec(translate("ExoplanetsRv", "fitted planet"), [p], kind="vline", dash="dash",
                          colour=tokens.role("comparison")) for p in planet_periods]  # fmt: skip
    return FigureSpec([PanelSpec(AxisSpec(translate("ExoplanetsRv", "Period"), "d", scale="log"),
                                 AxisSpec(translate("ExoplanetsRv", "Power")), series)])  # fmt: skip


def rv_dock(win, page):
    """The tab, docked at the first global fit; its plot keeps its empty words until a fit with velocities."""
    box = QWidget(win)
    plot_widget, plot = plot_box(box, "rv_periodogram")
    label = QLabel(box)
    label.setWordWrap(True)
    lay = QVBoxLayout(box)
    lay.addWidget(plot_widget, 1)
    lay.addWidget(label)
    page.rv_plot, page.rv_label = plot, label
    box.hide()  # docked at the first global fit, like the other result tabs
    state = {"docked": False}

    def show(g):
        if not state["docked"]:
            win.add_result_tab("rv_periodogram", translate("ExoplanetsRv", "RV residuals"), box)
            box.show()
            state["docked"] = True
        pg = g.get("rv_periodogram")
        if not pg:
            plot.set_figure(FigureSpec([]))
            label.setText("")
            return
        plot.set_figure(rv_figure(pg, [v for n, v in g["values"].items() if n.startswith("period_")]))
        label.setText(
            translate(
                "ExoplanetsRv", "Highest peak of the RV residuals: {p:.3f} d, false-alarm probability {fap:.2g}"
            ).format(p=pg["best_period"], fap=pg["fap"])
        )

    page.show_rv_periodogram = show
