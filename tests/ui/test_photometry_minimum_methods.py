"""PHO-26: the eclipse timing methods are a choice in the Timing stage, and Compare methods tables them."""

import numpy as np
import pytest

from astrowb.ui.photometry_minimum_methods import method_names
from astrowb.ui.photometry_page import PhotometryPage

T = 2461000.4


def _lc(n=240):
    t = np.linspace(T - 0.08, T + 0.08, n)
    y = 1 - 0.3 * np.exp(-0.5 * ((t - T) / 0.02) ** 2) + np.random.default_rng(1).normal(0, 0.003, n)
    return {"time": t.tolist(), "rel_flux": y.tolist(), "rel_flux_err": [0.003] * n, "time_scale": "BJD_TDB"}


def test_each_eclipse_method_is_sent_and_named(qtbot):
    page = PhotometryPage()
    qtbot.addWidget(page)
    sent = []
    page.minimum_requested.connect(lambda lc, params: sent.append(params["method"]))
    page.light_curve = _lc()
    assert page.kvw_method.currentData() == "kvw" and page.kvw_method.isEnabled()
    for i in range(page.kvw_method.count()):
        page.kvw_method.setCurrentIndex(i)
        assert page.kvw_method.itemData(i, 3)
        page._minimum()
        page.show_minimum({"time": T, "error": 0.001, "time_scale": "BJD_TDB", "method": sent[-1]})
        assert method_names()[sent[-1]] in page.result.text()
    assert sent == ["kvw", "mikulasek", "polynomial", "gaussian", "lorentzian", "bisector"]
    page.trapezoid.setChecked(True)
    assert not page.kvw_method.isEnabled()
    page._minimum()
    assert sent[-1] == "trapezoid"


def test_compare_methods_gives_a_row_per_method_within_errors(qtbot):
    from astrowb.photometry.compare_step import compare_minimum_methods_step

    page = PhotometryPage()
    qtbot.addWidget(page)
    got = []
    page.minimum_requested.connect(lambda lc, params: got.append(params))
    page.light_curve = _lc()
    page.compare_button.setEnabled(True)
    page.compare_button.click()
    assert got == [{"compare": True}]
    from astrowb.ui.photometry_minimum_methods import show_comparison

    c = compare_minimum_methods_step({"light_curve": page.light_curve}, {}, None)["comparison"]
    show_comparison(page, c)
    table = page.compare_table.table
    assert table.rowCount() == len(c["rows"]) == 6
    for r in c["rows"]:
        assert abs(r["time"] - T) < 3 * r["error"], r["method"]
    assert table.item(0, 1).text() == f"{c['rows'][0]['time']:.6f}"
    assert table.item(0, 3).text() == f"{c['rows'][0]['error']:.6f}"
    assert table.item(0, 4).text() == "+0.0"
    assert not page.use_compared.isEnabled()  # no row is chosen for the user


def test_a_method_that_fails_shows_its_message_in_its_row(qtbot, monkeypatch):
    from astrowb.photometry.compare_step import compare_minimum_methods_step
    from astrowb.timeseries import timing_methods
    from astrowb.ui.photometry_minimum_methods import show_comparison

    real = timing_methods.time_minimum
    why = "the eclipse's branches are not covered between 20 % and 80 % of its depth"

    def failing(t, y, err=None, method="kvw", **kw):
        if method == "bisector":
            raise ValueError(why)
        return real(t, y, err, method=method, **kw)

    monkeypatch.setattr(timing_methods, "time_minimum", failing)
    page = PhotometryPage()
    qtbot.addWidget(page)
    page.light_curve = _lc()
    show_comparison(page, compare_minimum_methods_step({"light_curve": page.light_curve}, {}, None)["comparison"])
    table = page.compare_table.table
    row = next(r for r in range(table.rowCount()) if table.item(r, 0).text() == method_names()["bisector"])
    assert table.item(row, 5).text() == why and table.item(row, 1).text() == ""
    table.setCurrentCell(row, 0)
    assert not page.use_compared.isEnabled()  # a failed method has no time to use


def test_use_this_time_goes_where_time_of_minimum_goes(qtbot, tmp_path, monkeypatch):
    from astrowb.photometry.compare_step import compare_minimum_methods_step
    from astrowb.settings import Settings
    from astrowb.ui import area_actions
    from astrowb.ui.main_window import MainWindow
    from astrowb.ui.photometry_minimum_methods import show_comparison

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    try:
        monkeypatch.setattr(area_actions.automatic, "on", lambda key, *a, **k: True)
        added = []
        monkeypatch.setattr(win.oc_page, "add_minimum", lambda *a, **k: added.append((a, k)) or True)
        page = win.photometry_page
        page.light_curve = _lc()
        c = compare_minimum_methods_step({"light_curve": page.light_curve}, {}, None)["comparison"]
        show_comparison(page, c)
        table = page.compare_table.table
        row = next(r for r in range(table.rowCount()) if table.item(r, 0).text() == method_names()["gaussian"])
        table.setCurrentCell(row, 0)
        assert page.use_compared.isEnabled()
        page.use_compared.click()
        chosen = next(r for r in c["rows"] if r["method"] == "gaussian")
        assert page.last_minima[0]["time"] == chosen["time"]
        assert added == [((chosen["time"], chosen["error"], "this work", "I"), {"time_scale": "BJD_TDB"})]
        assert f"{chosen['time']:.6f}" in page.result.text() and method_names()["gaussian"] in page.result.text()
    finally:
        win.engine.shutdown()


def test_compare_methods_refuses_a_curve_without_an_eclipse():
    from astrowb.photometry.compare_step import compare_minimum_methods_step

    flat = {"time": np.linspace(0, 1, 100).tolist(), "rel_flux": [1.0] * 100}
    with pytest.raises(ValueError):
        compare_minimum_methods_step({"light_curve": flat}, {}, None)
