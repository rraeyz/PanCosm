"""Message templates of the limb-darkening tables (EXO-3: exoplanets/limb_darkening.py, services/limb_darkening.py),
joined to messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    QT_TRANSLATE_NOOP("Messages", "no limb-darkening coefficients for Teff {teff}, log g {logg}, [Fe/H] {feh}"),
    QT_TRANSLATE_NOOP("Messages", "the tables give the quadratic law, not {law}"),
    QT_TRANSLATE_NOOP("Messages", "no limb-darkening table for the band {band}"),
    QT_TRANSLATE_NOOP("Messages", "VizieR has no rows of {catalog} for {band}"),
)
