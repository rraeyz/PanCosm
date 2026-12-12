"""The Calibration steps' settings described (plans/automation.md AUT-1.2): kind, unit, range, label, help."""

from ..engine.params import QT_TRANSLATE_NOOP, P
from ..engine.steps import describe
from . import data_type, master_method
from . import steps as _steps  # noqa: F401  (the steps first, whichever module is imported first)
from .matching import SENSORS

describe(
    "calibration.scan",
    P(
        "clock_utc_offset",
        "float",
        0.0,
        unit="h",
        min=-14.0,
        max=14.0,
        label=QT_TRANSLATE_NOOP("Steps", "Camera clock − UTC"),
        help=QT_TRANSLATE_NOOP("Steps", "For camera raw files and pictures without a UTC time (DSLR)"),
    ),
    P(
        "rules",
        "object",
        (),
        label=QT_TRANSLATE_NOOP("Steps", "Header rules"),
        help=QT_TRANSLATE_NOOP(
            "Steps", 'Your own rules over the usual names, e.g. [{"key": "OBSTYPE", "value": "SKY", "kind": "flat"}]'
        ),
        advanced=True,
    ),
    P(
        "filter_aliases",
        "object",
        {},
        label=QT_TRANSLATE_NOOP("Steps", "Filter names alike"),
        help=QT_TRANSLATE_NOOP("Steps", 'Names that mean one filter, e.g. {"Clear": "L", "Lum": "L"}'),
        advanced=True,
    ),
)
describe(
    "calibration.run",
    P(
        "sigma",
        "float",
        3.0,
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Sigma"),
        help=QT_TRANSLATE_NOOP("Steps", "Rejection limit of the masters in standard deviations"),
    ),
    P(
        "master_combine",
        "choice",
        master_method.DEFAULT,
        choices=master_method.CHOICES,
        label=QT_TRANSLATE_NOOP("Steps", "Combine the masters by"),
        help=QT_TRANSLATE_NOOP(
            "Steps",
            "auto: the rejection each kind needs (bias avsigclip or sigclip, dark high-side sigclip or ccdclip, "
            "flat minmax or sigclip); as before: clipped mean about the median; or one rejection for all",
        ),
    ),
    P(
        "temp_tol",
        "float",
        2.0,
        unit="°C",
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Temperature tolerance"),
        help=QT_TRANSLATE_NOOP("Steps", "A dark is used for a light within this sensor temperature"),
    ),
    P(
        "cosmic_rays",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Remove cosmic rays"),
        help=QT_TRANSLATE_NOOP("Steps", "L.A.Cosmic (astroscrappy) on every light"),
    ),
    P(
        "find_trails",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Find satellite trails"),
        help=QT_TRANSLATE_NOOP("Steps", "Searched in every light (about 2-3 s per 2k frame), flagged in the DQ plane"),
    ),
    P(
        "read_noise",
        "float",
        0.0,
        unit="e⁻",
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Read noise"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "For the cosmic-ray search when the header does not give it (0: the camera profile's)"
        ),
    ),
    P(
        "cosmic_sigclip",
        "float",
        4.5,
        min=0.5,
        label=QT_TRANSLATE_NOOP("Steps", "Cosmic-ray limit (sigclip)"),
        help=QT_TRANSLATE_NOOP("Steps", "L.A.Cosmic's detection limit in noise units (imaging 4.5, spectra 5)"),
        advanced=True,
    ),
    P(
        "cosmic_sigfrac",
        "float",
        0.3,
        min=0.01,
        max=1.0,
        label=QT_TRANSLATE_NOOP("Steps", "Cosmic-ray neighbour limit (sigfrac)"),
        help=QT_TRANSLATE_NOOP("Steps", "Neighbours of a hit are taken down to this fraction of the limit"),
        advanced=True,
    ),
    P(
        "cosmic_objlim",
        "float",
        5.0,
        min=0.5,
        label=QT_TRANSLATE_NOOP("Steps", "Cosmic-ray contrast to stars (objlim)"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "Higher keeps sharp star cores (under-sampled stars 10–20), but misses faint hits"
        ),
        advanced=True,
    ),
    P(
        "optimize_dark",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Scale the dark"),
        help=QT_TRANSLATE_NOOP("Steps", "The dark is scaled to remove the most noise (as PixInsight's optimisation)"),
    ),
    P(
        "sensor",
        "choice",
        "unknown",
        choices=SENSORS,
        label=QT_TRANSLATE_NOOP("Steps", "Sensor"),
        help=QT_TRANSLATE_NOOP("Steps", "The camera profile's sensor kind; CMOS: darks are not scaled unless asked"),
    ),
    P(
        "scale_darks",
        "choice",
        "auto",
        choices=("auto", "on", "off"),
        label=QT_TRANSLATE_NOOP("Steps", "Scale darks of another exposure"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "auto: off for a CMOS sensor (amplifier glow does not grow with time), on otherwise"
        ),
        advanced=True,
    ),
    P(
        "fix_defects",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Mend bad pixels"),
        help=QT_TRANSLATE_NOOP("Steps", "Hot and cold pixels found in the masters are replaced by their neighbours"),
    ),
    P(
        "defect_repair",
        "choice",
        "neighbours",
        choices=("neighbours", "rows", "none"),
        label=QT_TRANSLATE_NOOP("Steps", "Bad pixels"),
        help=QT_TRANSLATE_NOOP(
            "Steps",
            "neighbours: the median of the good ones; rows: along the row; none: only flagged (right for photometry)",
        ),
    ),
    P(
        "divide_flat",
        "bool",
        True,
        label=QT_TRANSLATE_NOOP("Steps", "Divide by the flat"),
        help=QT_TRANSLATE_NOOP("Steps", "Off: bias and dark only"),
    ),
    P(
        "equalise_cfa",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Equalise colour flats"),
        help=QT_TRANSLATE_NOOP(
            "Steps",
            "Each colour of a Bayer master flat is scaled to one median before it divides, so the flat corrects "
            'vignetting and dust but not the colour balance (Siril\'s "equalise CFA"); mono frames are not changed',
        ),
        advanced=True,
    ),
    P(
        "split_colour",
        "bool",
        True,
        label=QT_TRANSLATE_NOOP("Steps", "Split colour frames"),
        help=QT_TRANSLATE_NOOP("Steps", "A colour camera's frames become one file per colour"),
    ),
    P(
        "write_planes",
        "bool",
        True,
        label=QT_TRANSLATE_NOOP("Steps", "Write variance and quality planes"),
        help=QT_TRANSLATE_NOOP("Steps", "Calibrated images as SCI / VAR / DQ extensions; off: plain FITS images"),
    ),
    P(
        "gain",
        "float",
        0.0,
        unit="e⁻/ADU",
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Gain"),
        help=QT_TRANSLATE_NOOP("Steps", "For the variance plane when the header does not give it (0: unknown)"),
        advanced=True,
    ),
    P(
        "camera_read_noise",
        "float",
        0.0,
        unit="e⁻",
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Camera read noise"),
        help=QT_TRANSLATE_NOOP("Steps", "For combining the darks by the noise model, with the gain (0: unknown)"),
        advanced=True,
    ),
    P(
        "saturation",
        "float",
        0.0,
        unit="ADU",
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Saturation"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "Raw values from here on are flagged saturated when the header lacks it (0: none)"
        ),
        advanced=True,
    ),
    P(
        "library_folder",
        "folder",
        "",
        label=QT_TRANSLATE_NOOP("Steps", "Library of masters"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "A light whose night has no master of a kind takes the library's within its validity; empty: none"
        ),
        advanced=True,
    ),
    P(
        "name_pattern",
        "text",
        "{name}",
        label=QT_TRANSLATE_NOOP("Steps", "Name of calibrated files"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "Tokens {name} {object} {filter} {date} {night} {exptime} {n} {type}; / makes sub-folders"
        ),
        advanced=True,
    ),
    P(
        "data_type",
        "choice",
        "float32",
        choices=data_type.CHOICES,
        label=QT_TRANSLATE_NOOP("Steps", "Calibrated files written as"),
        help=QT_TRANSLATE_NOOP(
            "Steps",
            "float32: exact; float32_rice: compressed, floats quantised far below the noise; int16: 16-bit for other "
            "programs, values rounded. Masters and files with planes stay float32",
        ),
        advanced=True,
    ),
    P(
        "resume",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Resume"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "Frames already written by an earlier run with the same inputs and settings are kept"
        ),
    ),
    P(
        "linearity",
        "table",
        (),
        label=QT_TRANSLATE_NOOP("Steps", "Linearity correction"),
        help=QT_TRANSLATE_NOOP("Steps", "Coefficients c0, c1, c2… of the camera's linearity curve; empty: none"),
        advanced=True,
    ),
    P(
        "use",
        "object",
        {},
        label=QT_TRANSLATE_NOOP("Steps", "Masters chosen by hand"),
        help=QT_TRANSLATE_NOOP(
            "Steps", "{filter or *: {bias / dark / flat: a file of the group, or none}}; empty: matched"
        ),
        advanced=True,
    ),
)
describe(
    "stacking.stack",
    P(
        "sigma",
        "float",
        3.0,
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Sigma"),
        help=QT_TRANSLATE_NOOP("Steps", "Rejection limit in standard deviations"),
    ),
    P(
        "method",
        "choice",
        "mean",
        choices=("mean", "median", "sum"),
        label=QT_TRANSLATE_NOOP("Steps", "Combine"),
        help=QT_TRANSLATE_NOOP("Steps", "mean: the least noise; median: robust; sum: keeps the counts"),
    ),
    P(
        "rejection",
        "choice",
        "sigma",
        choices=("none", "sigma", "mad", "winsorized", "minmax", "percentile", "auto"),
        label=QT_TRANSLATE_NOOP("Steps", "Rejection"),
        help=QT_TRANSLATE_NOOP(
            "Steps",
            "Pixels left out before combining (satellites, cosmic rays); auto follows Siril's advice: winsorized "
            "below 15 frames, linear fit for 15 to 50, generalised ESD above 50",
        ),
    ),
    P(
        "low",
        "float",
        1,
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "Low"),
        advanced=True,
        help=QT_TRANSLATE_NOOP("Steps", "Frames or percent dropped at the low end (min / max, percentile)"),
    ),
    P(
        "high",
        "float",
        1,
        min=0.0,
        label=QT_TRANSLATE_NOOP("Steps", "High"),
        advanced=True,
        help=QT_TRANSLATE_NOOP("Steps", "Frames or percent dropped at the high end (min / max, percentile)"),
    ),
    P(
        "normalize",
        "choice",
        "none",
        choices=("none", "additive", "multiplicative"),
        label=QT_TRANSLATE_NOOP("Steps", "Normalise"),
        help=QT_TRANSLATE_NOOP("Steps", "Each frame shifted or scaled to the first before combining"),
    ),
    P(
        "weighting",
        "choice",
        "none",
        choices=("none", "noise", "inverse_variance"),
        label=QT_TRANSLATE_NOOP("Steps", "Weights"),
        help=QT_TRANSLATE_NOOP("Steps", "noise: 1/σ² weights"),
    ),
    P(
        "align",
        "choice",
        "translation",
        choices=("translation", "stars", "none", "picked"),
        label=QT_TRANSLATE_NOOP("Steps", "Align"),
        help=QT_TRANSLATE_NOOP("Steps", "Shift only, star patterns, none (aligned already) or on the stars picked"),
    ),
    P(
        "align_stars",
        "positions",
        (),
        label=QT_TRANSLATE_NOOP("Steps", "Stars to align on"),
        help=QT_TRANSLATE_NOOP("Steps", "Positions on the first frame (x y) for the picked alignment"),
    ),
    P(
        "write_planes",
        "bool",
        True,
        label=QT_TRANSLATE_NOOP("Steps", "Variance and mask planes"),
        advanced=True,
        help=QT_TRANSLATE_NOOP("Steps", "When the frames carry them, the stack gets VAR and DQ extensions too"),
    ),
    P(
        "rejection_maps",
        "bool",
        False,
        label=QT_TRANSLATE_NOOP("Steps", "Rejection maps"),
        advanced=True,
        help=QT_TRANSLATE_NOOP(
            "Steps", "Frames kept and rejected low / high per pixel, as _kept, _low and _high files next to the stack"
        ),
    ),
)
describe(
    "stacking.drizzle",
    P(
        "scale",
        "int",
        2,
        min=1,
        max=4,
        label=QT_TRANSLATE_NOOP("Steps", "Scale"),
        help=QT_TRANSLATE_NOOP("Steps", "The output pixels are this many times finer"),
    ),
    P(
        "pixfrac",
        "float",
        0.6,
        min=0.0,
        max=1.0,
        label=QT_TRANSLATE_NOOP("Steps", "Drop size"),
        help=QT_TRANSLATE_NOOP("Steps", "The share of each input pixel that is dropped (pixfrac)"),
    ),
)
