"""EXO-W accept, on synthetic data: the three ways in of the Exoplanets window's empty state. One transit: a light-curve
file opened -> the planet's name typed -> the archive's starts and priors -> the fit -> the results, counting clicks
(the archive is answered in the test, never by the network). Ephemeris: two nights fitted one after the other give
the linear ephemeris. Global fit: two nights and a velocity table give one planet with K."""

import numpy as np
import pytest

from astrowb.exoplanets.rv import Planet
from astrowb.exoplanets.rv import model as rv_model
from astrowb.occult.model import transit
from astrowb.photometry import lcfile
from astrowb.services import exoplanet_archive

P, TC, K, A, B, KV = 1.42, 2459500.6123, 0.145, 6.3, 0.5, 0.12  # KV in km/s
CLICKS = ("click ", "choose ", "menu ")
ARCHIVE = {"pscomppars": [{"pl_name": "Synth-1 b", "pl_orbper": P, "pl_orbpererr1": 2e-6, "pl_orbpererr2": -2e-6,
                           "pl_tranmid": TC - 1000 * P, "pl_tranmiderr1": 3e-4, "pl_tranmiderr2": -3e-4,
                           "pl_ratror": 0.14, "pl_ratdor": A, "pl_ratdorerr1": 0.1, "pl_ratdorerr2": -0.1,
                           "pl_imppar": B}], "ps": []}  # fmt: skip


def _night(folder, n, seed=3):
    rng = np.random.default_rng(seed + n)
    tc = TC + n * P
    t = np.linspace(tc - 0.12, tc + 0.12, 265)
    f = transit(t - TC, P, 0.0, K, A, np.degrees(np.arccos(B / A)), "quadratic", (0.4, 0.2))
    lc = {"time": t.tolist(), "rel_flux": (f + rng.normal(0, 0.0015, t.size)).tolist(),
          "rel_flux_err": [0.0015] * t.size, "time_scale": "BJD_TDB"}  # fmt: skip
    path = folder / f"night{n}.lc.ecsv"
    lcfile.write(lc, path)
    return path


def _open(walk):
    h = walk("en")
    h.area("exoplanets")
    assert h.page.ways.isVisible() and not h.page.plot_widget.isVisible()
    return h, h.page


def test_one_transit_named_and_fitted_in_three_clicks(walk, tmp_path, monkeypatch):
    real = exoplanet_archive.parameter_sets
    monkeypatch.setattr(exoplanet_archive, "parameter_sets",
                        lambda name, *_: real(name, lambda table, planet: ARCHIVE[table]))  # fmt: skip
    h, page = _open(walk)
    h.answer(_night(tmp_path, 0))
    h.click("one_transit")  # 1
    assert not page.ways.isVisible() and page.table.table.rowCount() == 1
    h.type("planet_name", "Synth-1 b")  # typed (Enter asks the archive too)
    h.click("archive_button")  # 2
    h.wait(lambda: page.set_choice.count() > 0)
    assert page.period.value() == pytest.approx(P) and "NASA Exoplanet Archive" in page.archive_note.text()
    h.click("fit_button")  # 3
    h.wait(lambda: 0 in page.fits)
    h.check()
    fit = page.fits[0]
    assert fit["values"]["tc"] == pytest.approx(TC, abs=4 * fit["errors"]["tc"] + 1e-4)
    assert fit["values"]["k"] == pytest.approx(K, abs=0.02)
    assert page.values.table.rowCount() > 8 and h.window.rail.states["results"] == "done"
    assert sum(t[0].startswith(CLICKS) for t in h.timings) == 3, h.timings


def test_ephemeris_fits_every_night_and_gives_the_period(walk, tmp_path):
    h, page = _open(walk)
    page.period.setValue(P)
    h.answer(_night(tmp_path, 0), _night(tmp_path, 7))
    h.click("ephemeris_way")
    h.wait(lambda: len(page.fits) == 2 and not page.queue)
    h.check()
    assert "P = 1.42" in page.midtimes_summary.text()


def test_global_fit_of_two_nights_and_velocities(walk, tmp_path):
    rng = np.random.default_rng(5)
    t = np.sort(TC + rng.uniform(-10, 10, 20))
    v = rv_model(t, [Planet(P, TC, 0.0, 0.0, KV)], np.zeros(t.size, int), [3.0]) + rng.normal(0, 0.01, t.size)
    rv = tmp_path / "rv.csv"
    rv.write_text("time,rv,rv_err\n" + "".join(f"{a:.6f},{b:.5f},0.01\n" for a, b in zip(t, v, strict=True)))
    h, page = _open(walk)
    h.answer(_night(tmp_path, 0), _night(tmp_path, 5))
    h.answer(rv)
    h.click("global_way")
    page.period.setValue(P)
    h.click("global_button")
    h.wait(lambda: page.values.table.rowCount() > 0)
    h.check()
    rows = {page.values.table.item(r, 0).text(): r for r in range(page.values.table.rowCount())}
    value = float(page.values.table.item(rows["K_1"], 1).text())
    error = float(page.values.table.item(rows["K_1"], 2).text())
    assert value == pytest.approx(KV, abs=4 * error) and "2 transit nights, 20 radial velocities" in page.result.text()
