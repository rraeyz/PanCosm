"""TESS and Kepler/K2 light curves from the MAST archive, as light curves the other tools understand.

The mission pipelines' light-curve files (SPOC for TESS, the Kepler pipeline for Kepler/K2) carry times in
BJD_TDB minus a reference (BJDREFI + BJDREFF: 2457000 for TESS, 2454833 for Kepler) and the PDCSAP flux,
corrected for instrumental trends. Points the pipeline flags in QUALITY are dropped by a bitmask (none / default /
hard, as lightkurve does); each file (sector / quarter) is divided by its median and the files are joined in time
order, which is lightkurve's stitch() with its default normalize().
"""

from pathlib import Path

import numpy as np

MISSIONS = ("TESS", "Kepler", "K2")

# QUALITY bits whose cadences are dropped, copied from lightkurve 2.6.0 (MIT) utils.TessQualityFlags (bits of the TESS
# Science Data Products Description Document, EXP-TESS-ARC-ICD-0014) and utils.KeplerQualityFlags (Kepler Archive
# Manual, Table 2.3; K2 uses the Kepler flags). "default": cadences that are certainly useless; "hard" adds flags
# that may mark useful ones (TESS: aperture / collateral cosmic ray, both stray-light flags; Kepler: sensitivity
# dropout, both cosmic-ray flags, possible thruster firing).
_TESS_DEFAULT = 1 | 2 | 4 | 8 | 16 | 32 | 128 | 512 | 16384
_KEPLER_DEFAULT = 1 | 2 | 4 | 8 | 32 | 256 | 16384 | 65536 | 1048576
QUALITY_BITMASKS = {
    "TESS": {"none": 0, "default": _TESS_DEFAULT, "hard": _TESS_DEFAULT | 64 | 1024 | 2048 | 4096},
    "Kepler": {"none": 0, "default": _KEPLER_DEFAULT, "hard": _KEPLER_DEFAULT | 128 | 1024 | 8192 | 524288},
}
LOW_FRACTION = 0.8  # CROWDSAP / FLFRCSAP below this: the depths and amplitudes are not the star's alone


def read_mission_lc(path, flux="PDCSAP", quality="default"):
    """{time (BJD_TDB), rel_flux, rel_flux_err, crowding, warnings, ...} of one pipeline light-curve file; flux
    PDCSAP or SAP, quality one of QUALITY_BITMASKS' "none" / "default" / "hard"."""
    if flux not in ("PDCSAP", "SAP"):
        raise ValueError(f"unknown flux column {flux}: PDCSAP or SAP")
    from astropy.io import fits

    with fits.open(path) as hdul:
        head = hdul[0].header
        lc = hdul["LIGHTCURVE"]
        h, d = lc.header, lc.data
        ref = float(h.get("BJDREFI", 0)) + float(h.get("BJDREFF", 0.0))
        t = np.asarray(d["TIME"], float) + ref
        f = np.asarray(d[f"{flux}_FLUX"], float)
        e = np.asarray(d[f"{flux}_FLUX_ERR"], float)
        q = np.asarray(d["QUALITY"], int) if "QUALITY" in d.names else np.zeros(len(t), int)
        fractions = {k: h.get(k, head.get(k)) for k in ("CROWDSAP", "FLFRCSAP")}
    tess = "TESS" in str(head.get("TELESCOP", "")).upper()
    try:
        keep = (q & QUALITY_BITMASKS["TESS" if tess else "Kepler"][quality]) == 0
    except KeyError:
        raise ValueError(f"unknown quality mask {quality}: none, default or hard") from None
    # the median of every kept cadence with a flux, as lightkurve's normalize() takes np.nanmedian
    good = keep & np.isfinite(f)
    med = np.median(f[good]) if good.any() else np.nan
    ok = good & np.isfinite(t) & np.isfinite(e)
    part = head.get("SECTOR", head.get("QUARTER", head.get("CAMPAIGN", "")))
    if "CAMPAIGN" in head:  # K2 files say TELESCOP = Kepler, MISSION = K2
        part = f"C{part}"
    source = f"{head.get('MISSION', head.get('TELESCOP', '')).strip()} {part}".strip()
    crowding = {"source": source} | {k.lower(): None if v is None else float(v) for k, v in fractions.items()}
    return {
        "time": t[ok].tolist(),
        "rel_flux": (f[ok] / med).tolist(),
        "rel_flux_err": (e[ok] / med).tolist(),
        "time_scale": "BJD_TDB",
        "source": source,
        "crowding": [crowding],
        "warnings": low_fraction_warnings(crowding),
        "quality": q[ok].tolist(),  # the kept points' QUALITY bits, for the Clean stage's filter
        "quality_flags": "TESS" if tess else "Kepler",
    }


