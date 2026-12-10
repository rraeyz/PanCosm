"""Names of the calibrated lights from a pattern (plans/calibration.md CAL-14, Settings → Files).

    check(pattern)                                  AppError for a token it does not know
    rel = file_name(pattern, header, original, n, taken)
                                                    "M42/2026-12-09/IMG_0001" (no extension; "/" makes folders)

Tokens: {name} the original file name without extension, {object}, {filter}, {date} (DATE-OBS, YYYY-MM-DD), {night}
(the evening's date, as calibration/nights.py names a night), {exptime}, {n} (the light's number, 0001...), {type}
(IMAGETYP). A header without the value gives "unknown". The default "{name}" keeps the names of before.
"""

import re
import string
from pathlib import Path

from ..core.errors import AppError

DEFAULT = "{name}"
TOKENS = ("name", "object", "filter", "date", "night", "exptime", "n", "type")
_UNSAFE = re.compile(r'[<>:"\\|?*/\x00-\x1f]')  # not allowed in a file name on Windows (and "/" anywhere)


def check(pattern):
    """The pattern (the default when empty); AppError when it has a token not in TOKENS or a stray brace."""
    pattern = pattern or DEFAULT
    try:
        fields = [f for _, f, _, _ in string.Formatter().parse(pattern) if f is not None]
    except ValueError:
        fields = [pattern]
    for f in fields:
        if f not in TOKENS:
            raise AppError("unknown token in the file name pattern: {token} (known: {tokens})",
                           token=f, tokens=", ".join("{" + t + "}" for t in TOKENS))  # fmt: skip
    return pattern


def _values(header, original, n):
    from ..hdr import get
    from .frames import _first
    from .nights import _night

    date = str(header.get("DATE-OBS") or "")
    exptime = get(header, "EXPTIME", "EXPOSURE")
    values = {
        "name": re.sub(r"\.(fits?|fts)(\.gz|\.fz)?$", "", Path(original).name, flags=re.I),
        "object": header.get("OBJECT"),
        "filter": _first(header, "FILTER", "FILTER1", "FILTNAME", "FILTERS", "HIERARCH ESO INS FILT1 NAME"),
        "date": date[:10] if re.match(r"\d{4}-\d\d-\d\d", date) else None,
        "night": _night({"date_obs": date}) if date else None,
        "exptime": None if exptime is None else f"{float(exptime):g}",
        "n": f"{n:04d}",
        "type": header.get("IMAGETYP"),
    }
    return {k: _UNSAFE.sub("_", str(v).strip()) or "unknown" if v not in (None, "") else "unknown"
            for k, v in values.items()}  # fmt: skip


def file_name(pattern, header, original, n, taken=None):
    """The light's name under the output folder, without extension. taken: names given earlier in the run; a name
    already in it gets _2, _3 ... (two lights never write one file) and is added."""
    filled = check(pattern).format(**_values(header, original, n))
    parts = [_UNSAFE.sub("_", p) for p in filled.split("/") if p.strip() not in ("", ".", "..")]
    rel = "/".join(parts) or "unknown"
    if taken is not None:
        base, k = rel, 1
        while rel.casefold() in taken:
            k += 1
            rel = f"{base}_{k}"
        taken.add(rel.casefold())
    return rel


def path(out, pattern, header, original, n, taken):
    """out / file_name(...), its folder made."""
    target = Path(out) / file_name(pattern, header, original, n, taken)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target
