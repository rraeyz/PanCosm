"""Frames read out by several amplifiers (plans/calibration.md CAL-4; IRAF mscred / ccdproc per amplifier): each
amplifier has its own overscan strip, bias level and gain. Every amplifier's part is corrected by its own overscan,
scaled to the first amplifier's gain (one unit for the whole frame) and put in its place on the detector.

    amps = layout(header)          [{"data", "bias", "det", "gain"}] from DATASECn / BIASSECn / DETSECn / GAINn
    image = join(raw, header)      the overscan-corrected, gain-matched, trimmed frame (None when one amplifier)
    Joined(read, header).rows(r0, r1)   rows r0:r1 of that frame, reading only what they need (the run's blocks)
"""

import numpy as np

from .masters import overscan_level, section


def layout(header, max_amps=16):
    """The amplifiers the header describes (numbered keywords), or [] for a one-amplifier frame."""
    from ..hdr import get

    amps = []
    for n in range(1, max_amps + 1):
        data, bias = section(header.get(f"DATASEC{n}", "")), section(header.get(f"BIASSEC{n}", ""))
        if data is None or bias is None:
            continue
        det = section(header.get(f"DETSEC{n}", "")) or data
        amps.append({"n": n, "data": data, "bias": bias, "det": det,
                     "gain": float(get(header, f"GAIN{n}", "GAIN", default=1.0) or 1.0)})  # fmt: skip
    return amps if len(amps) > 1 else []


class Joined:
    """The joined frame of a multi-amplifier header, read block by block. read(sections) -> the raw pixels there;
    each amplifier's overscan level is fitted once, from its strip."""

    def __init__(self, read, amps, order=1):
        self.read, self.amps, self.g0 = read, amps, amps[0]["gain"]
        for a in amps:
            a["level"] = overscan_level(read(a["bias"]), a["bias"], a["data"], order=order)
        rows, cols = [a["det"][0] for a in amps], [a["det"][1] for a in amps]
        self.y0, self.x0 = min(r.start for r in rows), min(c.start for c in cols)
        self.ny, self.nx = max(r.stop for r in rows) - self.y0, max(c.stop for c in cols) - self.x0

    def rows(self, r0, r1):
        """Rows r0:r1 of the joined frame (NaN where no amplifier lands)."""
        out = np.full((r1 - r0, self.nx), np.nan, np.float32)
        for a in self.amps:
            (dr, dc), (sr, sc) = a["det"], a["data"]
            lo, hi = max(dr.start, self.y0 + r0), min(dr.stop, self.y0 + r1)
            if lo >= hi:
                continue
            level = a["level"][lo - dr.start : hi - dr.start] if a["level"].shape[0] > 1 else a["level"]
            part = self.read((slice(sr.start + lo - dr.start, sr.start + hi - dr.start), sc)) - level
            out[lo - self.y0 - r0 : hi - self.y0 - r0, dc.start - self.x0 : dc.stop - self.x0] = part * (
                a["gain"] / self.g0
            )
        return out


def join(raw, header, order=1):
    """The frame with each amplifier's overscan removed, scaled to the first amplifier's gain (ADU of amplifier 1)
    and placed by its DETSEC; None when the header names fewer than two amplifiers."""
    amps = layout(header)
    if not amps:
        return None
    raw = np.asarray(raw, np.float64)
    j = Joined(lambda s: raw[s], amps, order)
    return j.rows(0, j.ny)


def joined_header(header, joined):
    """The header of a joined frame: the per-amplifier sections applied (so it is not joined twice) and, when the
    amplifiers' gains were given, GAIN of amplifier 1 — the unit the joined frame is in."""
    out = header.copy()
    for a in joined.amps:
        for key in (f"DATASEC{a['n']}", f"BIASSEC{a['n']}"):
            out.add_history(f"{key} {header[key]} applied")
            del out[key]
    if f"GAIN{joined.amps[0]['n']}" in header:
        out["GAIN"] = (joined.g0, "e-/ADU of amplifier 1: the joined frame's unit")
    return out
