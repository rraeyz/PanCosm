"""EXO-3: quadratic limb darkening from the published tables. Interpolation on a synthetic grid written here; the
parsing on VizieR answers recorded on 2026-12-09 from vizier.idia.ac.za (tests/data/limb_darkening: J/A+A/529/A75
table-af for V, R and Filt "=u*", J/A+A/600/A30 table25 for TESS; Teff 5500..6000, log g 4..5, Z −0.1..0.1, ξ 2,
ATLAS, least-squares); and the Exoplanets window's "From the star"."""

from pathlib import Path

import numpy as np
import pytest
from astropy.io.votable import parse_single_table

from astrowb.exoplanets import limb_darkening as ld
from astrowb.services import limb_darkening as tables
from astrowb.services import vizier

DATA = Path(__file__).parent / "data" / "limb_darkening"
TEFF, LOGG, Z = (5000.0, 5250.0, 5500.0), (4.0, 4.5), (-0.1, 0.0, 0.1)


def u(t, g, z):  # bent on purpose: trilinear is exact only on the nodes and linear along each edge
    return 0.3 + 1e-4 * (t - 5000) + 0.05 * g + 0.2 * z + 1e-5 * (t - 5000) * z, 0.2 - 0.03 * g * z


def grid(drop=()):
    return [[t, g, z, *u(t, g, z)] for t in TEFF for g in LOGG for z in Z if (t, g, z) not in drop]


def test_grid_nodes_are_reproduced_and_edges_interpolated_linearly():
    rows = grid()
    for t in TEFF:
        for g in LOGG:
            for z in Z:
                assert ld.interpolate(rows, t, g, z) == pytest.approx(u(t, g, z), abs=1e-12)
    edges = (((5100.0, 4.5, 0.1), (5000.0, 4.5, 0.1), (5250.0, 4.5, 0.1), 0.4),
             ((5250.0, 4.2, 0.0), (5250.0, 4.0, 0.0), (5250.0, 4.5, 0.0), 0.4),
             ((5500.0, 4.0, -0.04), (5500.0, 4.0, -0.1), (5500.0, 4.0, 0.0), 0.6))  # fmt: skip
    for star, a, b, f in edges:
        want = (1 - f) * np.array(u(*a)) + f * np.array(u(*b))
        assert ld.interpolate(rows, *star) == pytest.approx(want, abs=1e-12)
    centre = [u(t, g, z) for t in TEFF[:2] for g in LOGG for z in Z[1:]]  # the cell's middle: the corners' mean
    assert ld.interpolate(rows, 5125.0, 4.25, 0.05) == pytest.approx(np.mean(centre, axis=0), abs=1e-12)


def test_outside_the_table_or_a_missing_corner_is_refused():
    rows = grid(drop=[(5500.0, 4.5, 0.1)])
    for star in ((4900.0, 4.5, 0.0), (5000.0, 5.0, 0.0), (5000.0, 4.5, 0.3), (5400.0, 4.4, 0.05)):
        with pytest.raises(ValueError, match="no limb-darkening coefficients"):
            ld.interpolate(rows, *star)
    assert ld.interpolate(rows, 5500.0, 4.5, 0.0) == pytest.approx(u(5500.0, 4.5, 0.0))  # the node needs no other


def recorded(monkeypatch):
    files = {"=V": "claret2011_V", "=R": "claret2011_R", "=u*": "claret2011_u"}
    asked = []

    def constraints(catalog, columns, row_limit, **where):
        asked.append((catalog, where))
        name = files[where["Filt"]] if "Filt" in where else "claret2017_tess"
        return [parse_single_table(DATA / f"{name}.xml").to_table()]

    monkeypatch.setattr(vizier, "constraints", constraints)
    return asked


def test_recorded_vizier_answers_give_the_published_values(monkeypatch):
    asked = recorded(monkeypatch)
    sun = {"V": (0.4650, 0.2565), "R": (0.3711, 0.2775), "TESS": (0.3075, 0.2743), "u": (0.8216, 0.0383)}
    for band, want in sun.items():  # the rows at Teff 5750, log g 4.5, Z 0 as VizieR prints them
        rows = tables.quadratic_table(band)
        assert len(rows) == 27 and [r[3:] for r in rows if r[:3] == [5750.0, 4.5, 0.0]] == [list(want)]
        got = ld.coefficients(band, 5750, 4.5, 0.0)
        assert (got["u1"], got["u2"]) == pytest.approx(want, abs=1e-12) and "Claret" in got["source"]
    assert asked[0] == ("J/A+A/529/A75/table-af", {"xi": "2", "Mod": "A", "Met": "L", "Filt": "=V"})
    assert asked[2][0] == "J/A+A/600/A30/table25" and "2017" in tables.citation("TESS")
    rows = tables.quadratic_table("V")
    near = ld.coefficients("V", 5800, 4.44, 0.0)  # between the nodes: by hand along Teff and log g
    node = {tuple(r[:2]): np.array(r[3:]) for r in rows if r[2] == 0.0}
    ft, fg = 50 / 250, 0.44 / 0.5
    want = ((1 - ft) * (1 - fg) * node[5750.0, 4.0] + ft * (1 - fg) * node[6000.0, 4.0]
            + (1 - ft) * fg * node[5750.0, 4.5] + ft * fg * node[6000.0, 4.5])  # fmt: skip
    assert (near["u1"], near["u2"]) == pytest.approx(want, abs=1e-12)
    assert len(asked) == 4  # the second look-up of V came from the cache
    with pytest.raises(ValueError):
        ld.coefficients("V", 5800, 4.44, 0.0, law="linear")


def test_the_window_fills_u1_u2_and_priors_from_the_star(qtbot, monkeypatch):
    from astrowb.ui import exoplanets_limbdark as ui
    from astrowb.ui.exoplanets_page import ExoplanetsPage

    recorded(monkeypatch)
    page = ExoplanetsPage()
    qtbot.addWidget(page)
    ui.ask(page)
    assert "archive set" in page.ld_note.text() and not page.ld_prior.isEnabled()
    page.archive_sets = [{"ref": "x", "default": True, "values": {"teff": (5750, 80), "logg": (4.5, 0.1)}}]
    page.set_choice.addItem("x")
    page.ld_band.setCurrentText("TESS")
    ui.ask(page)
    qtbot.waitUntil(lambda: page.ld_values is not None, timeout=10000)
    assert page.u1.value() == pytest.approx(0.3075) and page.u2.value() == pytest.approx(0.2743)
    assert "Claret 2017" in page.ld_note.text() and "solar" in page.ld_note.text()
    assert ui.chosen_priors(page) == {}
    page.ld_prior.setChecked(True)
    assert page.fit_ld.isChecked() and ui.chosen_priors(page) == {
        "u1": [0.3075, 0.05, "limb-darkening table: " + page.ld_source],
        "u2": [0.2743, 0.05, "limb-darkening table: " + page.ld_source],
    }
    page.archive_sets[0]["values"]["teff"] = (3000, 50)  # below the table
    ui.ask(page)
    qtbot.waitUntil(lambda: "no limb-darkening" in page.ld_note.text(), timeout=10000)
