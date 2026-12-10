"""The lights before and after the calibration run (plans/calibration.md CAL-6 item 4).

Per group of lights (filter, exposure, binning): the sky level and the noise of the raw and of the calibrated
frames, the pixels the defect repair changed, the cosmic rays found and the lights left out with why. Measured on
the arrays the run already holds; sky = median, noise = robust σ (MAD × 1.4826) of every 4th pixel in both
directions (1/16 of the frame: a 61 MP light in a fraction of a second).

    seen = {}                                     path -> what one light gave
    add(seen, path, raw, calibrated, defects, cosmic_masks)
    left_out(seen, path, error)
    summary(seen, frames) -> [{filter, exptime, binning, frames, sky_before, noise_before, sky_after, noise_after,
                               repaired, cosmic_rays, left_out: [{file, reason, error}]}]
"""

from pathlib import Path

import numpy as np
from scipy import ndimage

from .quality import _robust_sigma


def _sky(data):
    sub = np.asarray(data[::4, ::4], float)
    return float(np.nanmedian(sub)), _robust_sigma(sub)


def add(seen, path, raw, calibrated, defects, cosmic_masks):
    """One calibrated light; cosmic rays: connected groups of pixels in the cosmic-ray masks (one per colour)."""
    seen[path] = {
        "before": _sky(raw),
        "after": _sky(calibrated),
        "repaired": 0 if defects is None else int(np.count_nonzero(defects)),
        "cosmic_rays": sum(int(ndimage.label(m, structure=np.ones((3, 3)))[1]) for m in cosmic_masks),
    }


def left_out(seen, path, error):
    """A light the run could not read."""
    seen[path] = {"reason": "unreadable", "error": str(error)}


def summary(seen, frames):
    """One dict per group of lights, in the order of the frames; sky and noise are the medians over its frames."""
    groups = {}
    for f in frames:
        if f.path in seen:
            key = (f.filter or "", round(float(f.exptime or 0.0), 3), tuple(f.binning))
            groups.setdefault(key, []).append((f.path, seen[f.path]))
    out = []
    for (filt, exptime, binning), items in groups.items():
        done = [s for _, s in items if "before" in s]

        def mid(k, i, done=done):
            return float(np.median([s[k][i] for s in done])) if done else None

        out.append({
            "filter": filt, "exptime": exptime, "binning": list(binning), "frames": len(items),
            "sky_before": mid("before", 0), "noise_before": mid("before", 1),
            "sky_after": mid("after", 0), "noise_after": mid("after", 1),
            "repaired": sum(s["repaired"] for s in done), "cosmic_rays": sum(s["cosmic_rays"] for s in done),
            "left_out": [{"file": Path(p).name, "reason": s["reason"], "error": s["error"]}
                         for p, s in items if "reason" in s],
        })  # fmt: skip
    return out
