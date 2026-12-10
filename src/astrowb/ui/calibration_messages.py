"""Message templates of the calibration engine that did not fit messages.py, joined to messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    # calibration/masters.py image_hdu (CAL-4, multi-extension frames)
    QT_TRANSLATE_NOOP(
        "Messages",
        "{name}: no image in extension {index}: give calibration frames with the same extensions as the lights",
    ),
)
