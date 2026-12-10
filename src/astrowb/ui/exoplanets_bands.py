"""The Exoplanets window's "Depth by band" result tab (plans/exoplanets.md EXO-9): after a global fit of nights in two
bands or more, the depth in each band (k free per band, the rest shared; exoplanets.multi_night.depth_by_band) as a
table and a plot with the constant-depth line and its χ². No filter effective-wavelength table is in the repository,
so the bands sit on a categorical axis, blue to red where the name is a known filter."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..photometry.multifilter import ORDER
from .kit import tokens
from .kit.table_view import DataTable
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .plot.toolbar import plot_box

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsBands", "…") calls


def _ordered(rows):
    """Blue to red for known filter names, the others after them in the order met."""
    return sorted(rows, key=lambda r: ORDER.index(r["band"].upper()) if r["band"].upper() in ORDER else len(ORDER))


def _name(band):
    return band or translate("ExoplanetsBands", "(no filter)")


def depth_figure(d):
    """Depth (ppt) against band with error bars and the constant-depth line."""
    rows = _ordered(d["bands"])
    x = list(range(len(rows)))
    ticks = [(i, _name(r["band"])) for i, r in zip(x, rows, strict=True)]
    series = [SeriesSpec(translate("ExoplanetsBands", "depth"), x, [1e3 * r["depth"] for r in rows],
                         yerr=[1e3 * r["depth_err"] for r in rows], kind="errorbars", colour=tokens.role("target")),
              SeriesSpec(translate("ExoplanetsBands", "constant depth"), [1e3 * d["constant"]["depth"]], kind="hline",
                         dash="dash", colour=tokens.role("comparison"))]  # fmt: skip
    x_axis = AxisSpec(translate("ExoplanetsBands", "Band"), limits=(-0.5, len(rows) - 0.5), ticks=ticks)
    return FigureSpec([PanelSpec(x_axis, AxisSpec(translate("ExoplanetsBands", "Depth"), "ppt"), series)])


def table_rows(d):
    return [[_name(r["band"]), r["nights"], f"{r['k']:.5f} ± {r['k_err']:.5f}",
             f"{1e3 * r['depth']:.3f} ± {1e3 * r['depth_err']:.3f}"] for r in _ordered(d["bands"])]  # fmt: skip


def bands_dock(win, page):
    """The tab, docked at the first global fit whose nights are in two bands or more."""
    box = QWidget(win)
    plot_widget, plot = plot_box(box, "depth_by_band")
    table, label = DataTable(box), QLabel(box)
    label.setWordWrap(True)
    lay = QVBoxLayout(box)
    lay.addWidget(plot_widget, 3)
    lay.addWidget(table, 2)
    lay.addWidget(label)
    page.bands_plot, page.bands_table, page.bands_label = plot, table, label
    box.hide()
    state = {"docked": False}

    def show(d):
        if not state["docked"]:
            win.add_result_tab("depth_by_band", translate("ExoplanetsBands", "Depth by band"), box)
            box.show()
            state["docked"] = True
        header = [translate("ExoplanetsBands", "Band"), translate("ExoplanetsBands", "Nights"),
                  translate("ExoplanetsBands", "Rp/R★"), translate("ExoplanetsBands", "Depth (ppt)")]  # fmt: skip
        table.set_data(header, table_rows(d))
        plot.set_figure(depth_figure(d))
        label.setText(constant_line(d["constant"]))

    page.show_depth_by_band = show


def constant_line(c):
    return translate(
        "ExoplanetsBands", "Constant depth {depth:.3f} ± {err:.3f} ppt: χ²/dof = {chi2:.2f}/{dof}, p = {p:.2g}"
    ).format(depth=1e3 * c["depth"], err=1e3 * c["depth_err"], chi2=c["chi2"], dof=c["dof"], p=c["p"])
