"""The Period search tab's method chooser and Compare methods (plans/period.md PER-3): every method of the
timeseries.period step run on the same light curve and period range, a row each in a table; a double-click on a
row shows that method's periodogram and folds on its period."""

import numpy as np
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QPushButton

from .fold_bands import band_names, point_bands, set_bands
from .kit.table_view import DataTable
from .messages import translate as message

translate = QCoreApplication.translate


def method_box(page):
    """The method chooser: every method of the timeseries.period step, each with what it suits as its tooltip."""
    box = QComboBox(page)
    for key, label, about in (
        ("lomb-scargle", translate("PeriodPage", "Lomb–Scargle (pulsating stars)"),
         translate("PeriodPage", "Fits a sine wave at every trial period; the power is the share of the variance the "
                   "sine explains (Lomb 1976, Scargle 1982).")),
        ("bls", translate("PeriodPage", "BLS (transits, Algol-type eclipses)"),
         translate("PeriodPage", "Fits a box-shaped dip (depth, duration, phase) at every trial period (Kovács, "
                   "Zucker & Mazeh 2002).")),
        ("pdm", translate("PeriodPage", "PDM (any shape)"),
         translate("PeriodPage", "Folds the data on every trial period and compares the scatter inside phase bins "
                   "with the total scatter (Stellingwerf 1978).")),
        ("anova", translate("PeriodPage", "ANOVA (multi-harmonic, any smooth shape)"),
         translate("PeriodPage", "Fits a Fourier series of two harmonics at every trial period; the F statistic of "
                   "that fit (Schwarzenberg-Czerny 1996).")),
        ("gls", translate("PeriodPage", "Generalised Lomb–Scargle (pulsating stars, weighted)"),
         translate("PeriodPage", "Fits a sine wave with its own mean level at every trial period, each point weighted "
                   "by its error (Zechmeister & Kürster 2009).")),
        ("aovmh", translate("PeriodPage", "Multi-harmonic AoV (eclipsing binaries, any smooth shape)"),
         translate("PeriodPage", "Fits a Fourier series of eight harmonics at every trial period, which resolves "
                   "eclipses as narrow as about 1/16 of the cycle; the analysis-of-variance statistic of that fit "
                   "(Schwarzenberg-Czerny 1996).")),
        ("conditional_entropy", translate("PeriodPage", "Conditional entropy (sparse survey data)"),
         translate("PeriodPage", "Folds the data on every trial period and measures how thin the folded curve is: "
                   "the entropy of the brightness given the phase (Graham et al. 2013). Not for Algol-type "
                   "binaries: it can pick half their period.")),
        ("string_length", translate("PeriodPage", "String length (eclipsing binaries, few points)"),
         translate("PeriodPage", "Folds the data on every trial period and adds the squared differences of "
                   "neighbouring points in phase: the shorter the string, the smoother the fold (Lafler & Kinman "
                   "1965).")),
        ("multiband", translate("PeriodPage", "Multiband Lomb–Scargle (several bands together)"),
         translate("PeriodPage", "Fits a mean per band and a shared Fourier series at every trial period, so bands "
                   "sampled at different times are searched together (VanderPlas & Ivezić 2015).")),
        ("pdm_covers", translate("PeriodPage", "PDM with covers (any shape)"),
         translate("PeriodPage", "Folds the data on every trial period and compares the scatter inside ten phase bins, "
                   "counted twice with the bins shifted by half a bin, with the total scatter (Stellingwerf 1978).")),
        ("jurkevich", translate("PeriodPage", "Jurkevich (eclipsing binaries, any shape)"),
         translate("PeriodPage", "Folds the data on every trial period and adds the squared deviations from the mean "
                   "of each of ten phase bins, over those from the overall mean (Jurkevich 1971).")),
        ("dcdft", translate("PeriodPage", "Date-compensated DFT (pulsating stars)"),
         translate("PeriodPage", "Fits a sine wave and a mean level at every trial period with functions made "
                   "orthogonal over the actual observation times, each point weighted by its error (Ferraz-Mello "
                   "1981).")),
        ("acf", translate("PeriodPage", "Autocorrelation (spotted stars, continuous data)"),
         translate("PeriodPage", "Compares the light curve with itself shifted by every trial period; the first "
                   "repeating peak is the rotation period (McQuillan, Aigrain & Mazeh 2013).")),
        ("falc", translate("PeriodPage", "FALC (asteroids)"),
         translate("PeriodPage", "Fits a Fourier series of four harmonics with a zero point per band at every trial "
                   "period; the lower the scatter about the fit, the higher the power (Harris et al. 1989).")),
    ):  # fmt: skip
        box.addItem(label, key)
        box.setItemData(box.count() - 1, about, Qt.ToolTipRole)
    box.setToolTip(
        translate(
            "PeriodPage",
            "Lomb–Scargle: sine-like curves (pulsations, spots); BLS: short, box-shaped dips; PDM and "
            "ANOVA: curves of any shape, e.g. eclipsing binaries with two minima. The formulas: Guide, "
            "Mathematics of the methods",
        )
    )
    return box


