"""The light curves MAST has of a target, one chosen per sector, with the flux column and the quality mask (PER-7)."""

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

translate = QCoreApplication.translate
PREFERRED = ("SPOC", "TESS-SPOC", "Kepler", "K2")  # what the plain Download takes; ticked first


class ProductsDialog(QDialog):
    def __init__(self, rows, parent=None):
        super().__init__(parent)
        self.rows = rows
        self.setWindowTitle(translate("Products", "Light curves in the archive"))
        lay = QVBoxLayout(self)
        t = self.table = QTableWidget(len(rows), 4, self)
        t.setHorizontalHeaderLabels([translate("Products", h) for h in ("Sector", "Author", "Exposure (s)", "File")])
        t.setToolTip(translate("Products", "Tick one light curve per sector; a tick replaces the other of its sector"))
        best = {}
        for i, r in enumerate(rows):
            rank = PREFERRED.index(r["author"]) if r["author"] in PREFERRED else len(PREFERRED)
            if r["sector"] not in best or rank < best[r["sector"]][0]:
                best[r["sector"]] = (rank, i)
        ticked = {i for _, i in best.values()}
        for i, r in enumerate(rows):
            sector = QTableWidgetItem("" if r["sector"] is None else str(r["sector"]))
            sector.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            sector.setCheckState(Qt.Checked if i in ticked else Qt.Unchecked)
            t.setItem(i, 0, sector)
            exptime = "" if r["exptime"] is None else f"{r['exptime']:g}"
            for col, text in ((1, r["author"]), (2, exptime), (3, r["file"])):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemIsEnabled)
                t.setItem(i, col, item)
        t.resizeColumnsToContents()
        t.itemChanged.connect(self._one_per_sector)
        lay.addWidget(t)
        form = QFormLayout()
        self.flux = QComboBox(self)
        self.flux.addItem(translate("Products", "PDCSAP (corrected for the spacecraft)"), "PDCSAP")
        self.flux.addItem(translate("Products", "SAP (as measured)"), "SAP")
        self.flux.setToolTip(translate("Products", "The flux column of the light-curve files"))
        self.quality = QComboBox(self)
        self.quality.addItem(translate("Products", "default: points marked useless"), "default")
        self.quality.addItem(translate("Products", "hard: also points that may be good"), "hard")
        self.quality.addItem(translate("Products", "none: keep every point"), "none")
        self.quality.setToolTip(translate("Products", "Which points flagged by the pipeline are left out"))
        form.addRow(translate("Products", "Flux"), self.flux)
        form.addRow(translate("Products", "Flagged points left out"), self.quality)
        lay.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _one_per_sector(self, item):
        if item.column() != 0 or item.checkState() != Qt.Checked:
            return
        sector = self.rows[item.row()]["sector"]
        for i, r in enumerate(self.rows):
            other = self.table.item(i, 0)
            if i != item.row() and r["sector"] == sector and other.checkState() == Qt.Checked:
                other.setCheckState(Qt.Unchecked)

    def params(self):
        chosen = [r["obs_id"] for i, r in enumerate(self.rows) if self.table.item(i, 0).checkState() == Qt.Checked]
        return {"flux": self.flux.currentData(), "quality": self.quality.currentData(), "products": chosen}


def crowding_text(crowding):
    """The CROWDSAP and FLFRCSAP of each file, for the line under the light curve."""
    parts = [
        f"{c['source']} {c['crowdsap']:.2f} / {c['flfrcsap']:.2f}"
        for c in crowding
        if c.get("crowdsap") is not None and c.get("flfrcsap") is not None
    ]
    if not parts:
        return ""
    return translate(
        "Products", "Target's share of the aperture's light / aperture's share of the star's light: {v}"
    ).format(v="; ".join(parts))


def fetched(pp, target):
    """on_done of a download: the light curve on the page, its warnings and its crowding values under it."""

    def done(out):
        lc = out["light_curve"]
        pp.set_survey_curve(lc, f"{target} ({lc['source']})")
        line = crowding_text(lc.get("crowding", []))
        if line:
            pp.source.setText(pp.source.text() + "\n" + line)

    return done


def connect(main, pp):
    """The page's Choose button: the product list from MAST, the dialog, then the download of the chosen ones."""

    def chosen(target, mission, out):
        if not out["products"]:
            pp.source.setText(translate("Products", "MAST has no light curves of {target}").format(target=target))
            return
        dialog = ProductsDialog(out["products"], pp)
        if dialog.exec() != QDialog.Accepted:
            pp.source.setText("")
            return
        params = {"mission": mission} | dialog.params()
        inputs = {"target": target, "folder": str(main.settings.path.parent / "archive")}
        pp.source.setText(translate("Products", "Downloading from MAST…"))
        main.run_step_for("timeseries", "timeseries.mission_lc", inputs, params, on_done=fetched(pp, target),
                          on_fail=pp.source.setText)  # fmt: skip

    def listing(target, mission):
        pp.source.setText(translate("Products", "Asking MAST what it has…"))
        main.run_step_for(
            "timeseries",
            "timeseries.mission_products",
            {"target": target},
            {"mission": mission},
            on_done=lambda out: chosen(target, mission, out),
            on_fail=pp.source.setText,
        )

    pp.products_requested.connect(listing)
