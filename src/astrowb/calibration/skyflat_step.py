"""The night sky's illumination correction as an engine step (plans/calibration.md CAL-11): the calibrated lights of
one filter and the master flat they were flat-fielded with give the corrected flat and the illumination frame
(calibration/skyflat.py), written next to the master; the lights are then flat-fielded again with the corrected
flat (their SCI divided by the illumination, VAR by its square)."""

from pathlib import Path

import numpy as np

from ..core import provenance
from ..core.atomic import write_fits
from ..core.errors import AppError
from ..engine.params import QT_TRANSLATE_NOOP, P
from ..engine.steps import step
from . import masters, skyflat

DONE = "ILLUMCOR"  # the keyword of a light flat-fielded again: a second pass would correct it twice


@step(
    "calibration.illumination",
    inputs=("images", "flat"),
    outputs=("corrected_flat", "illumination", "illumination_range", "calibrated"),
    params=[
        P("star_size_px", "float", 10.0, unit="px", min=1.0,
          label=QT_TRANSLATE_NOOP("Steps", "Star size"),
          help=QT_TRANSLATE_NOOP("Steps", "Stars are cut out this wide; the frames must have moved twice as far")),
        P("nsigma", "float", 3.0, min=0.5,
          label=QT_TRANSLATE_NOOP("Steps", "Star threshold"),
          help=QT_TRANSLATE_NOOP("Steps", "Pixels this many sky noises above the sky count as stars")),
        P("smooth", "int", 31, unit="px", min=3,
          label=QT_TRANSLATE_NOOP("Steps", "Smoothing scale"),
          help=QT_TRANSLATE_NOOP("Steps", "Only structure larger than this is corrected; the flat keeps the rest")),
        P("correct_lights", "bool", True,
          label=QT_TRANSLATE_NOOP("Steps", "Flat-field the lights again"),
          help=QT_TRANSLATE_NOOP("Steps", "The lights are rewritten as if calibrated with the corrected flat")),
    ],
)  # fmt: skip
def illumination_step(inputs, params, ctx):
    """A flat from the night sky (IRAF mkillumflat): the median of the dithered lights, stars cut out, over the
    flat, smoothed, corrects the flat's large-scale illumination. images: the calibrated lights of one filter,
    flat-fielded with `flat` (or not flat-fielded at all); refused when they moved less than twice a star's size."""
    from .stacking import align_offsets

    paths = [str(p) for p in inputs["images"]]
    flat, flat_header = masters.load(inputs["flat"])
    raw, fielded = zip(*(_unflat(p, flat, Path(inputs["flat"]).name) for p in paths), strict=True)
    offsets = align_offsets(paths, ctx)
    sky = skyflat.super_sky(list(raw), offsets, params["star_size_px"], params["nsigma"])  # the dither check's advice
    illum = skyflat.illumination(sky, flat, params["smooth"])
    corrected = flat * illum
    stem = Path(inputs["flat"]).with_suffix("")
    note = f"CAL-11 mkillumflat: smoothed super-sky / flat from {len(paths)} dithered lights"
    out = {}
    for key, data, what in (("corrected_flat", corrected, "flat x illumination"), ("illumination", illum, "ratio")):
        header = flat_header.copy()
        header.add_history(note)
        header.add_history(f"CAL-11: {what}, smooth {params['smooth']} px")
        provenance.to_fits(header, provenance.record("calibration.illumination", params, {"flat": inputs["flat"]}))
        out[key] = masters.save(f"{stem}_{'sky' if key == 'corrected_flat' else 'illum'}.fits", data, header)
    out["illumination_range"] = round(float(100 * (np.nanmax(illum) - np.nanmin(illum))), 3)
    name, lights = Path(out["corrected_flat"]).name, zip(paths, fielded, strict=True)
    out["calibrated"] = [_reflat(p, illum if f else corrected, name) for p, f in lights if params["correct_lights"]]
    return out


def _unflat(path, flat, flat_name):
    """(the light before its flat, flat-fielded?): masters.calibrate divided by the master as it is, so times the
    flat when its CALF names this flat, as it is when it names none; another flat, or a light corrected, refused."""
    data, header = masters.load(path)
    used = str(header.get("CALF", "none"))
    if DONE in header:
        raise AppError("{file} is corrected with the night sky already: calibrate the night again first",
                       file=Path(path).name)  # fmt: skip
    if used not in ("none", flat_name):
        raise AppError("{file} was flat-fielded with {used}, not with {flat}", file=Path(path).name, used=used,
                       flat=flat_name)  # fmt: skip
    return (data * flat, True) if used == flat_name else (data, False)


def _reflat(path, illum, name):
    """The light flat-fielded again with flat × illum: SCI / illum, VAR / illum², the corrected flat named; a light
    not flat-fielded before is given the corrected flat itself as `illum`."""
    from astropy.io import fits

    with fits.open(path) as hdul:
        hdus = fits.HDUList([h.copy() for h in hdul])
    i = masters.image_hdu(hdus)
    hdus[i].data = (hdus[i].data / illum).astype(np.float32)
    if "VAR" in hdus:
        hdus["VAR"].data = (hdus["VAR"].data / illum**2).astype(np.float32)
    for h in {0, i}:
        hdus[h].header[DONE] = (name, "flat-fielded again with the night sky's flat")
        hdus[h].header.add_history(f"CAL-11: divided by the illumination correction ({name})")
    write_fits(hdus, path, output_verify="silentfix")
    return str(path)
