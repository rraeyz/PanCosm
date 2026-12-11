"""Message templates of the calibration engine that did not fit messages.py, joined to messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    # calibration/masters.py image_hdu (CAL-4, multi-extension frames)
    QT_TRANSLATE_NOOP(
        "Messages",
        "{name}: no image in extension {index}: give calibration frames with the same extensions as the lights",
    ),
    # calibration/skyflat.py check_dithers, calibration/skyflat_step.py (CAL-11)
    QT_TRANSLATE_NOOP("Messages", "at least five dithered frames are needed for a flat from the sky"),
    QT_TRANSLATE_NOOP(
        "Messages",
        "the frames moved by {apart} px, less than twice a star's size ({size} px): stars would print through",
    ),
    QT_TRANSLATE_NOOP("Messages", "{file} is corrected with the night sky already: calibrate the night again first"),
    QT_TRANSLATE_NOOP("Messages", "{file} was flat-fielded with {used}, not with {flat}"),
    # calibration/steps.py _flat (CAL-17, equalise CFA): a run warning
    QT_TRANSLATE_NOOP("Messages", "the flat was not equalised: one colour has no signal (median 0)"),
    # calibration/naming.py check (CAL-14)
    QT_TRANSLATE_NOOP("Messages", "unknown token in the file name pattern: {token} (known: {tokens})"),
    # calibration/steps.py cosmic_noise (CAL-12)
    QT_TRANSLATE_NOOP(
        "Messages",
        "cosmic-ray cleaning needs the camera's read noise: none in the frame's header (RDNOISE) or the camera "
        "profile. Enter it in the camera profile (Measure the camera… finds it from biases) or turn cosmic-ray "
        "cleaning off",
    ),
    QT_TRANSLATE_NOOP(
        "Messages",
        "cosmic-ray cleaning needs the camera's gain and read noise: none in the frame's header "
        "(EGAIN, RDNOISE) or the camera profile. Enter them in the camera profile (Measure the camera… finds them "
        "from biases and flats) or turn cosmic-ray cleaning off",
    ),
)
