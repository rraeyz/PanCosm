"""Quadratic limb-darkening tables from VizieR (plans/exoplanets.md EXO-3; ARC-14, cached forever as catalogues).

    rows = quadratic_table("V")      [[Teff, log g, [M/H], u1, u2], ...] for ATLAS, ξ = 2 km/s, least-squares fits

Claret & Bloemen 2011 (J/A+A/529/A75, table "table-af": columns logg, Teff, Z, xi, a, b, Filt, Met, Mod) for
Johnson–Cousins, Sloan and Kepler; Claret 2017 (J/A+A/600/A30, table "table25": logg, Teff, Z, xi, aLSM, bLSM, Mod)
for TESS. Column names from the catalogues' VizieR metadata; the Filt codes are those in the table's rows, matched
to the passbands its abstract names (Johnson–Cousins UBVRI, Sloan u*g*r*i*z*, Kepler Kp; Strömgren is u v b y).
Both use the quadratic law I(μ)/I(1) = 1 − a(1 − μ) − b(1 − μ)², so (a, b) = (u1, u2). ATLAS models (the only ones
covering every [M/H]), microturbulence 2 km/s and the least-squares method (the papers' main set; flux
conservation is their error check).
"""

CB2011 = "Claret & Bloemen 2011, A&A 529, A75 (VizieR J/A+A/529/A75)"
C2017 = "Claret 2017, A&A 600, A30 (VizieR J/A+A/600/A30)"
_CB = "J/A+A/529/A75/table-af", ("a", "b")
FILTERS = {**{b: b for b in "UBVRI"}, **{b: b + "*" for b in "ugriz"}, "Kepler": "Kp"}  # band -> Filt code
TABLES = {  # band -> (VizieR table, coefficient columns, Filt code or None, citation)
    **{band: (*_CB, code, CB2011) for band, code in FILTERS.items()},
    "TESS": ("J/A+A/600/A30/table25", ("aLSM", "bLSM"), None, C2017),
}
XI = "2"  # km/s


def citation(band):
    return TABLES[band][3]


def quadratic_table(band):
    """[[Teff, log g, [M/H], u1, u2], ...] of the band's table (fetched once, then from the cache)."""
    from .cache import cached

    catalog, (a, b), code, _ = TABLES[band]

    def now():
        from . import vizier

        where = {"xi": XI, "Mod": "A"} | ({"Met": "L", "Filt": "=" + code} if code else {})
        tables = vizier.constraints(catalog, ["Teff", "logg", "Z", a, b, *(["Filt"] if code else [])], -1, **where)
        if not len(tables):
            raise LookupError(f"VizieR has no rows of {catalog} for {band}")
        t = tables[0]
        keep = [i for i in range(len(t)) if not code or str(t["Filt"][i]).strip() == code]  # "u*" is a wildcard
        return [[round(float(t[c][i]), 4) for c in ("Teff", "logg", "Z", a, b)] for i in keep]  # float32 → F7.4

    return cached("vizier", ("limb_darkening", catalog, code, XI), now)
