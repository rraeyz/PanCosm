"""EXO-9: the depth against band when the nights are in different filters, and its tab in the Exoplanets window."""

import numpy as np
import pytest

from astrowb.exoplanets import multi_night as mn
from astrowb.occult.model import transit
from astrowb.settings import Settings

P, T0, A, B = 2.15, 2459000.5, 8.0, 0.3
START = {"t0": T0 + 0.002, "k": 0.11, "a_rs": 7.0, "b": 0.4}


def night(n_cycle, k, seed, sigma=0.0015):
    rng = np.random.default_rng(seed)
    tc = T0 + n_cycle * P
    t = np.linspace(tc - 0.12, tc + 0.12, 250)
    inc = np.degrees(np.arccos(B / A))
    f = transit(t - T0, P, 0.0, k, A, inc, "quadratic", (0.4, 0.2)) * (1 + 0.02 * (t - t.mean()))
    return t, f + rng.normal(0, sigma, t.size), np.full(t.size, sigma)


def test_different_depths_per_band_are_recovered_and_the_constant_line_rejected():
    ks = {"B": 0.125, "R": 0.11}
    bands = ["B", "R", "R"]
    nights = [night(c, ks[b], s) for c, b, s in zip((0, 7, 15), bands, (1, 2, 3), strict=True)]
    d = mn.depth_by_band(nights, bands, P, START)
    assert [r["band"] for r in d["bands"]] == ["B", "R"] and [r["nights"] for r in d["bands"]] == [1, 2]
    for r in d["bands"]:
        assert r["k"] == pytest.approx(ks[r["band"]], abs=3 * r["k_err"])
        assert r["depth"] == pytest.approx(r["k"] ** 2) and r["depth_err"] == pytest.approx(2 * r["k"] * r["k_err"])
    assert d["constant"]["dof"] == 1 and d["constant"]["p"] < 0.01


def test_the_same_depth_in_both_bands_fits_the_constant_line():
    bands = ["V", "I", "V"]
    nights = [night(c, 0.12, s) for c, s in zip((0, 7, 15), (4, 5, 6), strict=True)]
    assert mn.depth_by_band(nights, bands, P, START)["constant"]["p"] > 0.01


def test_one_band_is_not_offered():
    assert mn.depth_by_band([night(0, 0.12, 1), night(7, 0.12, 2)], ["V", "V"], P, START) is None


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_the_window_shows_the_depth_by_band_or_says_one_band(window):
    from astrowb.ui import exoplanets_ways

    window.open_area("exoplanets")
    page = window.exoplanets_page
    g = {"names": ["k_1"], "values": {"k_1": 0.12}, "errors": {}, "nights": 2, "velocities": 0}
    exoplanets_ways.show_global(page, {"global_fit": g | {"depth_by_band": None}})
    assert "one band" in page.result.text() and page.bands_plot.is_empty()
    d = {"bands": [{"band": "R", "nights": 2, "k": 0.11, "k_err": 0.001, "depth": 0.0121, "depth_err": 0.0002},
                   {"band": "B", "nights": 1, "k": 0.125, "k_err": 0.001, "depth": 0.0156, "depth_err": 0.00025}],
         "constant": {"depth": 0.0135, "depth_err": 0.00016, "chi2": 120.0, "dof": 1, "p": 1e-27}}  # fmt: skip
    exoplanets_ways.show_global(page, {"global_fit": g | {"depth_by_band": d}})
    t = page.bands_table.table
    assert t.rowCount() == 2 and t.item(0, 0).text() == "B" and t.item(1, 0).text() == "R"  # blue to red
    panel = page.bands_plot.figure.panels[0]
    assert [s.kind for s in panel.series] == ["errorbars", "hline"] and list(panel.series[0].y) == [15.6, 12.1]
    assert "120.00/1" in page.bands_label.text()


def test_the_global_fit_step_gives_the_depth_by_band_from_the_files_filters():
    import json

    from astrowb import api

    ks = {"B": 0.125, "R": 0.11}
    lcs = []
    for c, b, s in ((0, "B", 1), (7, "R", 2), (15, "R", 3)):
        t, f, e = night(c, ks[b], s)
        lcs.append({"time": t.tolist(), "rel_flux": f.tolist(), "rel_flux_err": e.tolist(), "filter": b})
    g = api.run("exoplanets.global_fit", light_curves=lcs, period=P, tc=T0, k=0.11, a_rs=8.0, b=0.3)["global_fit"]
    d = json.loads(json.dumps(g["depth_by_band"]))  # the project log stores it as JSON
    assert [r["band"] for r in d["bands"]] == ["B", "R"] and d["constant"]["p"] < 0.01
