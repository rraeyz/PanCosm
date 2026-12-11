"""The Models window's "Residual checks" result tab (plans/models.md MOD-12 item 7): per data set the residuals
against phase with their binned means and the flagged ranges shaded, their autocorrelation, and a table of the
numbers from models/residuals_check.py (computed in the fit step). Ranges are named by phase and sign only."""

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QSplitter, QWidget

from .kit import tokens
from .kit.table_view import DataTable
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .plot.toolbar import plot_box

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ModelsWindow", "…") calls


def ranges_text(patterns):
    """'residuals high around phase 0.30–0.40; …' or 'none'."""
    words = []
    for start, end, mean in patterns:
        if mean > 0:
            text = translate("ModelsWindow", "residuals high around phase {a:.2f}–{b:.2f}")
        else:
            text = translate("ModelsWindow", "residuals low around phase {a:.2f}–{b:.2f}")
        words.append(text.format(a=start, b=end))
    return "; ".join(words) or translate("ModelsWindow", "none")


def _panels(r, c, name):
    phase = AxisSpec(translate("ModelsWindow", "Phase"))
    shade, red = tokens.role("non_linear"), tokens.role("saturated")
    binned = list(zip(*c["bins"], strict=True)) or ([], [], [])
    res = [SeriesSpec(translate("ModelsWindow", "O−C"), r["phase"], r["residual"], size=3,
                      colour=tokens.role("rejected")),
           SeriesSpec(translate("ModelsWindow", "binned mean"), binned[0], binned[1], yerr=binned[2],
                      kind="errorbars", colour=tokens.role("target")),
           SeriesSpec("0", [0.0], kind="hline", colour=red)]  # fmt: skip
    if c["patterns"]:
        starts, ends, _ = zip(*c["patterns"], strict=True)
        res.insert(0, SeriesSpec(translate("ModelsWindow", "flagged"), starts, ends, kind="span", colour=shade,
                                 alpha=0.25))  # fmt: skip
    lag = list(range(1, len(c["acf"]) + 1))
    acf = [SeriesSpec(translate("ModelsWindow", "autocorrelation"), lag, c["acf"], kind="line", colour=red),
           SeriesSpec("0 ", [0.0], kind="hline", colour=tokens.role("check"))]  # fmt: skip
    return (PanelSpec(phase, AxisSpec(f"{name} O−C"), res),
            PanelSpec(AxisSpec(translate("ModelsWindow", "Lag (points in time order)")),
                      AxisSpec(translate("ModelsWindow", "Autocorrelation")), acf))  # fmt: skip


def add_residual_tab(win, page):
    """Add the tab and wrap page.show_fit so each fit's checks are drawn."""
    split = QSplitter(Qt.Horizontal)
    box, view = plot_box(split, "residual_checks")
    acf_box, acf_view = plot_box(split, "residual_checks")  # beside, not under: stacked, both were unreadable
    table = DataTable()
    table.table.setObjectName("residual_checks_table")
    for w in (box, acf_box, table):
        split.addWidget(w)
    page.residual_plot, page.residual_acf_plot, page.residual_view = view, acf_view, table
    for w in split.findChildren(QWidget):
        w.setFocusPolicy(Qt.NoFocus)  # as the history tabs: Tab must not jump to a tab behind the front one
    dock = win.add_result_tab("residuals", translate("ModelsWindow", "Residual checks"), split)
    win.resizeDocks([dock], [150], Qt.Vertical)  # the plot's size hint would otherwise squeeze the stages above

    def grow(on):  # in front: two fifths of the height, as Photometry's results; at 150 px the plots were unreadable
        if on:
            win.resizeDocks([dock], [max(dock.height(), win.height() * 2 // 5)], Qt.Vertical)

    dock.visibilityChanged.connect(grow)
    show = page.show_fit

    def show_fit(r):
        show(r)
        checks = r.get("residual_checks") or []
        panels, acfs, rows = [], [], []
        for i, c in enumerate(checks):  # shortcut: the window fits one light curve, so r's phase is set 1's
            name = translate("ModelsWindow", "Data set {n}").format(n=i + 1)
            res, acf = _panels(r, c, name)
            panels.append(res)
            acfs.append(acf)
            test = {"shapiro": "Shapiro–Wilk", "normaltest": "D'Agostino–Pearson"}[c["normality"]]
            rows.append([name, c["n"], c["rms"], c["chi2r"], c["dw"], test, c["p"],
                         ranges_text(c["patterns"])])  # fmt: skip
        view.set_figure(FigureSpec(panels, shared_x=False))
        acf_view.set_figure(FigureSpec(acfs, shared_x=False))
        table.set_data([translate("ModelsWindow", "Data set"), translate("ModelsWindow", "Points"), "rms", "χ²ᵣ",
                        "Durbin–Watson", translate("ModelsWindow", "Normality test"), "p",
                        translate("ModelsWindow", "Flagged ranges")], rows)  # fmt: skip

    page.show_fit = show_fit
