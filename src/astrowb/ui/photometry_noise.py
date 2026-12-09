"""The Inspector's noise rows for a clicked star (plans/photometry.md PHO-34): the budget's shares and the bar."""

from PySide6.QtCore import QCoreApplication

translate = QCoreApplication.translate


def noise_rows(page, s):
    """PHO-34: where the star's noise comes from (photon, sky, dark, read; errors.budget), with the camera of the
    profile (gain 1 and no read noise when it is not filled in), per exposure; scintillation with the profile site's
    coefficient when the frame's aperture, site and airmass are known (errors.frame_scintillation)."""
    import numpy as np

    from ..core import profiles
    from ..photometry.errors import budget, frame_scintillation
    from . import automatic

    settings = automatic._settings(None)
    cam = profiles.section(settings, "camera")
    gain = cam.get("gain") or 1.0
    exptime = scint = 0.0
    try:
        from ..calibration.masters import load
        from ..hdr import get

        header = load(page.images[page.shown])[1]
        exptime = float(get(header, "EXPTIME", "EXPOSURE", default=0.0) or 0.0)
        c_y = profiles.section(settings, "site").get("scintillation_c_y")
        scint = frame_scintillation(header, page.telescope_d.value(), page.coord.text().strip() or None, c_y) or 0.0
    except (OSError, ValueError, IndexError, TypeError, AttributeError):
        pass
    pixels = np.pi * page.r_ap.value() ** 2
    if s["net_counts"] <= 0:
        return []
    dark = (cam.get("dark_current") or 0.0) * exptime
    sky = max(s["background"], 0.0) * gain
    parts, rel = budget(s["net_counts"] * gain, sky, dark, cam.get("read_noise") or 0.0, pixels, scint)
    total = sum(parts.values())
    names = {"photon": translate("MainWindow", "star"), "sky": translate("MainWindow", "sky"),
             "dark": translate("MainWindow", "dark"), "read": translate("MainWindow", "read"),
             "scintillation": translate("MainWindow", "scintillation")}  # fmt: skip
    shares = ", ".join(f"{names[k]} {100 * v / total:.0f} %" for k, v in parts.items() if k in names and v > 0)
    from .kit.tokens import role

    colours = {"photon": role("target"), "sky": role("non_linear"), "dark": role("rejected"), "read": role("check"),
               "scintillation": role("comparison")}  # fmt: skip
    bar = [(names[k], v / total, colours[k]) for k, v in parts.items() if k in names and v > 0]
    return [(translate("MainWindow", "Noise from"), shares, "", bar), (translate("MainWindow", "Predicted error"),
             round(1000 * rel, 2), "ppt")]  # fmt: skip
