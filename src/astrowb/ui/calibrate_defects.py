"""The Calibrate stage's bad-pixel options (plans/calibration.md CAL-8): repair the hot and dead pixels of the
masters' defect map, and how (from the neighbours, along the rows, or flag only: right for photometry)."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QCheckBox, QComboBox, QVBoxLayout, QWidget

translate = QCoreApplication.translate


def add_defect_options(page):
    """page.fix_defects (check box), page.defect_repair (the choice, enabled with it) in page.defect_box."""
    page.defect_box = box = QWidget(page)
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    page.fix_defects = QCheckBox(
        translate("CalibratePage", "Repair hot and dead pixels (defect map from the masters)"), box
    )
    page.fix_defects.setToolTip(
        translate(
            "CalibratePage",
            "Hot pixels (from the master dark) and dead pixels (from the master flat) are replaced by "
            "the median of their neighbours in every light; the map is saved with the masters",
        )
    )
    page.defect_repair = QComboBox(box)
    for key, text in (
        ("neighbours", translate("CalibrateDefects", "Bad pixels: repair from neighbours")),
        ("rows", translate("CalibrateDefects", "Bad pixels: repair along rows")),
        ("none", translate("CalibrateDefects", "Bad pixels: flag only (for photometry)")),
    ):
        page.defect_repair.addItem(text, key)
    page.defect_repair.setToolTip(
        translate("CalibrateDefects", "Flag only leaves the pixels as they are and marks them bad in the DQ plane")
    )
    page.defect_repair.setEnabled(False)
    page.fix_defects.toggled.connect(page.defect_repair.setEnabled)
    lay.addWidget(page.fix_defects)
    lay.addWidget(page.defect_repair)


def defect_params(page):
    return {"fix_defects": page.fix_defects.isChecked(), "defect_repair": page.defect_repair.currentData()}
