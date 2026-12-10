"""Time-series steps that are not tied to photometry: frequency analysis with prewhitening."""

import numpy as np

from ..engine.params import QT_TRANSLATE_NOOP, P
from ..engine.steps import step


@step(
    "timeseries.frequencies",
    inputs=("time", "flux"),
    outputs=(
        "frequencies",
        "grid",
        "spectrum",
        "residual_spectrum",
        "window",
        "maxima",
        "rms",
        "t_ref",
        "zero_point",
        "clean_spectrum",
    ),
    params=(
        P(
            "f_max",
            "float",
            50.0,
            unit="c/d",
            min=0.0,
            label=QT_TRANSLATE_NOOP("Steps", "Highest frequency"),
            help=QT_TRANSLATE_NOOP("Steps", "The spectrum is computed from 0 up to this frequency"),
        ),
        P(
            "n_max",
            "int",
            10,
            min=1,
            max=200,
            label=QT_TRANSLATE_NOOP("Steps", "Most frequencies"),
            help=QT_TRANSLATE_NOOP("Steps", "Prewhitening stops after this many frequencies"),
        ),
        P(
            "snr_min",
            "float",
            4.0,
            min=0.0,
            label=QT_TRANSLATE_NOOP("Steps", "Smallest S/N"),
            help=QT_TRANSLATE_NOOP("Steps", "A peak below this signal-to-noise ends the prewhitening (Breger 1993: 4)"),
        ),
        P(
            "magnitudes",
            "bool",
            False,
            label=QT_TRANSLATE_NOOP("Steps", "Magnitudes"),
            help=QT_TRANSLATE_NOOP(
                "Steps", "The values are magnitudes (brighter is smaller), for the times of maximum"
            ),
        ),
        P(
            "clean",
            "bool",
            False,
            label=QT_TRANSLATE_NOOP("Steps", "CLEAN spectrum"),
            advanced=True,
            help=QT_TRANSLATE_NOOP(
                "Steps", "Also a spectrum with the aliases of the sampling removed (Roberts et al. 1987)"
            ),
        ),
    ),
)
def frequencies_step(inputs, params, ctx):
    """Amplitude spectrum, spectral window, prewhitened multi-frequency fit and times of maximum."""
    from . import fourier

    t, y = np.asarray(inputs["time"], float), np.asarray(inputs["flux"], float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok]
    fit, grid, first, resid, snr = fourier.prewhiten(
        t, y, params["f_max"], params["n_max"], params["snr_min"], progress=lambda f: ctx.progress(f, "fit")
    )
    rows, maxima = [], []
    if fit is not None:
        for k in np.argsort(-fit["amp"]):
            keys = ("freq", "freq_err", "amp", "amp_err", "phase", "phase_err")
            rows.append({key: float(fit[key][k]) for key in keys} | {"snr": float(snr[k])})
        maxima = [list(m) for m in fourier.times_of_maximum(t, y, fit, magnitudes=params["magnitudes"])]
        from .significance import frequency_faps

        for row, fap in zip(rows, frequency_faps(t, y, [r["freq"] for r in rows], params["f_max"]), strict=True):
            row["fap"] = fap
        from .combinations import combination_notes

        for row, notes in zip(rows, combination_notes([r["freq"] for r in rows], float(np.ptp(t))), strict=True):
            row["note"] = notes
    clean_spec = None
    if params["clean"]:  # aliases of the sampling removed (CLEAN), on the same grid as the other spectra
        ctx.progress(0.9, "fit")
        f_c, a_c, _ = fourier.clean(t, y, params["f_max"])
        clean_spec = np.interp(grid, f_c, a_c).tolist()
    return {
        "clean_spectrum": clean_spec,
        "frequencies": rows,
        "grid": grid.tolist(),
        "spectrum": first.tolist(),
        "residual_spectrum": resid.tolist(),
        "window": fourier.spectral_window(t, grid).tolist(),
        "maxima": maxima,
        "rms": None if fit is None else fit["rms"],
        "t_ref": None if fit is None else fit["t_ref"],
        "zero_point": None if fit is None else fit["zero_point"],
    }


@step(
    "timeseries.mission_products",
    inputs=("target",),
    outputs=("products",),
    params=(
        P(
            "mission",
            "choice",
            "TESS",
            choices=("TESS", "Kepler", "K2"),
            label=QT_TRANSLATE_NOOP("Steps", "Mission"),
            help=QT_TRANSLATE_NOOP("Steps", "The space telescope whose light curves are listed"),
        ),
    ),
)
def mission_products_step(inputs, params, ctx):
    """The light curves MAST has of a target (author, exposure, sector), to choose one per sector (PER-7)."""
    from . import archive

    ctx.progress(0.1, "MAST")
    return {"products": archive.product_table(inputs["target"], params["mission"])}


