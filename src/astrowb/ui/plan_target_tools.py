"""The Planning inspector's tools for the chosen target (plans/planning.md PLN-6, PLN-10): the exposure that keeps the
star's brightest pixel at 60 % of the camera's linearity limit with the precision of one frame (planning.exposure,
fed by the equipment profile; what the profile does not hold is typed here), and a finder chart of the target from
DSS (the Images window's finder chart: saved as PNG or PDF, then shown)."""

import numpy as np
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from ..core import profiles
from ..planning import exposure

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("PlanTargetTools", "…") calls
MMAG = 1085.7  # mmag per relative flux error: 2.5 / ln 10 x 1000, as the Photometry window shows errors


def _profile_values(settings):
    """{field: value} the profile gives (0 where it does not): the linearity limit in e⁻ (the linearity, else the
    saturation, in ADU times the gain), read noise, dark current, aperture, site height, and the FWHM in pixels from
    the site's seeing and the pixel scale."""
    camera, optics, site = (profiles.section(settings, p) for p in ("camera", "optics", "site"))
    scale = profiles.pixel_scale(settings)
    return {
        "limit": (camera["linearity"] or camera["saturation"]) * camera["gain"],
        "read_noise": camera["read_noise"],
        "dark": camera["dark_current"],
        "diameter_mm": optics["aperture"],
        "height_m": site["height"],
        "fwhm_px": site["seeing"] / scale if site["seeing"] and scale else 0.0,
    }


def _night_airmass(page, name):
    """The target's airmass at its highest in tonight's dark hours, when the night shown holds it; else None."""
    from ..planning.visibility import airmass

    night = page.result
    entry = next((e for e in (night or {}).get("targets", []) if e["name"] == name), None)
    if entry is None:
        return None
    jd, alt = np.asarray(night["jd"]), np.asarray(entry["alt"], float)
    dark = (jd >= (night["dusk"] or jd[0])) & (jd <= (night["dawn"] or jd[-1]))
    top = float(np.max(np.where(dark, alt, -90)))
    return float(airmass(top)) if top > 0 else None


class PrecisionDialog(QDialog):
    def __init__(self, page, name):
        super().__init__(page)
        self.settings = page.settings
        self.setWindowTitle(translate("PlanTargetTools", "Exposure and precision: {name}").format(name=name))
        saved = self.settings.get("exposure_calculator", {})
        known = _profile_values(self.settings)
        airmass = _night_airmass(page, name)
        profile = translate("PlanTargetTools", "From the equipment profile (Settings → Profiles); change it there")
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.fields = {}
        for key, label, tip, value, lo, hi, dec in (
            ("magnitude", translate("PlanTargetTools", "Star magnitude"),
             translate("PlanTargetTools", "Brightness of the star in the filter used"), saved.get("magnitude", 12.0),
             -2, 25, 2),
            ("zero_point", translate("PlanTargetTools", "Zero point (mag)"),
             translate("PlanTargetTools", "The magnitude that gives one electron per second with your telescope, "
                       "camera and filter; measure it once on a star of known magnitude"),
             saved.get("zero_point", 21.0), 5, 35, 2),
            ("sky", translate("PlanTargetTools", "Sky (e⁻ / pixel / s)"),
             translate("PlanTargetTools", "Sky brightness measured on a frame of your site; less with the Moon down"),
             saved.get("sky", 5.0), 0, 1e6, 2),
            ("fwhm_px", translate("PlanTargetTools", "Star FWHM (px)"),
             profile if known["fwhm_px"] else translate("PlanTargetTools", "Size of the star images (seeing and "
                                                        "focus): sets how fast the brightest pixel fills"),
             known["fwhm_px"] or saved.get("fwhm_px", 3.0), 0.5, 100, 2),
            ("aperture_px", translate("PlanTargetTools", "Aperture radius (px)"),
             translate("PlanTargetTools", "Radius used for the photometry, about 1 to 2 times the FWHM"),
             saved.get("aperture_px", 5.0), 0.5, 200, 1),
            ("airmass", translate("PlanTargetTools", "Airmass"),
             translate("PlanTargetTools", "At the target's highest tonight when the night is planned"),
             airmass or 1.2, 1, 40, 2),
            ("limit", translate("PlanTargetTools", "Linearity limit (e⁻)"), profile, known["limit"], 0, 1e8, 0),
            ("read_noise", translate("PlanTargetTools", "Read noise (e⁻)"), profile, known["read_noise"], 0, 1000, 1),
            ("dark", translate("PlanTargetTools", "Dark current (e⁻ / pixel / s)"), profile, known["dark"], 0, 1000, 3),
            ("diameter_mm", translate("PlanTargetTools", "Telescope aperture (mm)"), profile, known["diameter_mm"],
             0, 1e5, 0),
            ("height_m", translate("PlanTargetTools", "Site height (m)"), profile, known["height_m"], -500, 9000, 0),
        ):  # fmt: skip
            box = QDoubleSpinBox(self)
            box.setRange(lo, hi)
            box.setDecimals(dec)
            box.setValue(float(value))
            box.setToolTip(tip)
            box.valueChanged.connect(self.update)
            self.fields[key] = box
            form.addRow(label, box)
        self.result = QLabel(self)
        self.result.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.Close, self)
        buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(self.result)
        lay.addWidget(buttons)
        self.update()

    def update(self):
        """The answer for the values shown (None while the limit or the aperture is missing)."""
        v = {k: box.value() for k, box in self.fields.items()}
        asked = ("magnitude", "zero_point", "sky", "fwhm_px", "aperture_px")
        self.settings.set("exposure_calculator", {**self.settings.get("exposure_calculator", {}),
                                                  **{k: v[k] for k in asked}})  # fmt: skip
        if v["limit"] <= 0 or v["diameter_mm"] <= 0:
            self.result.setText(translate("PlanTargetTools", "Type the camera's linearity limit and the telescope's "
                                          "aperture, or give them in Settings → Profiles."))  # fmt: skip
            return None
        out = exposure.photometry_exposure(
            v["magnitude"], v["zero_point"], v["limit"], v["fwhm_px"], v["diameter_mm"] / 1000, v["airmass"],
            v["height_m"], v["sky"], v["read_noise"], v["dark"], v["aperture_px"],
        )  # fmt: skip
        self.result.setText(
            translate("PlanTargetTools", "Exposure to 60 % of the linearity limit: {t:.1f} s").format(t=out["seconds"])
            + "\n"
            + translate("PlanTargetTools", "One frame: S/N {snr:.0f}, scintillation {sc:.1f} mmag, precision {p:.1f} "
                        "mmag").format(snr=out["snr"], sc=MMAG * out["scintillation"], p=MMAG * out["precision"])
        )  # fmt: skip
        return out