def take_bands(page, labels):
    """A light curve just loaded with a band per point (or None): two bands or more choose the multiband search."""
    set_bands(page, labels)
    if len(band_names(page)) > 1:
        page.method.setCurrentIndex(page.method.findData("multiband"))


def compared(page):
    """The chooser's methods to compare: multiband only when the light curve has two bands or more."""
    keys = [page.method.itemData(i) for i in range(page.method.count())]
    return [m for m in keys if m != "multiband" or len(band_names(page)) > 1]


def search_row(page):
    """Search and, beside it, Compare methods; the comparison's table (hidden until it has rows) is page.compared."""
    row = QHBoxLayout()
    row.addWidget(page.search_button)
    page.compare_button = QPushButton(translate("PeriodCompare", "Compare methods"), page)
    page.compare_button.setEnabled(False)
    page.compare_button.setToolTip(
        translate(
            "PeriodCompare",
            "Searches the light curve with every method over the same period range and tables their best periods; "
            "double-click a row to fold on its period",
        )
    )
    page.compared = DataTable(page)
    page.compared.setToolTip(translate("PeriodCompare", "Double-click a row to fold the light curve on its period"))
    page.compared.table.cellDoubleClicked.connect(lambda r, _: fold_at(page, r))
    page.compared.hide()
    page.compare_runs = {}  # method -> the step's outputs, or the message of its failure
    row.addWidget(page.compare_button)
    return row


def compare(main, page):
    """Every method of the chooser as its own timeseries.period task (off the interface's thread)."""
    page.compare_runs = runs = {}  # a newer comparison replaces this dict: late answers of the old one are dropped
    inputs = {"time": page.time, "flux": page.flux} | ({} if page.err is None else {"err": page.err})
    inputs |= {"point_bands": point_bands(page)} if len(band_names(page)) > 1 else {}
    page.compare_methods = compared(page)
    for m in page.compare_methods:

        def answer(value, m=m):
            if page.compare_runs is runs:
                runs[m] = value
                show(page)

        params = {"method": m, "p_min": page.p_min.value(), "p_max": page.p_max.value()}
        try:
            main.run_step_for(
                "timeseries", "timeseries.period", inputs, params, on_done=answer, on_fail=lambda e, a=answer: a(e)
            )
        except ValueError as e:  # a parameter the step refuses: said in the method's row, never a crash
            answer(e)
    show(page)


def show(page):
    header = [translate("PeriodCompare", "Method"), translate("PeriodCompare", "Best period [d]"),
              translate("PeriodCompare", "Highest power"), translate("PeriodCompare", "FAP"),
              translate("PeriodCompare", "Note")]  # fmt: skip
    cells, keys = [], []
    for m in page.compare_methods:
        out, name = page.compare_runs.get(m), page.method.itemText(page.method.findData(m))
        if not isinstance(out, dict):
            note = translate("PeriodCompare", "searching…") if out is None else message(out)
            cells.append([name, "", "", "", note])
            keys.append(None)
            continue
        peaks = out.get("peaks") or [{}]
        fap = out.get("fap")
        note = message(peaks[0]["note"]) if peaks[0].get("note") else ""
        cells.append([name, f"{out['best']:.6f}", f"{np.nanmax(out['power']):.4g}",
                      "" if fap is None else f"{fap:.2g}", note])  # fmt: skip
        keys.append(m)
    page.compared.set_data(header, cells, keys)
    page.compared.show()


def fold_at(page, row):
    """The row's method chosen, its periodogram shown and the curve folded on its best period."""
    m = page.compared.key(row)
    if m is None:
        return
    page.method.setCurrentIndex(page.method.findData(m))
    page.show_result(page.compare_runs[m])