@step(
    "timeseries.survey_lc",
    inputs=("target",),
    outputs=("light_curve",),
    optional=("cache_file",),
    params=(
        P(
            "source",
            "choice",
            "ZTF",
            choices=("ZTF", "AAVSO"),
            label=QT_TRANSLATE_NOOP("Steps", "Archive"),
            help=QT_TRANSLATE_NOOP("Steps", "Where the light curve comes from"),
        ),
        P(
            "band",
            "band",
            None,
            label=QT_TRANSLATE_NOOP("Steps", "Band"),
            help=QT_TRANSLATE_NOOP("Steps", "One band of the archive; empty: the first; all: every band together"),
        ),
    ),
)
def survey_lc_step(inputs, params, ctx):
    """ZTF (IRSA) or AAVSO light curve of a star, one band, times in BJD_TDB (needs the internet)."""
    from ..planning.targets import Resolver, TargetError
    from . import surveys

    ctx.progress(0.05, "catalogue")
    coord = None
    try:
        coord = Resolver(inputs.get("cache_file") or "targets.json").resolve(inputs["target"]).coord
    except (TargetError, OSError, ValueError):
        if params["source"] == "ZTF":
            raise
    if params["source"] == "ZTF":
        rows = surveys.ztf(coord)
    else:
        rows = surveys.aavso(inputs["target"])
    if not rows:
        raise ValueError(f"no {params['source']} light curves for {inputs['target']}")
    return {"light_curve": surveys.to_light_curve(rows, coord, params["band"], params["source"])}


@step(
    "timeseries.oc_fit",
    inputs=("minima",),
    outputs=("fit",),
    params=(
        P(
            "model",
            "choice",
            "ltte",
            choices=("ltte", "apsidal"),
            label=QT_TRANSLATE_NOOP("Steps", "Model"),
            help=QT_TRANSLATE_NOOP("Steps", "Third body (light-travel time) or apsidal motion"),
        ),
        P(
            "t0",
            "time",
            0.0,
            unit="d",
            label=QT_TRANSLATE_NOOP("Steps", "Reference T0"),
            help=QT_TRANSLATE_NOOP("Steps", "Epoch zero of the ephemeris"),
        ),
        P(
            "period",
            "float",
            1.0,
            unit="d",
            min=0.0,
            label=QT_TRANSLATE_NOOP("Steps", "Period"),
            help=QT_TRANSLATE_NOOP("Steps", "Period of the ephemeris used to count the cycles"),
        ),
        P(
            "mcmc_steps",
            "int",
            0,
            min=0,
            max=1_000_000,
            label=QT_TRANSLATE_NOOP("Steps", "MCMC steps"),
            advanced=True,
            help=QT_TRANSLATE_NOOP(
                "Steps",
                "The most steps of the Markov chains for the errors (they stop earlier once converged); 0: none",
            ),
        ),
        P(
            "p3_min",
            "float",
            0.0,
            unit="d",
            min=0.0,
            label=QT_TRANSLATE_NOOP("Steps", "Shortest P3"),
            advanced=True,
            help=QT_TRANSLATE_NOOP("Steps", "Third body: the shortest orbital period searched; 0: from the data"),
        ),
        P(
            "p3_max",
            "float",
            0.0,
            unit="d",
            min=0.0,
            label=QT_TRANSLATE_NOOP("Steps", "Longest P3"),
            advanced=True,
            help=QT_TRANSLATE_NOOP("Steps", "Third body: the longest orbital period searched; 0: from the data"),
        ),
        P(
            "priors",
            "object",
            None,
            label=QT_TRANSLATE_NOOP("Steps", "Priors"),
            advanced=True,
            help=QT_TRANSLATE_NOOP(
                "Steps",
                'The MCMC\'s priors {parameter: ("uniform", lower, upper) or ("gaussian", mean, sigma)}; none: flat',
            ),
        ),
    ),
)
def oc_fit_step(inputs, params, ctx):
    """Third-body or apsidal-motion fit to "time [error] [I/II]" lines, with MCMC errors when mcmc_steps > 0: a task,
    so the page stays usable during the chain and it can be cancelled. The fit is oc_models.to_dict's (JSON for the
    project log, the thinned chain included: a corner plot reopens from it without sampling again)."""
    from .ephemeris import parse_minima
    from .oc_models import fit_apsidal, fit_ltte, to_dict

    minima = parse_minima(inputs["minima"])
    fit = {"ltte": fit_ltte, "apsidal": fit_apsidal}[params["model"]]
    lo, hi = params.get("p3_min", 0.0), params.get("p3_max", 0.0)
    seed = {"p3_range": (lo, hi)} if params["model"] == "ltte" and 0 < lo < hi else {}  # OC-11: a periodogram peak
    ctx.progress(0.02, "fit")
    priors = params.get("priors") or None
    out = fit(minima, params["t0"], params["period"], mcmc_steps=params["mcmc_steps"], ctx=ctx, priors=priors, **seed)
    return {"fit": to_dict(out)}


