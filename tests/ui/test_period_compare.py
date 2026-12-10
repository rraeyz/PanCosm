"""PER-3: the chooser lists every method of the period step, and Compare methods tables them all."""

import numpy as np

from astrowb import api  # noqa: F401  (registers the steps)
from astrowb.engine import steps
from astrowb.ui import period_compare
from astrowb.ui.period_page import PeriodPage

P = 0.7134


class _Main:
    """run_step_for done at once on this thread (the window runs it as a task)."""

    def run_step_for(self, area, step_id, inputs, params, on_done=None, on_fail=None):
        from astrowb.api import run

        try:
            on_done(dict(run(step_id, **inputs, **params)))
        except ValueError as e:
            on_fail(str(e))


def _page(qtbot):
    rng = np.random.default_rng(3)
    nights = np.repeat(np.arange(30.0), 8) + np.tile(np.linspace(0, 0.3, 8), 30)  # 7 h a night, 30 nights
    t = 2460000 + nights + rng.uniform(0, 0.01, nights.size)
    y = 1 + 0.05 * np.sin(2 * np.pi * t / P) + rng.normal(0, 0.005, t.size)
    page = PeriodPage()
    qtbot.addWidget(page)
    page.set_light_curve(t, y, "synthetic")
    page.p_min.setValue(0.2)
    page.p_max.setValue(5.0)
    return page


def _methods(page):
    return [page.method.itemData(i) for i in range(page.method.count())]


def test_every_method_gets_a_row_and_the_sinusoid_methods_agree(qtbot):
    page = _page(qtbot)
    choices = next(p for p in steps.get("timeseries.period").params if p.name == "method").choices
    assert _methods(page) == list(choices)
    assert all(page.method.itemData(i, 3) for i in range(page.method.count()))  # a tooltip each
    assert page.compare_button.isEnabled()
    period_compare.compare(_Main(), page)
    table = page.compared.table
    assert table.rowCount() == len(choices) - 1  # multiband only for a light curve with two bands or more
    found = {page.compared.key(r): float(table.item(r, 1).text()) for r in range(table.rowCount())}
    assert set(found) == set(choices) - {"multiband"}
    for m in ("lomb-scargle", "gls", "anova", "aovmh"):
        assert abs(found[m] / P - 1) < 0.01, m


def test_a_failing_method_shows_its_message_in_its_row(qtbot, monkeypatch):
    from astrowb.timeseries import methods

    def broken(*a, **k):
        raise ValueError("too few points in a phase bin")

    monkeypatch.setattr(methods, "string_length", broken)
    page = _page(qtbot)
    period_compare.compare(_Main(), page)
    table = page.compared.table
    rows = {table.item(r, 0).text(): r for r in range(table.rowCount())}
    r = rows[page.method.itemText(page.method.findData("string_length"))]
    assert "too few points in a phase bin" in table.item(r, 4).text() and table.item(r, 1).text() == ""
    assert page.compared.key(r) is None
    period_compare.fold_at(page, r)  # a row without a period: nothing happens
    assert page.best is None


def test_double_click_folds_at_that_rows_period(qtbot):
    page = _page(qtbot)
    period_compare.compare(_Main(), page)
    table = page.compared.table
    r = next(r for r in range(table.rowCount()) if page.compared.key(r) == "pdm")
    table.cellDoubleClicked.emit(r, 1)
    assert page.method.currentData() == "pdm"
    assert page.best == page.compare_runs["pdm"]["best"]
    assert f"{page.best:.6f}" == table.item(r, 1).text()
