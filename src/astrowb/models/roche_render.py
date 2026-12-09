"""The system as a picture (plans/models.md MOD-16), without Qt: the two surface grids of models.roche_lc as
quadrilaterals on the sky at a phase, back faces culled, sorted far to near for a painter's algorithm.

Each face is a grid cell of roche_lc.star with its four corners on the model's own surface (roche.radius, the
neck plane cut as the model cuts it; faces wholly on a contact star's neck plane are left out, as the model leaves
them dark). Its shade is the model's emergent intensity towards the drawing's view: the element's normal intensity
(i0: gravity darkening and spots as the caller built the star, e.g. with radiation or spots.spotted) times its
limb darkening at μ. Faces the observer cannot see because the other star is in front are flagged (`hidden`, the
light-curve code's own sight-line test) so that a view from another side can dim them. A painter's algorithm is
enough for two convex lobes and a contact envelope seen from outside.
"""

import numpy as np

from ..occult.laws import intensity as limb
from . import roche, roche_lc

VIEWS = ("observer", "top")


def corners(star):
    """The (n, 4, 3) corners of every cell of a roche_lc star in the binary frame, ordered so that the face turns
    its front (counter-clockwise) outwards, and the mask of the faces kept (not wholly on the neck plane)."""
    if "corners" in star:
        return star["corners"], star["kept"]
    c = star["cells"]
    th = np.stack([c[:, 0], c[:, 1], c[:, 1], c[:, 0]], axis=1)  # (θ, φ) corners: +θ then +φ is outward
    ph = np.stack([c[:, 2], c[:, 2], c[:, 3], c[:, 3]], axis=1)
    u = roche_lc._dirs(th, ph)
    kept = np.ones(len(c), bool)
    if star["roche"] is None:
        r = np.full(th.shape, float(star["r"][0]))
    else:
        q, om = star["roche"]
        r = np.array([[roche.radius(om, q, x, z, neck=True) for x, _y, z in row] for row in u])
        kept = ~np.all(u[..., 0] * r >= star["neck"] * (1 - 1e-9), axis=1)
    xyz = u * r[..., None]
    if star["second"]:
        xyz = xyz * [-1, -1, 1] + [1.0, 0, 0]
    star["corners"], star["kept"] = xyz, kept  # cached: the corners do not change with the phase
    return xyz, kept


def observer_direction(phase, incl):
    """The unit vector towards the observer in the binary frame (as roche_lc.flux)."""
    i, a = np.radians(incl), 2 * np.pi * phase
    return np.array([np.sin(i) * np.cos(a), -np.sin(i) * np.sin(a), np.cos(i)])


def _basis(look, toward_observer):
    """Screen x and y (right, up) for a view from direction `look`: up is the orbital axis projected, or, looking
    along it, away from the observer (the observer at the bottom of the picture)."""
    up = np.array([0, 0, 1.0]) - look[2] * look
    if np.linalg.norm(up) < 1e-9:
        up = -(toward_observer - (toward_observer @ look) * look)
        if np.linalg.norm(up) < 1e-9:  # the observer on the axis too (i = 0): any fixed direction
            up = np.array([1.0, 0, 0])
    up /= np.linalg.norm(up)
    return np.cross(up, look), up


def scene(star1, star2, phase, incl, view="observer"):
    """The faces seen from `view` ("observer" or "top", from +z, the orbital plane) at a phase: {"polygons" (m, 4, 2)
    screen coordinates (separation 1), "shade" (m,) emergent intensity, "star" (m,) 0 or 1, "hidden" (m,) eclipsed
    for the observer}, ordered far to near, and "centre": the screen position of the midpoint between the stars."""
    if view not in VIEWS:
        raise ValueError(f"unknown view: {view}")
    obs = observer_direction(phase, incl)
    look = obs if view == "observer" else np.array([0, 0, 1.0])
    ex, ey = _basis(look, obs)
    parts = []
    for n, (me, other) in enumerate(((star1, star2), (star2, star1))):
        xyz, kept = corners(me)
        poly = np.stack([xyz @ ex, xyz @ ey], axis=-1)
        x, y = poly[..., 0], poly[..., 1]
        signed = 0.5 * np.sum(x * np.roll(y, -1, axis=1) - np.roll(x, -1, axis=1) * y, axis=1)
        front = kept & (signed > 0)
        mu = np.clip(me["normal"][front] @ look, 0, 1)
        law, coeffs = me["ld"]
        shade = me["i0"][front] * limb(mu, law, coeffs)
        hidden = roche_lc._hidden(me["xyz"][front], obs, other)
        depth = xyz[front].mean(axis=1) @ look
        parts.append((poly[front], shade, np.full(len(shade), n), hidden, depth))
    poly, shade, which, hidden, depth = (np.concatenate(p) for p in zip(*parts, strict=True))
    order = np.argsort(depth, kind="stable")  # far first
    mid = 0.5 * (star1["centre"] + star2["centre"])
    return {"polygons": poly[order], "shade": shade[order], "star": which[order], "hidden": hidden[order],
            "centre": (float(mid @ ex), float(mid @ ey))}  # fmt: skip