@step(
    "timeseries.detection_limits",
    inputs=("time", "flux"),
    outputs=("limits",),
    params=(
        P(
            "shape",
            "choice",
            "sinusoid",
            choices=("sinusoid", "transit", "eclipse"),
            label=QT_TRANSLATE_NOOP("Steps", "Signal shape"),
            help=QT_TRANSLATE_NOOP(
                "Steps", "Sinusoids are searched with Lomb–Scargle, transits and eclipses with box least squares"
            ),
        ),
        P(
            "size",
            "int",
            10,
            min=2,
            max=50,
            label=QT_TRANSLATE_NOOP("Steps", "Grid size"),
            help=QT_TRANSLATE_NOOP("Steps", "Periods and amplitudes tried, each"),
        ),
        P(
            "injections",
            "int",
            10,
            min=1,
            max=200,
            label=QT_TRANSLATE_NOOP("Steps", "Injections per cell"),
            help=QT_TRANSLATE_NOOP("Steps", "Signals injected at each period and amplitude, at random phases"),
        ),
        P(
            "duration",
            "float",
            0.05,
            min=0.001,
            max=0.4,
            label=QT_TRANSLATE_NOOP("Steps", "Dip duration"),
            help=QT_TRANSLATE_NOOP("Steps", "Transit or eclipse duration as a fraction of the period"),
            advanced=True,
        ),
    ),
)
def detection_limits_step(inputs, params, ctx):
    """What could have been detected (PER-12): the recovered fraction of injected signals over periods × amplitudes."""
    from .injection import detection_map

    ctx.progress(0.05, params["shape"])
    out = detection_map(inputs["time"], inputs["flux"], params["shape"], params["size"], params["injections"],
                        params["duration"])  # fmt: skip
    return {"limits": out}


@step(
    "timeseries.occultation",
    inputs=("time", "flux"),
    outputs=("occultation",),
    params=(
        P(
            "nboot",
            "int",
            100,
            min=0,
            max=10_000,
            label=QT_TRANSLATE_NOOP("Steps", "Bootstrap draws"),
            help=QT_TRANSLATE_NOOP("Steps", "Draws for the errors of the disappearance and reappearance times"),
            advanced=True,
        ),
    ),
)
def occultation_step(inputs, params, ctx):
    """Square-well fit of an occultation light curve (PHO-38): D, R, duration and drop, in the unit of the times."""
    from ..photometry.occultation import fit_occultation

    ctx.progress(0.05, "fit")
    return {"occultation": fit_occultation(inputs["time"], inputs["flux"], nboot=params["nboot"], rng=0)}


@step(
    "timeseries.eclipse_times",
    inputs=("time", "flux"),
    outputs=("eclipses",),
    params=(
        P("t0", "time", 0.0, unit="d", label=QT_TRANSLATE_NOOP("Steps", "Reference T0"),
          help=QT_TRANSLATE_NOOP("Steps", "Time of a primary minimum of the ephemeris")),
        P("period", "float", 1.0, unit="d", min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Period"),
          help=QT_TRANSLATE_NOOP("Steps", "Period of the ephemeris that places each eclipse")),
        P("mode", "choice", "auto", choices=("auto", "dense", "sparse"), label=QT_TRANSLATE_NOOP("Steps", "Data"),
          help=QT_TRANSLATE_NOOP("Steps", "Dense: one time per eclipse; sparse: one per chunk of points; automatic: "
                                 "dense when the points are closer than 1/50 of the period")),
        P("window", "float", 0.08, min=0.01, max=0.25, label=QT_TRANSLATE_NOOP("Steps", "Window (phase)"),
          help=QT_TRANSLATE_NOOP("Steps", "Half-width of each eclipse's window, as a fraction of the period")),
        P("odd_even", "bool", False, label=QT_TRANSLATE_NOOP("Steps", "Average odd and even cycles"),
          help=QT_TRANSLATE_NOOP("Steps", "Cycles 2n and 2n+1 as one point, so a spot's alternating shift cancels")),
        P("magnitudes", "bool", False, label=QT_TRANSLATE_NOOP("Steps", "Magnitudes"),
          help=QT_TRANSLATE_NOOP("Steps", "The values are magnitudes (an eclipse makes them larger)")),
    ),
)  # fmt: skip
def eclipse_times_step(inputs, params, ctx):
    """Times of every eclipse by the star's own template (OC-3, etv.all_eclipses), in the unit of the times."""
    from .etv import all_eclipses

    y = np.asarray(inputs["flux"], float)
    if params["magnitudes"]:
        y = 10 ** (-0.4 * (y - np.median(y)))
    ctx.progress(0.05, "eclipses")
    out = all_eclipses(inputs["time"], y, params["t0"], params["period"], params["mode"], params["window"],
                       params["odd_even"])  # fmt: skip
    return {"eclipses": out}


