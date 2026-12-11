"""The Timing stage's choice among the eclipse timing methods and the table comparing them (plans/photometry.md
PHO-26; engine: timeseries/timing_methods.py, step photometry.compare_minimum_methods)."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QComboBox, QPushButton

translate = QCoreApplication.translate


def method_names():
    return {
        "kvw": translate("PhotometryMinimum", "Kwee–van Woerden"),
        "mikulasek": translate("PhotometryMinimum", "Mikulášek model"),
        "polynomial": translate("PhotometryMinimum", "polynomial"),
        "gaussian": translate("PhotometryMinimum", "Gaussian"),
        "lorentzian": translate("PhotometryMinimum", "Lorentzian"),
        "bisector": translate("PhotometryMinimum", "bisector"),
        "trapezoid": translate("PhotometryMinimum", "trapezoid fit"),
    }


def _tips():
    return {
        "kvw": translate(
            "PhotometryMinimum", "Kwee & van Woerden (1956): the time about which the two branches are most symmetric"
        ),
        "mikulasek": translate(
            "PhotometryMinimum",
            "The phenomenological eclipse profile of Mikulášek (2015, A&A 584, A8): depth, width and shape "
            "fitted on a linear baseline",
        ),
        "polynomial": translate(
            "PhotometryMinimum", "A polynomial (order 2–8, chosen by BIC) fitted around the deepest point"
        ),
        "gaussian": translate(
            "PhotometryMinimum", "Assumes a symmetric profile: a Gaussian on a linear baseline is fitted"
        ),
        "lorentzian": translate(
            "PhotometryMinimum", "Assumes a symmetric profile: a Lorentzian on a linear baseline is fitted"
        ),
        "bisector": translate(
            "PhotometryMinimum", "The mid-points of the two branches at 20 % to 80 % of the depth, averaged"
        ),
    }


def add_method_choice(page, box_layout, group):
    """Combo box after the eclipsing-binary radio button; enabled only while that radio is chosen."""
    group.addButton(page.kvw)
    group.addButton(page.trapezoid)
    box_layout.addWidget(page.kvw)
    page.kvw_method = QComboBox(page)
    for key, tip in _tips().items():
        page.kvw_method.addItem(method_names()[key], key)
        page.kvw_method.setItemData(page.kvw_method.count() - 1, tip, 3)  # Qt.ToolTipRole
    page.kvw_method.setToolTip(
        translate("PhotometryMinimum", "How the time of an eclipse is found; Kwee–van Woerden is the standard")
    )
    page.kvw_method.currentIndexChanged.connect(lambda i: page.kvw_method.setToolTip(page.kvw_method.itemData(i, 3)))
    page.kvw.toggled.connect(page.kvw_method.setEnabled)
    # the longest method name must not widen the narrow stage column
    page.kvw_method.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    page.kvw_method.setMinimumContentsLength(12)
    box_layout.addWidget(page.kvw_method)
    box_layout.addWidget(page.trapezoid)


def minimum_params(page):
    """The method of the Time of minimum step: the combo's while the eclipsing-binary radio is chosen."""
    return {"method": page.kvw_method.currentData() if page.kvw.isChecked() else "trapezoid"}


def add_compare(page, layout):
    """The Compare methods button beside Time of minimum, its table (hidden until there is a result) and Use this
    time, which sends the row the user picks where Time of minimum sends its result (OC-2)."""
    page.compare_button = QPushButton(translate("PhotometryMinimum", "Compare methods"), page)
    page.compare_button.setEnabled(False)
    page.compare_button.setToolTip(
        translate(
            "PhotometryMinimum",
            "The same minimum timed by every eclipse method, with the difference from Kwee–van Woerden",
        )
    )
    page.compare_button.clicked.connect(lambda: compare(page))
    from .kit.table_view import DataTable

    page.compare_table = DataTable(page)
    page.compare_table.setMaximumHeight(200)
    page.compare_table.setMinimumWidth(0)
    page.compare_table.setToolTip(
        translate("PhotometryMinimum", "Pick a method's row, then Use this time; none is chosen for you")
    )
    page.compare_table.hide()
    page.compare_choice = None
    page.compare_table.row_chosen.connect(lambda key: _choose(page, key))
    page.use_compared = QPushButton(translate("PhotometryMinimum", "Use this time"), page)
    page.use_compared.setToolTip(
        translate(
            "PhotometryMinimum",
            "Take the time of the method picked in the table as the minimum, as Time of minimum would (O−C list "
            "included)",
        )
    )
    page.use_compared.clicked.connect(lambda: use_compared(page))
    page.use_compared.hide()
    layout.addWidget(page.minimum_button)  # one above the other: side by side they do not fit the stage column
    layout.addWidget(page.compare_button)
    layout.addWidget(page.compare_table)
    layout.addWidget(page.use_compared)


def compare(page):
    page.minimum_requested.emit(page.light_curve, {"compare": True})


def _choose(page, key):
    page.compare_choice = key if key and "time" in key else None  # a failed method's row has no time
    page.use_compared.setEnabled(page.compare_choice is not None)


def use_compared(page):
    if page.compare_choice is not None:
        page.minimum_requested.emit(page.light_curve, {"use": page.compare_choice})


def _cells(r, names):
    from .messages import translate as message

    if "message" in r:  # the method failed on these data: its reason in its row
        return [names[r["method"]], None, None, None, None, message(r["message"])]
    diff = None if r["diff_s"] is None else f"{r['diff_s']:+.1f}"
    notes = "; ".join(message(n) for n in r.get("notes", ()))
    return [names[r["method"]], f"{r['time']:.6f}", f"{r['error'] * 86400:.1f}", f"{r['error']:.6f}", diff, notes]


def show_comparison(page, c):
    names = method_names()
    header = [
        translate("PhotometryMinimum", "Method"),
        translate("PhotometryMinimum", "Time of minimum"),
        translate("PhotometryMinimum", "Error (s)"),
        translate("PhotometryMinimum", "Error (d)"),
        translate("PhotometryMinimum", "Difference from KvW (s)"),
        translate("PhotometryMinimum", "Note"),
    ]
    keys = [None if "message" in r else r | {"time_scale": c["time_scale"]} for r in c["rows"]]
    page.compare_table.set_data(header, [_cells(r, names) for r in c["rows"]], keys)
    page.compare_table.show()
    page.use_compared.show()
    _choose(page, None)
    lines = [translate("PhotometryMinimum", "Spread of the methods: {s:.1f} s").format(s=c["spread"] * 86400)]
    if c["disagree"]:
        lines.append(
            translate(
                "PhotometryMinimum",
                "The methods differ by more than 3σ: the eclipse is badly covered or none of the shapes suits it.",
            )
        )
    if c.get("bisector_slope_err"):
        verdict = (
            translate("PhotometryMinimum", "asymmetric")
            if c["asymmetric"]
            else translate("PhotometryMinimum", "symmetric")
        )
        lines.append(
            translate(
                "PhotometryMinimum", "Bisector tilt from 20 % to 80 % of the depth: {s:+.1f} ± {e:.1f} s ({verdict})"
            ).format(s=c["bisector_slope"] * 86400, e=c["bisector_slope_err"] * 86400, verdict=verdict)
        )
    page.result.setText("\n".join(lines))
