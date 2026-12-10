"""The Light curves window's Fold and Report stages and the peak table in its inspector (plans/interface.md UI-16.4).
The page keeps the logic (`fold_at`, `step_peak`, `save_button`); the stages only host its controls."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QApplication, QFormLayout, QPushButton, QVBoxLayout, QWidget

from .messages import translate as message  # the engine's English notes and errors

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("PeriodWindow", "…") calls

PEAKS = 10  # rows of the peak table: the highest local maxima of the periodogram


def fap_text(fap):
    """A false-alarm probability for the table: scientific below 0.001, "—" when there is none."""
    return "—" if fap is None else f"{fap:.2e}" if fap < 0.001 else f"{fap:.3f}"


def peak_table(periodogram, n=PEAKS):
    """The n highest local maxima of the periodogram as a table (period, power, FAP), highest first. The FAP comes
    from the search step and exists for Lomb–Scargle periodograms only; other methods show "—"."""
    from astropy.table import Table

    from ..timeseries.significance import period_maxima

    p, power = period_maxima(periodogram["periods"], periodogram["power"], n)
    faps = periodogram.get("peak_faps")
    faps = faps if faps is not None and len(faps) == len(p) else [None] * len(p)
    snr = periodogram.get("peak_snr")
    snr = snr if snr is not None and len(snr) == len(p) else [None] * len(p)
    table = Table({"period": p, "power": power, "fap": [fap_text(f) for f in faps],
                   "snr": ["—" if v is None else f"{v:.1f}" for v in snr],
                   "note": [peak_note(periodogram, x) for x in p]})  # fmt: skip
    table.meta["snr"] = snr  # the raw values, for the marks of peak_marks
    table["period"].unit = "d"
    table["fap"].description = (
        translate("PeriodWindow", "False-alarm probability of the peak (Baluev 2008), Lomb–Scargle periodograms only")
        if any(f is not None for f in faps)
        else translate(
            "PeriodWindow", "A false-alarm probability exists only for Lomb–Scargle periodograms; not for this method"
        )
    )
    table["snr"].description = (
        translate(
            "PeriodWindow", "Amplitude over the mean residual amplitude spectrum within ±1 c/d (Breger et al. 1993)"
        )
        if any(v is not None for v in snr)
        else translate("PeriodWindow", "S/N is computed for Lomb–Scargle periodograms only; not for this method")
    )
    table["note"].description = translate(
        "PeriodWindow", "How the peak follows from a higher one: an alias of the sampling or a harmonic"
    )
    return table


def peak_note(periodogram, period):
    """The engine's note on the peak at this period (alias of a higher peak by 1 d⁻¹ or 1 yr⁻¹, harmonic), in the
    interface language; "" when it has none."""
    rows = [r for r in periodogram.get("peaks") or [] if np.isclose(r["period"], period, rtol=1e-9)]
    return message(rows[0]["note"]) if rows else ""


def peak_verdict(periodogram):
    """The best peak in words: its false-alarm probability (Lomb–Scargle type) and its alias note."""
    from ..timeseries.significance import verdict

    peaks = periodogram.get("peaks")
    return message(verdict(peaks[0], periodogram.get("fap"))) if peaks else ""


def refine_text(page):
    """Refine the folded period by a harmonic fit (fold.refine) and measure both minima of an eclipsing binary
    (fold.eclipses) on it; the page folds on the refined period. Returns the text it shows."""
    from ..timeseries import fold

    t, y = np.asarray(page.time, float), np.asarray(page.flux, float)
    try:
        period, error = fold.refine(t, y, page.best, None, page.err)  # harmonics by BIC
        ecl = fold.eclipses(t, -y if page.magnitudes else y, period, page._t0())  # minima as dips in either unit
    except (ValueError, np.linalg.LinAlgError) as e:
        page.result.setText(message(e))
        return page.result.text()
    page.best = period
    text = translate("PeriodWindow", "Refined period: {p:.7f} ± {e:.2g} d (harmonic fit; error from the covariance)")
    text = text.format(p=period, e=error) + "\n" + translate(
        "PeriodWindow",
        "If an eclipsing binary: primary minimum at phase {p1:.3f}, secondary at {p2:.3f} (depths {d1:.3g}, "
        "{d2:.3g}; e cos ω ≈ {ecosw:.3f})",
    ).format(p1=ecl["primary_phase"], p2=ecl["secondary_phase"], d1=ecl["primary_depth"],
             d2=ecl["secondary_depth"], ecosw=ecl["ecosw"])  # fmt: skip
    page.result.setText(text)
    page._plot_phase()
    return text


def peak_marks(table):
    """{(row, "snr"): (colour, reason)} for the peaks below S/N 4, as the Frequencies table marks them."""
    from .kit import tokens

    reason = translate("PeriodWindow", "S/N below 4: not significant (Breger et al. 1993)")
    return {
        (i, "snr"): (tokens.role("saturated"), reason)
        for i, v in enumerate(table.meta["snr"])
        if v is not None and v < 4
    }


def fold_stage(page):
    """Phase bins (moved from the Search stage), "Refine period", the neighbouring-peak steps (Ctrl+← →) and the
    fold controls of fold_controls."""
    column = page.guide.parentWidget().layout()  # the controls column, before its boxes are cut
    grid = next(
        sub
        for sub in map(column.itemAt, range(column.count()))
        if sub.layout() and sub.layout().indexOf(page.phase_bins) >= 0
    ).layout()
    label = grid.itemAtPosition(3, 0).widget()
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    form = QFormLayout()
    form.addRow(label, page.phase_bins)
    lay.addLayout(form)
    refine = QPushButton(translate("PeriodWindow", "Refine period"), box)
    refine.setToolTip(
        translate(
            "PeriodWindow",
            "Fits a mean and harmonics (as many as the BIC asks for) with the period free: the refined period with "
            "its error, and for an eclipsing binary the phases of both minima",
        )
    )
    refine.clicked.connect(lambda: page.best and getattr(page, "periodogram", None) and refine_text(page))
    lay.addWidget(refine)
    longer, shorter = (
        translate("PeriodWindow", "Folds at the next peak towards longer periods (Ctrl+→)"),
        translate("PeriodWindow", "Folds at the next peak towards shorter periods (Ctrl+←)"),
    )
    for text, tip, step in (
        (translate("PeriodWindow", "Next peak"), longer, 1),
        (translate("PeriodWindow", "Previous peak"), shorter, -1),
    ):
        button = QPushButton(text, box)
        button.setToolTip(tip)
        button.clicked.connect(lambda _=False, s=step: getattr(page, "periodogram", None) and page.step_peak(s))
        lay.addWidget(button)
    from .fold_controls import add_fold_controls  # PER-5: slider, keys, colour by cycle, T0, "P or 2P?"

    add_fold_controls(page, lay, box)
    from .fold_send import add_send_button

    add_send_button(page, lay, box)
    lay.addStretch(1)
    return box


def report_stage(page, table_view, frequency_page=None):
    """Save the light curve (moved from the Data stage) and copy the peak table."""
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(page.save_button)
    copy = QPushButton(translate("PeriodWindow", "Copy the peak table"), box)
    copy.setToolTip(translate("PeriodWindow", "The peaks of the periodogram, as shown, as tab-separated text"))
    copy.clicked.connect(
        lambda: table_view.model.table is not None and QApplication.clipboard().setText(table_view.copy_text())
    )
    lay.addWidget(copy)
    page.report_button = QPushButton(translate("PeriodWindow", "Period report…"), box)
    page.report_button.setToolTip(
        translate("PeriodWindow", "Writes the report's figures and its text (peaks table, methods) into a folder")
    )
    page.report_button.clicked.connect(lambda: save_report(page, frequencies=getattr(frequency_page, "result", None)))
    lay.addWidget(page.report_button)
    lay.addStretch(1)
    return box


def save_report(page, folder=None, frequencies=None):
    """PER-16: the figure set and report.txt of the last search into a chosen folder; the paths written."""
    if not getattr(page, "periodogram", None):
        page.result.setText(translate("PeriodWindow", "Search for a period first."))
        return None
    if folder is None:
        from PySide6.QtWidgets import QFileDialog

        folder = QFileDialog.getExistingDirectory(page, translate("PeriodWindow", "Folder for the period report"))
        if not folder:
            return None
    from .messages import save_failed
    from .period_report import write_report

    try:
        paths = write_report(page, folder, frequencies)
    except OSError as e:
        return save_failed(page, e)
    except ValueError as e:
        page.result.setText(message(e))
        return None
    page.result.setText(translate("PeriodWindow", "Wrote {n} files to {folder}").format(n=len(paths), folder=folder))
    return paths


def peak_inspector(win, page):
    """The inspector: the peaks of the last search; a click on a row folds at that peak. Hidden until a search."""
    from .kit.table import TableView

    view = TableView(win)
    view.filter.hide()  # ten rows need no filter
    dock = win.set_inspector(view)
    dock.setWindowTitle(translate("PeriodWindow", "Peaks"))
    dock.hide()
    view.row_chosen.connect(lambda i: page.fold_at(float(view.model.table["period"][i])))
    show = page.show_result

    def show_result(out):
        show(out)
        table = peak_table(out)
        view.set_table(table, marks=peak_marks(table))
        dock.show()

    page.show_result = show_result
    return view
