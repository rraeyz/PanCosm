"""Multi-extension frames in the calibration run (plans/calibration.md CAL-4; IRAF mscred's ccdproc per extension):
when the lights hold several image extensions, the whole run (masters and lights) is made once per extension, with
the same plan, each in its own sub-folder of the output; every calibrated light is then written back as one
multi-extension file with the light's extension structure and names. Only one extension's frames and masters are
in memory at a time.

    out = run(inputs, params, ctx, one_run)    one_run(inputs, params, ctx) -> the run's dict for one image
"""

from pathlib import Path

import numpy as np
from astropy.io import fits

from ..core.atomic import write_fits
from ..io.fits import find_image_hdu
from ..io.lzw import readable
from . import masters


def images(path):
    """[(index, EXTNAME or "")] of the image HDUs (2 or more axes) of a file; a frame's own VAR / DQ planes
    (core/planes.py) are not images of their own."""
    with fits.open(readable(path)) as hdul:
        return [(i, h.name if i else "") for i, h in enumerate(hdul)
                if h.header.get("NAXIS", 0) >= 2 and h.name not in ("VAR", "DQ")]  # fmt: skip


def run(inputs, params, ctx, one_run):
    """one_run for a single-image night; per extension, then merged, when the first light (else the first frame)
    holds several images."""
    frames = inputs["frames"]
    first = next((f for f in frames if f.get("kind") == "light"), frames[0] if frames else None)
    exts = images(first["path"]) if first else []
    if len(exts) < 2:
        return one_run(inputs, params, ctx)
    # shortcut: the masters library holds single-image masters and colour mosaics are single-chip cameras: both
    # left out of a multi-extension night until such data turns up
    params = params | {"library_folder": "", "split_colour": False}
    out, parts = Path(inputs["output_dir"]), []
    for index, name in exts:
        sub = out / (name or f"ext{index}")
        with masters.extension(index):
            parts.append((sub.name, one_run(inputs | {"output_dir": str(sub)}, params, ctx)))
    return _merged(parts, exts, out)


def _merged(parts, exts, out):
    """The per-extension results as one: lights (and arcs) merged into multi-extension files in `out`, masters and
    their reports listed under their extension's folder."""
    res = dict(parts[0][1])
    for key in ("calibrated", "arcs"):
        res[key] = [write_back([p[1][key][j] for p in parts], exts, out) for j in range(len(res[key]))]
    for key in ("masters", "failed_masters", "trails", "dark_scales", "lights_report"):
        res[key] = [x for _, p in parts for x in p[key]]
    res["warnings"] = list(dict.fromkeys(w for _, p in parts for w in p["warnings"]))
    for key in ("quality", "master_methods"):
        res[key] = {f"{sub}/{k}": v for sub, p in parts for k, v in p[key].items()}
    return res


def write_back(paths, exts, out):
    """One calibrated light from its per-extension files (paths, in the order of exts): a primary HDU, then each
    extension under its own name, written and read one extension at a time; the per-extension files are removed."""
    path = out.joinpath(*Path(paths[0]).relative_to(out).parts[1:])  # under the name pattern's folders (CAL-14)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    for n, ((index, name), part) in enumerate(zip(exts, paths, strict=True)):
        with fits.open(part) as hdul:
            hdu = hdul[find_image_hdu(hdul)]
            data, header = np.array(hdu.data, np.float32), hdu.header.copy()
            if "VAR" in hdul or "DQ" in hdul:
                header.add_history("planes: VAR / DQ not kept in the multi-extension file")
        if index == 0:  # the light's primary HDU held an image
            write_fits(fits.PrimaryHDU(data, header), tmp, output_verify="silentfix")
        else:
            if n == 0:  # a header-only primary, as the light's (keywords of the primary are in every extension)
                write_fits(fits.PrimaryHDU(), tmp)
            header.remove("EXTNAME", ignore_missing=True)
            if name:
                header["EXTNAME"] = name
            fits.append(tmp, data, header, output_verify="silentfix")
    for part in paths:
        Path(part).unlink()
    tmp.replace(path)
    return str(path)