@step(
    "timeseries.timefreq",
    inputs=("time", "flux"),
    outputs=("timefreq",),
    params=(
        P("method", "choice", "wwz", choices=("wwz", "sliding_gls"), label=QT_TRANSLATE_NOOP("Steps", "Method"),
          help=QT_TRANSLATE_NOOP("Steps", "Foster's weighted wavelet Z-transform, or the GLS in sliding windows")),
        P("f_min", "float", 0.1, unit="c/d", min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Lowest frequency"),
          help=QT_TRANSLATE_NOOP("Steps", "The map starts at this frequency (above 0)")),
        P("f_max", "float", 5.0, unit="c/d", min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Highest frequency"),
          help=QT_TRANSLATE_NOOP("Steps", "The map ends at this frequency")),
        P("n_freq", "int", 200, min=3, max=5000, label=QT_TRANSLATE_NOOP("Steps", "Frequencies"),
          help=QT_TRANSLATE_NOOP("Steps", "Number of frequencies of the map"), advanced=True),
        P("n_times", "int", 200, min=2, max=5000, label=QT_TRANSLATE_NOOP("Steps", "Times"),
          help=QT_TRANSLATE_NOOP("Steps", "Number of times of the map"), advanced=True),
        P("c", "float", 0.0125, min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Decay constant c"),
          help=QT_TRANSLATE_NOOP("Steps", "WWZ: smaller is sharper in frequency and blurrier in time (Foster: "
                                 "0.0125)")),
        P("window", "float", 0.0, unit="d", min=0.0, label=QT_TRANSLATE_NOOP("Steps", "Window"),
          help=QT_TRANSLATE_NOOP("Steps", "Sliding GLS: longer is sharper in frequency and blurrier in time; 0: a "
                                 "tenth of the time span")),
        P("min_points", "int", 10, min=4, label=QT_TRANSLATE_NOOP("Steps", "Fewest points"),
          help=QT_TRANSLATE_NOOP("Steps", "A time with fewer points in its window is left empty"), advanced=True),
    ),
)  # fmt: skip
def timefreq_step(inputs, params, ctx):
    """Time–frequency map (PER-9): WWZ (Z) or the sliding GLS (power) on a frequency × time grid, NaN as None where
    a window holds too few points, and its ridge (the peak frequency at each time)."""
    from . import timefreq

    t, y = np.asarray(inputs["time"], float), np.asarray(inputs["flux"], float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok]
    f_min, f_max = params["f_min"], params["f_max"]
    if not 0 < f_min < f_max:
        raise ValueError(f"the frequencies must rise from above 0, not {f_min:g} to {f_max:g} c/d")
    if len(t) < params["min_points"]:
        raise ValueError(f"fewer than {params['min_points']} points with a time and a brightness")
    freqs = np.linspace(f_min, f_max, params["n_freq"])
    span = float(np.ptp(t))
    ctx.progress(0.05, "map")
    if params["method"] == "wwz":
        times = np.linspace(t.min(), t.max(), params["n_times"])
        grid = timefreq.wwz(t, y, freqs, times, params["c"], params["min_points"])[0]
    else:
        window = params["window"] or span / 10
        times, grid = timefreq.sliding_gls(t, y, None, freqs, window, max(span - window, window) / params["n_times"],
                                           params["min_points"])  # fmt: skip
    empty = int(np.sum(~np.isfinite(grid).any(axis=0)))
    notes = [f"{empty} of {len(times)} times have too few points in their window and are left empty"] if empty else []

    def plain(a):
        return np.where(np.isfinite(a), a, None).tolist()  # NaN is not JSON

    return {"timefreq": {"method": params["method"], "times": np.asarray(times).tolist(), "freqs": freqs.tolist(),
                         "map": plain(grid), "ridge": plain(timefreq.ridge(freqs, grid)), "notes": notes}}  # fmt: skip


@step("timeseries.villanova_minima", inputs=("kic",), outputs=("minima",))
def villanova_minima_step(inputs, params, ctx):
    """Primary and secondary minima of a Kepler eclipsing binary from the Villanova catalogue's ETVs (needs the
    internet once; cached)."""
    from ..services.minima_villanova import minima

    ctx.progress(0.05, "catalogue")
    return {"minima": minima(inputs["kic"])}


@step("timeseries.bav_minima", inputs=("name",), outputs=("minima",))
def bav_minima_step(inputs, params, ctx):
    """Minima of a star from the BAV's Lichtenknecker-Database (needs the internet once; cached; the database's
    terms forbid passing its data on)."""
    from ..services.minima_bav import minima

    ctx.progress(0.05, "catalogue")
    return {"minima": minima(inputs["name"])}
