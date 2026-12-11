"""The Photometry page's standard-magnitudes row: the images' filter, where the comparison magnitudes come from
(the catalogues, the field's AAVSO sequence, or "typed": the user's own; plans/photometry.md PHO-25 item 3) and the
button that looks them up. Magnitudes typed into the star table's Known magnitude column are kept per filter in
page.typed_mags ({filter: {"C1": text}}); with "typed" they are the only comparison magnitudes."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QPushButton

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("PhotometryStandard", "…") calls


def add_row(page, layout):
    row = QHBoxLayout()
    page.band = QComboBox(page)
    page.band.addItems(("V", "B", "R", "I", "G", "SG", "SR", "SI", "CV"))
    page.band.setToolTip(translate("PhotometryStandard", "Filter of the images (CV: unfiltered, reduced to V)"))
    page.mag_source = QComboBox(page)
    page.mag_source.addItem(translate("PhotometryStandard", "Gaia GSPC / APASS / Gaia"), "auto")
    page.mag_source.addItem(translate("PhotometryStandard", "APASS / Gaia GSPC / Gaia"), "apass")
    page.mag_source.addItem(translate("PhotometryStandard", "AAVSO sequence"), "aavso")
    page.mag_source.addItem(translate("PhotometryStandard", "Typed by me"), "typed")
    page.typed_mags = {}
    page.mag_source.setToolTip(
        translate(
            "PhotometryStandard",
            "Where the comparison magnitudes come from: the catalogues (Gaia's synthetic Johnson-Cousins "
            "photometry, else APASS, else Gaia's colours), or the field's AAVSO chart, as AAVSO reports ask",
        )
    )
    page.catalog_button = QPushButton(translate("PhotometryStandard", "Standard magnitudes"), page)
    page.catalog_button.setToolTip(
        translate(
            "PhotometryStandard",
            "Looks up the comparison stars (needs the internet once and a plate-solved first image) and turns the "
            "light curve into magnitudes in the standard system",
        )
    )
    page.catalog_button.setEnabled(False)
    page.catalog_button.clicked.connect(page._catalog)
    row.addWidget(page.band)
    row.addWidget(page.mag_source)
    row.addWidget(page.catalog_button, 1)
    layout.addLayout(row)
    page.band.currentTextChanged.connect(lambda _t: refresh(page))
    page.mag_source.currentIndexChanged.connect(lambda _i: refresh(page))


def params(page):
    out = {"filter": page.band.currentText(), "source": page.mag_source.currentData()}
    if page.field:  # the field identified against Gaia: its sky coordinates, as the frames may carry none
        out["wcs"] = page.field["header"]
    if out["source"] == "typed":
        out["typed"] = comp_mags(page)
    return out


def typing(page):
    return page.mag_source.currentData() == "typed"


def refresh(page):
    """The filter or the source changed: the Known magnitude column and the magnitudes follow."""
    page._fill_star_table()
    if page.lc_raw is not None:
        page._recompute()


def keep_typed(page, item):
    """A Known magnitude typed (or cleared) in the star table, kept for the current filter."""
    name = page.star_table.item(item.row(), 0)
    if item.column() != 4 or name is None:
        return
    typed, text = page.typed_mags.setdefault(page.band.currentText(), {}), item.text().strip()
    if text:
        typed[name.text()] = text
    else:
        typed.pop(name.text(), None)


def known_by_name(page):
    """{star name: text} of the Known magnitude column; with "typed", the values typed for this filter."""
    if typing(page):
        return dict(page.typed_mags.get(page.band.currentText(), {}))
    table, out = page.star_table, {}
    for i in range(table.rowCount()):
        name, mag = table.item(i, 0), table.item(i, 4)
        if name and mag and mag.text().strip():
            out[name.text()] = mag.text().strip()
    return out


def comp_mags(page):
    """Magnitudes of the comparison stars in their order: typed in the star table, else from the catalogue look-up
    (never with "typed": an empty cell is a miss); None where there is none."""
    known = known_by_name(page)
    cat = [] if typing(page) else (page.catalog or {}).get("comps") or []
    n = len(page.lc_raw["comp_flux"][0]) if page.lc_raw else len(page.comps)
    out = []
    for i in range(n):
        try:
            out.append(float(known[f"C{i + 1}"].replace(",", ".")))
        except (KeyError, ValueError):
            out.append(cat[i]["mag"] if i < len(cat) and cat[i] else None)
    return out