def low_fraction_warnings(c):
    """Warnings for a CROWDSAP or FLFRCSAP below LOW_FRACTION (both in the light-curve file's header)."""
    out = []
    if c.get("crowdsap") is not None and c["crowdsap"] < LOW_FRACTION:
        out.append(f"{c['source']}: only {c['crowdsap']:.2f} of the light in the aperture is the star's (CROWDSAP): "
                   "other stars make its depths and amplitudes smaller")  # fmt: skip
    if c.get("flfrcsap") is not None and c["flfrcsap"] < LOW_FRACTION:
        out.append(f"{c['source']}: the aperture holds only {c['flfrcsap']:.2f} of the star's light (FLFRCSAP)")
    return out


def join(curves):
    """Several sectors / quarters into one light curve, in time order."""
    from ..photometry.nights import mixed_standards

    mixed_standards(curves)
    keys = ("time", "rel_flux", "rel_flux_err")
    t, f, e = (np.concatenate([np.asarray(c[k], float) for c in curves]) for k in keys)
    order = np.argsort(t)
    return {
        "time": t[order].tolist(),
        "rel_flux": f[order].tolist(),
        "rel_flux_err": e[order].tolist(),
        "time_scale": "BJD_TDB",
        "source": ", ".join(c["source"] for c in curves),
        "crowding": [x for c in curves for x in c.get("crowding", [])],
        "warnings": [w for c in curves for w in c.get("warnings", [])],
    } | _joined_quality(curves, order)


def _joined_quality(curves, order):
    """The points' QUALITY bits in the joined order, when every curve has them."""
    if not all("quality" in c for c in curves):
        return {}
    q = np.concatenate([np.asarray(c["quality"], int) for c in curves])[order]
    return {"quality": q.tolist(), "quality_flags": curves[0]["quality_flags"]}


def flagged(quality, flags, preset):
    """True for the points whose QUALITY bits are in the preset: QUALITY_BITMASKS[flags]' "default" / "hard", or
    "any" (any bit set)."""
    q = np.asarray(quality, int)
    if preset == "any":
        return q != 0
    return (q & QUALITY_BITMASKS[flags][preset]) != 0


def _lookup(target, mission, observations):
    """MAST's product list of target, kept a day (ARC-14); a list handed in (tests) is not the archive's: not kept."""
    if not str(target).strip():
        raise ValueError("give the target's name or coordinates")
    from ..services import mast
    from ..services.cache import cached

    def lookup():
        return mast.products(target, mission, observations)

    return (
        lookup() if observations is not None else cached("lightcurves", ("mast", str(target).strip(), mission), lookup)
    )


def _light_curves(products):
    """The light-curve products and their pipeline ("author") names."""
    # light curves: "LC" (TESS), "LLC" (Kepler / K2 long cadence); the product list names the pipeline in
    # "project" (MAST client 0.4.11, 2026; "provenance_name" before)
    lcs = products[np.isin(np.asarray(products["productSubGroupDescription"], str), ["LC", "LLC"])]
    return lcs, np.asarray(lcs["provenance_name" if "provenance_name" in lcs.colnames else "project"], str)


def product_table(target, mission, observations=None):
    """[{obs_id, author, exptime (s), sector, file}] of the light curves MAST has of target, by sector; exptime and
    sector None where the archive leaves them empty (old cached lists have neither)."""
    lcs, names = _light_curves(_lookup(target, mission, observations))

    def num(row, col):
        v = row[col] if col in lcs.colnames else np.nan
        return None if np.ma.is_masked(v) or not np.isfinite(float(v)) else float(v)

    rows = [
        {"obs_id": str(r["obs_id"]), "author": str(a), "exptime": num(r, "t_exptime"),
         "sector": None if num(r, "sequence_number") is None else int(num(r, "sequence_number")),
         "file": str(r["productFilename"]) if "productFilename" in lcs.colnames else ""}
        for r, a in zip(lcs, names, strict=True)
    ]  # fmt: skip
    return sorted(rows, key=lambda r: (r["sector"] is None, r["sector"] or 0, r["author"], r["exptime"] or 0))


def download(target, mission, folder, author=None, observations=None, max_files=30, chosen=None):
    """Pipeline light-curve files of a target (name or 'RA Dec') into folder; returns their paths. chosen: the
    obs_ids of product_table rows to fetch (one product per sector, picked by the user); else by author."""
    lcs, names = _light_curves(_lookup(target, mission, observations))
    if chosen:
        products = lcs[np.isin(np.asarray(lcs["obs_id"], str), [str(c) for c in chosen])]
    else:
        # TESS: the 2-min SPOC light curves; the full-frame TESS-SPOC ones only when there are none (same sectors)
        wanted = [author] if author else {"TESS": ["SPOC", "TESS-SPOC"], "Kepler": ["Kepler"], "K2": ["K2"]}[mission]
        for name in wanted:
            products = lcs[names == name]
            if len(products):
                break
    if len(products) == 0:
        raise ValueError(f"no {mission} light curves for {target}")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    from ..services import mast

    table = mast.download(products[:max_files], folder, observations)
    return [str(p) for p in table["Local Path"]]
