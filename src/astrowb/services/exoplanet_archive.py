"""A planet's parameter sets from the NASA Exoplanet Archive (plans/exoplanets.md EXO-10; ARC-14, cached): every
row of the Planetary Systems table `ps` (one per publication, `pl_refname` naming it, `default_flag` 1 on the
archive's default set) and the row of the composite table `pscomppars`.

    sets = parameter_sets("Qatar-1 b")     [{"ref", "default", "values": {name: (value, error)}}, ...]

The composite comes first, then the default set, then the others. An error is the mean of the archive's upper
(err1) and lower (err2, negative) errors, or None when the archive gives none.
"""

import json
import re

from . import http

URL = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
SOURCE = "NASA Exoplanet Archive"
COLUMNS = {
    "period": "pl_orbper",  # d
    "tc": "pl_tranmid",  # BJD_TDB
    "k": "pl_ratror",
    "a_rs": "pl_ratdor",
    "b": "pl_imppar",
    "teff": "st_teff",  # K
    "logg": "st_logg",
    "feh": "st_met",
    "rho": "st_dens",  # g/cm³
}


def _ask(table, planet):
    from .cache import cached

    cols = ",".join(["pl_name", *(f"{c},{c}err1,{c}err2" for c in COLUMNS.values())])
    if table == "ps":
        cols += ",pl_refname,default_flag"
    query = f"select {cols} from {table} where lower(pl_name)=lower('{planet}')"

    def now():
        return json.loads(http.get(URL, {"query": query, "format": "json"}, 30).decode("utf-8"))

    return cached("exoplanet_archive", (table, planet.lower()), now)


def planet_name(name):
    """'Qatar-1' -> 'Qatar-1 b' (as planning.ephemerides.exoplanet); quotes dropped (the name goes into ADQL)."""
    planet = name.strip().replace("'", "")
    return planet + " b" if planet[-1:].isdigit() else planet


def reference(html):
    """The citation text of pl_refname ('<a refstr=... href=...>Bonomo et al. 2017</a>' -> 'Bonomo et al. 2017')."""
    import html as entities

    return entities.unescape(re.sub(r"<[^>]*>", "", str(html or ""))).strip()  # '&Ouml;zt&uuml;rk &amp; Erdem'


def _number(v):
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def one_set(row, ref, default=False):
    values = {}
    for name, col in COLUMNS.items():
        v = _number(row.get(col))
        if v is None:
            continue
        errs = [abs(e) for e in (_number(row.get(col + "err1")), _number(row.get(col + "err2"))) if e is not None]
        values[name] = (v, sum(errs) / len(errs) if errs else None)
    return {"ref": ref, "default": default, "values": values}


def parameter_sets(name, ask=_ask):
    """The composite and every published set of the planet; ask(table, planet) -> rows (dicts) is the archive."""
    from ..planning.targets import TargetError

    planet = planet_name(name)
    composite, rows = ask("pscomppars", planet), ask("ps", planet)
    if not composite and not rows:
        raise TargetError(f"the NASA Exoplanet Archive does not know '{planet}'")
    sets = [one_set(r, f"{SOURCE}, composite") for r in composite[:1]]
    sets += sorted(
        (one_set(r, f"{SOURCE}, {reference(r.get('pl_refname'))}", str(r.get("default_flag")) == "1") for r in rows),
        key=lambda s: not s["default"],
    )
    return sets
