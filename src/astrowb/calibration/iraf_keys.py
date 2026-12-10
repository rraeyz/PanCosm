"""The calibration facts of a light as the keywords other programs read (plans/calibration.md CAL-14): CALSTAT as
MaxIm DL writes it, ZEROCOR / DARKCOR / FLATCOR / LINCOR as IRAF ccdproc does. Only corrections actually applied
are written. TRIM and OVERSCAN come from masters.load, CRCOR from the cosmic-ray step."""

from pathlib import Path

from ..core.provenance import checksum

MASTER_KEYS = (("bias", "ZEROCOR"), ("dark", "DARKCOR"), ("flat", "FLATCOR"))


def write(header, used, linearity=()):
    """used: {"bias"|"dark"|"flat": master path} of the masters applied; linearity: the coefficients applied."""
    letters = "".join(k[0].upper() for k in ("bias", "dark", "flat") if k in used)
    if letters:
        header["CALSTAT"] = (letters, "calibrations applied: B bias, D dark, F flat")
    for kind, key in MASTER_KEYS:
        if kind in used:
            master(header, key, used[kind])
    if linearity:
        header["LINCOR"] = (" ".join(f"{float(c):g}" for c in linearity)[-68:], "linearity coefficients c0 c1 ...")


def master(header, key, path):
    """key = the master's file name, its checksum (core.provenance.checksum, BLAKE2b, as the provenance records
    name the masters) in the comment. A card holds 80 characters: a long name keeps its tail, so the whole checksum
    still fits."""
    comment = f"blake2b {checksum(path)}" if Path(path).is_file() else "master file not found"
    room = 80 - len(f"{key:8}= ''") - len(" / ") - len(comment)
    header[key] = (Path(path).name[-room:], comment)
