"""CAL-11 in the Calibration window: after a run, "Correct the flat with the night sky" runs the step
calibration.illumination on each group of calibrated lights flat-fielded with one master flat (one filter)."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QPushButton

translate = QCoreApplication.translate


def groups(calibrated, masters):
    """{master flat path: [the calibrated lights flat-fielded with it]} from each light's CALF keyword."""
    from astropy.io import fits

    flats = {Path(m).name: m for m in masters}
    out = {}
    for path in calibrated:
        name = str(fits.getheader(path).get("CALF", "none"))
        if name in flats:
            out.setdefault(flats[name], []).append(path)
    return out


def add(main, page):
    """The button after the Stack button (the Continue stage), enabled by a result with calibrated lights."""
    button = page.skyflat_button = QPushButton(translate("CalibratePage", "Correct the flat with the night sky"), page)
    button.setToolTip(
        translate(
            "CalibratePage",
            "A dome or twilight flat can light the field a few per cent differently from the dark sky. The calibrated "
            "lights of each filter (at least five, moved between frames by more than twice a star's size) give the "
            "night sky's flat: the master flat is corrected with it (written beside it as _sky.fits) and the lights "
            "are flat-fielded again.",
        )
    )
    button.setEnabled(False)
    button.clicked.connect(lambda: run(main, page))
    lay = page.stack_button.parentWidget().layout()
    lay.insertWidget(lay.indexOf(page.stack_button) + 1, button)
    show = page.show_result

    def show_result(out):
        show(out)
        button.setEnabled(bool(out.get("calibrated")))

    page.show_result = show_result


def run(main, page):
    found = groups(page.calibrated, page.masters)
    if not found:
        page.result.setText(translate("CalibratePage", "No calibrated light was flat-fielded with a master flat."))
        return

    def done(out):
        if main.engine.project:
            main.engine.project.add_file(Path(out["corrected_flat"]), "master")
        text = translate("CalibratePage", "{flat}: corrected with the night sky by up to {p:.1f} %; {n} lights "
                         "flat-fielded again.")  # fmt: skip
        page.result.setText(
            text.format(flat=Path(out["corrected_flat"]).name, p=out["illumination_range"], n=len(out["calibrated"]))
        )

    for flat, lights in found.items():
        main.run_step(
            "calibration.illumination",
            {"images": lights, "flat": flat},
            on_done=done,
            on_fail=page.result.setText,  # translated by task_actions
            area="calibrate",
        )
