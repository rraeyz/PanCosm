"""Quadratic limb-darkening coefficients of a star from the published tables (plans/exoplanets.md EXO-3).

    coefficients("TESS", 5800, 4.44, 0.0)   {"u1", "u2", "source"}

Trilinear interpolation in (Teff, log g, [M/H]) between the eight table nodes around the star (linear in each
axis, the smallest standard choice). A star outside the table, or whose surrounding nodes are not all in it, is
refused: EXOFASTv2 likewise rejects a step without a table value rather than extrapolate. Tables:
services.limb_darkening (Claret & Bloemen 2011; Claret 2017 for TESS). PRIOR_WIDTH is the plan's floor for model
differences, EXOFASTv2's u1err = u2err = 0.05.
"""

import numpy as np

PRIOR_WIDTH = 0.05


def interpolate(rows, teff, logg, feh):
    """(u1, u2) at the star from rows [[Teff, log g, [M/H], u1, u2], ...] on a rectilinear (possibly sparse) grid."""
    grid = {tuple(r[:3]): r[3:5] for r in rows}
    corners, weights = [], []
    for axis, x in enumerate((teff, logg, feh)):
        nodes = np.unique([k[axis] for k in grid])
        if not nodes[0] <= x <= nodes[-1]:
            raise ValueError(f"no limb-darkening coefficients for Teff {teff}, log g {logg}, [Fe/H] {feh}")
        i = min(int(np.searchsorted(nodes, x, side="right")) - 1, len(nodes) - 2) if len(nodes) > 1 else 0
        lo, hi = nodes[i], nodes[min(i + 1, len(nodes) - 1)]
        w = 0.0 if hi == lo else (x - lo) / (hi - lo)
        corners.append((lo, hi))
        weights.append(w)
    u = np.zeros(2)
    for bits in np.ndindex(2, 2, 2):
        w = np.prod([weights[a] if b else 1 - weights[a] for a, b in enumerate(bits)])
        if w == 0:
            continue
        key = tuple(corners[a][b] for a, b in enumerate(bits))
        if key not in grid:
            raise ValueError(f"no limb-darkening coefficients for Teff {teff}, log g {logg}, [Fe/H] {feh}")
        u += w * np.asarray(grid[key], float)
    return float(u[0]), float(u[1])


def coefficients(band, teff, logg, feh, law="quadratic"):
    """{"u1", "u2", "source"} for the band (services.limb_darkening.TABLES) from its table (VizieR, then the cache)."""
    from ..services import limb_darkening as tables

    if law != "quadratic":
        raise ValueError(f"the tables give the quadratic law, not {law}")
    if band not in tables.TABLES:
        raise ValueError(f"no limb-darkening table for the band {band}")
    u1, u2 = interpolate(tables.quadratic_table(band), teff, logg, feh)
    return {"u1": u1, "u2": u2, "source": tables.citation(band)}
