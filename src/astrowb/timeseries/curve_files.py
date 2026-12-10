"""Light curves read from files as Light curves' Load reads them (a light-curve file, a survey export, a plain
table), and a folder of them for the period search over many stars (plans/period.md PER-17)."""

from pathlib import Path

import numpy as np

SUFFIXES = (".csv", ".txt", ".dat", ".ecsv")  # the Load dialog's filter
TOO_FEW = "fewer than 3 points with a time and a brightness"


def plain_table(path):
    """(time, brightness, errors or None) of a table: time and brightness columns, a third column the errors; a
    first line that does not start with a digit is a header."""
    path = str(path)
    data = np.genfromtxt(
        path,
        delimiter="," if path.endswith(".csv") else None,
        names=None,
        skip_header=1 if not Path(path).read_text().lstrip()[:1].isdigit() else 0,
    )
    err = data[:, 2] if data.ndim == 2 and data.shape[1] >= 3 else None
    return data[:, 0], data[:, 1], err


def read(path):
    """(time, relative flux or magnitude, errors or None) of any file Load reads."""
    from ..photometry import lcfile
    from . import surveys

    if lcfile.is_lcfile(path):
        t, flux, err, _ = lcfile.series(path)
        return t, flux, err
    try:
        rows = surveys.parse(Path(path).read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError, UnicodeError):
        rows = []
    if len(rows) >= 3:
        try:
            lc = surveys.to_light_curve(rows)
            return lc["time"], lc["rel_flux"], lc.get("rel_flux_err")
        except ValueError:
            pass  # not enough points in one band: read it as a plain table
    return plain_table(path)


def star_name(path):
    """The file's name without its light-curve suffixes: none of the readers keeps a star name of its own."""
    name = Path(path).name
    for suffix in (".lc.ecsv", *SUFFIXES):
        if name.lower().endswith(suffix):
            return name[: -len(suffix)]
    return name


def read_folder(folder):
    """([(name, time, flux, err or None)], [(file name, reason)]): every light-curve file of the folder, one star
    per file, in name order; a file that cannot be read is listed with why, never raised."""
    curves, skipped = [], []
    for path in sorted(Path(folder).iterdir()):
        if not path.is_file() or not path.name.lower().endswith(SUFFIXES):
            continue
        try:
            t, y, err = read(str(path))
            t, y = np.asarray(t, float), np.asarray(y, float)
            if t.ndim != 1 or np.count_nonzero(np.isfinite(t) & np.isfinite(y)) < 3:
                raise ValueError(TOO_FEW)
        except IndexError:  # one column, or none
            skipped.append((path.name, TOO_FEW))
            continue
        except (OSError, ValueError, KeyError) as e:
            skipped.append((path.name, str(e)))
            continue
        ok = np.isfinite(t) & np.isfinite(y)
        err = None if err is None else np.asarray(err, float)[ok]
        if err is not None and not np.all(np.isfinite(err) & (err > 0)):  # as Period search: no weights then
            err = None
        curves.append((star_name(path), t[ok], y[ok], err))
    return curves, skipped
