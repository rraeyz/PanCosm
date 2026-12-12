"""Message templates of the Period search (PER-4: timeseries/significance.py's peak notes and its verdict, whose
parts are joined by "; "), joined to messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    QT_TRANSLATE_NOOP("Messages", "alias by {window} of peak {n}"),
    QT_TRANSLATE_NOOP("Messages", "harmonic {k}f of peak {n}"),
    QT_TRANSLATE_NOOP("Messages", "subharmonic f/{k} of peak {n}"),
    QT_TRANSLATE_NOOP("Messages", "significant (FAP {fap})"),
    QT_TRANSLATE_NOOP("Messages", "marginal (FAP {fap})"),
    QT_TRANSLATE_NOOP("Messages", "not significant (FAP {fap})"),
    QT_TRANSLATE_NOOP("Messages", "not an alias of the sampling"),
    QT_TRANSLATE_NOOP("Messages", "its double is also plausible: check the folded curve"),
    # photometry/steps.py FEW_CYCLES, a peak's note (PER-4.6)
    QT_TRANSLATE_NOOP(
        "Messages", "longer than half the time the light curve spans ({span} d): fewer than two cycles were seen"
    ),
    QT_TRANSLATE_NOOP("Messages", "fewer than 3 points with a time and a brightness"),  # PER-17 folder input
    QT_TRANSLATE_NOOP("Messages", "the cut-off frequency must be above 0, not {cutoff}"),  # clean.high_pass
    QT_TRANSLATE_NOOP("Messages", "fluxes must be positive to convert to magnitudes"),  # ui/clean_history.py
    QT_TRANSLATE_NOOP("Messages", "the multiband search needs a band for each point and at least two bands"),
    # timeseries.timefreq (PER-9)
    QT_TRANSLATE_NOOP("Messages", "the frequencies must rise from above 0, not {f_min} to {f_max} c/d"),
    QT_TRANSLATE_NOOP("Messages", "fewer than {n} points with a time and a brightness"),
    QT_TRANSLATE_NOOP("Messages", "{empty} of {n} times have too few points in their window and are left empty"),
    QT_TRANSLATE_NOOP("Messages", "the window and its step must be above 0, not {window} and {step} d"),
    QT_TRANSLATE_NOOP("Messages", "map"),  # timeseries.timefreq's progress word
    # timeseries.seismology, timeseries.fourier_shape (PER-14, PER-10)
    QT_TRANSLATE_NOOP("Messages", "spectrum"),
    QT_TRANSLATE_NOOP("Messages", "no Teff given: the scaling-relation mass and radius are left out"),
    QT_TRANSLATE_NOOP("Messages", "background fit did not converge: {message}"),
    QT_TRANSLATE_NOOP("Messages", "n_components must be 2 or 3"),
    QT_TRANSLATE_NOOP("Messages", "the period must be above 0"),
    QT_TRANSLATE_NOOP("Messages", "the decomposition has fewer than 3 harmonics: no φ31"),
    QT_TRANSLATE_NOOP("Messages", "the compatibility test needs the decomposition to order 6"),
    QT_TRANSLATE_NOOP("Messages", "D_m = {dm} ≥ 3 (at {worst}): the curve fails the compatibility condition"),
)
