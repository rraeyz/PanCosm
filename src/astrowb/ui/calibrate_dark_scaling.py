"""The Calibrate stage's dark scaling check box (plans/calibration.md CAL-3): ticked unless the camera profile's
sensor is CMOS, as calibration.run's "auto"; the box always sends "on" or "off", so the user can turn it back on."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QCheckBox

translate = QCoreApplication.translate


def add_dark_scaling(page):
    """page.scale_darks, added to the "More calibration options" box."""
    from ..core import profiles
    from ..settings import Settings

    page.scale_darks = QCheckBox(translate("CalibratePage", "Scale darks to the lights' exposure"), page)
    page.scale_darks.setToolTip(
        translate(
            "CalibratePage",
            "Scaling a dark assumes its signal grows with exposure; CMOS amplifier glow does not, so it is off for "
            "CMOS sensors.",
        )
    )
    page.scale_darks.setChecked(profiles.section(Settings(), "camera")["sensor"] != "CMOS")
    page.more_options.body.addWidget(page.scale_darks)


def scale_params(page):
    return {"scale_darks": "on" if page.scale_darks.isChecked() else "off"}
