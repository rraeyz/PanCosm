"""Message templates of the Photometry window's field identification (photometry/field.identify's notes), joined to
messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    QT_TRANSLATE_NOOP("Messages", "the variable-star catalogue {catalogue} did not answer"),
    # photometry/steps.py catalog_step, engine/builtin.py
    QT_TRANSLATE_NOOP(
        "Messages", "the first image has no sky coordinates: plate-solve it first (Images window, Astrometry menu)"
    ),
    QT_TRANSLATE_NOOP(
        "Messages", "the image has no sky coordinates: plate-solve it first (Images window, Astrometry menu)"
    ),
    # photometry/steps.py suggest_step: an automation whose scan or quality check gave no frame
    QT_TRANSLATE_NOOP(
        "Messages", "no frames to measure: none were found in the folder, or the quality check left them all out"
    ),
)
