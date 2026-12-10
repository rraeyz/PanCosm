"""Message templates of the O−C window's MCMC priors (OC-8: timeseries/oc_models._priors), joined to
messages.TEMPLATES."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    QT_TRANSLATE_NOOP("Messages", "no parameter {name} to put a prior on"),
    QT_TRANSLATE_NOOP("Messages", "unknown prior {kind}"),
    QT_TRANSLATE_NOOP("Messages", "the prior of {name} needs two numbers"),  # ui/oc_priors.read
    # timeseries/minima_table.read_with_mapping (OC-1.3, ui/oc_columns)
    QT_TRANSLATE_NOOP("Messages", "no column is the time of minimum"),
    QT_TRANSLATE_NOOP("Messages", "no line reads as the columns chosen"),
    QT_TRANSLATE_NOOP("Messages", "line {n}: '{line}' does not read as the columns chosen"),
    # timeseries/timing_methods.time_minimum's note (OC-2, ui/photometry_minimum_methods)
    QT_TRANSLATE_NOOP("Messages", "one branch only: the time is unreliable"),
    # timeseries/etv.all_eclipses (OC-3, ui/eclipse_times_tab)
    QT_TRANSLATE_NOOP("Messages", "no eclipse could be timed with this ephemeris"),
    QT_TRANSLATE_NOOP("Messages", "eclipses"),  # its progress word
)