def _chosen(page):
    """(name, ra, dec) of the targets table's chosen row; None when no row is chosen or its coordinates are not
    numbers."""
    row = page.table.currentRow()
    if not 0 <= row < page.table.rowCount():
        return None
    try:
        return page._cell(row, 0), float(page._cell(row, 1)), float(page._cell(row, 2))
    except ValueError:
        return None


def precision_dialog(page):
    chosen = _chosen(page)
    if chosen is None:
        return None
    dlg = PrecisionDialog(page, chosen[0])
    dlg.show()
    page.precision = dlg
    return dlg


def finder_chart(main, page, output=None):
    """The chosen target's finder chart from DSS through the Images window's finder chart (asks where to save it as
    PNG or PDF, then shows it)."""
    from astropy.coordinates import SkyCoord

    from .overlay_actions import finder_chart as chart

    chosen = _chosen(page)
    if chosen is None:
        return None
    return chart(main, SkyCoord(chosen[1], chosen[2], unit="deg"), output=output, use_dss=True)


def target_tools(win, page, panel):
    """The two buttons under the inspector's rows; win.parent() is the main window that runs the steps."""
    row = QHBoxLayout()
    panel.precision_button = QPushButton(translate("PlanTargetTools", "Exposure and precision…"), panel)
    panel.precision_button.setToolTip(translate("PlanTargetTools", "The exposure that keeps the star below "
                                                "saturation and the precision of one frame"))  # fmt: skip
    panel.precision_button.clicked.connect(lambda: precision_dialog(page))
    panel.finder_button = QPushButton(translate("PlanTargetTools", "Finder chart…"), panel)
    panel.finder_button.setToolTip(translate("PlanTargetTools", "A chart of the target's field from DSS, saved as "
                                             "PNG or PDF"))  # fmt: skip
    panel.finder_button.clicked.connect(lambda: finder_chart(win.parent(), page))
    row.addWidget(panel.precision_button)
    row.addWidget(panel.finder_button)
    panel.layout().insertLayout(panel.layout().count() - 1, row)  # above the stretch at the bottom
