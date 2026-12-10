"""Resuming an interrupted calibration run (plans/calibration.md CAL-14): a light whose calibrated file is already
there, complete, with the provenance hash (PROCHASH) this run would write, is kept instead of written again; so is a
master. The hash names the inputs by their checksums and the run's parameters (core/provenance.py), so a changed
frame, master or setting writes the file anew.

    hashed(params)                         the parameters as the provenance records them ("resume" left out)
    same(path, digest)                     the file is complete and carries that PROCHASH
    kept(stem, pattern, entry, built, flat_used, params)   the light's files when all are kept, else []
"""

import warnings
from pathlib import Path

from astropy.io import fits

from ..core import provenance
from ..io import bayer


def hashed(params):
    """Resuming does not change what is written: a resumed run and a full one record the same hash."""
    return {k: v for k, v in params.items() if k != "resume"}


def same(path, digest):
    """True when path is a whole FITS file (no `.part` beside it, its last HDU's data inside the file) whose header
    (the primary's, or a compressed image's) has PROCHASH == digest."""
    path = Path(path)
    if not path.is_file() or path.with_name(path.name + ".part").exists():
        return False
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # a cut file's "may have been truncated": the size test below says it
            with fits.open(path) as hdul:
                hashes = [h.header.get("PROCHASH") for h in hdul]  # reads every header
                info = hdul[-1].fileinfo()
                whole = info["datLoc"] + info["datSpan"] <= path.stat().st_size
    except (OSError, ValueError, IndexError):
        return False
    return whole and digest in hashes


def kept(stem, pattern, entry, built, flat_used, params):
    """The light's calibrated files (one per colour of a split mosaic) when resuming and every one of them is the
    same as this run would write; else [] (all are written)."""
    if not params.get("resume"):
        return []
    used = {k: built[entry[k]][2] for k in ("bias", "dark", "flat") if entry[k] and (k != "flat" or flat_used)}
    rec = provenance.record("calibration.run", hashed(params), {"light": entry["light"], **used})
    digest = provenance.digest(rec)
    paths = [f"{stem}_{c}.fits" for c in bayer._phases(pattern)] if pattern else [f"{stem}.fits"]
    return paths if all(same(p, digest) for p in paths) else []
