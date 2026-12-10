"""The O−C window's MCMC priors (OC-8): a table in the Uncertainty stage with one row per parameter of the chosen
model (third body or apsidal motion): Flat (the default), Uniform between two limits, or Gaussian (mean, σ), in the
units shown. The choices go to oc_models.fit_ltte / fit_apsidal as `priors`."""

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QAbstractItemView, QComboBox, QTableWidgetItem

from .kit.table_view import DataTable

translate = QCoreApplication.translate
KINDS = ("flat", "uniform", "gaussian")
PARAMS = {
    "ltte": (
        ("t0", "T0", "d"),
        ("period", "P", "d"),
        ("amplitude", "A", "d"),
        ("p3", "P3", "d"),
        ("t3", "T3", "d"),
        ("e", "e", ""),
        ("omega", "ω", "°"),
    ),
    "apsidal": (
        ("t0", "T0", "d"),
        ("period", "Ps", "d"),
        ("e", "e", ""),
        ("omega0", "ω0", "°"),
        ("d_omega", "dω/dE", "°/cycle"),
    ),
}


def add_priors(page, lay):
    house = DataTable(page)  # the house table (copy / export menu); editable, unsorted, no filter for 5 rows
    house.filter.hide()
    table = page.priors_table = house.table
    table.setColumnCount(4)
    table.setSortingEnabled(False)
    table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
    table.setObjectName("priors_table")
    table.setHorizontalHeaderLabels(
        [
            translate("OcPriors", "Parameter"),
            translate("OcPriors", "Prior"),
            translate("OcPriors", "Lower / mean"),
            translate("OcPriors", "Upper / σ"),
        ]
    )
    table.setToolTip(translate("OcPriors", "Priors of the MCMC per parameter, in the units shown; Flat: none"))
    table.verticalHeader().hide()
    house.setMaximumHeight(200)
    lay.addWidget(house)

    def fill():
        model = page_model(page)
        table.setRowCount(0)
        for r, (_, label, unit) in enumerate(PARAMS.get(model, ())):
            table.insertRow(r)
            item = QTableWidgetItem(f"{label} ({unit})" if unit else label)
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            table.setItem(r, 0, item)
            box = QComboBox(table)
            box.addItems(
                [translate("OcPriors", "Flat"), translate("OcPriors", "Uniform"), translate("OcPriors", "Gaussian")]
            )
            table.setCellWidget(r, 1, box)
            table.setItem(r, 2, QTableWidgetItem(""))
            table.setItem(r, 3, QTableWidgetItem(""))
        table.setEnabled(page.use_mcmc.isEnabled())

    for b in (page.ltte, page.apsidal, page.linear, page.quadratic):
        b.toggled.connect(fill)
    fill()


def page_model(page):
    return "ltte" if page.ltte.isChecked() else "apsidal" if page.apsidal.isChecked() else None


def read(page):
    """{name: (kind, a, b)} of the rows not Flat; ValueError when a row lacks its two numbers."""
    table, out = page.priors_table, {}
    for r, (name, _, _) in enumerate(PARAMS.get(page_model(page), ())):
        kind = KINDS[table.cellWidget(r, 1).currentIndex()]
        if kind == "flat":
            continue
        try:
            a, b = (float(table.item(r, c).text().replace(",", ".")) for c in (2, 3))
        except ValueError:
            raise ValueError(f"the prior of {name} needs two numbers") from None
        out[name] = (kind, a, b)
    return out
