"""PER-5 on the Fold stage: the period slider and keys, colour by cycle, T0 choices and "P or 2P?"."""

import numpy as np
from PySide6.QtCore import Qt

P, T_MIN = 0.3512, 2460000.1234  # the orbital period and a time of primary minimum


def _w_uma(seed=1, nights=30, per_night=60):
    """A W UMa-like curve with unequal minima (0.88 at the primary, 0.92 at the secondary), observed 0.3–0.6 of
    each night."""
    rng = np.random.default_rng(seed)
    t = np.sort(T_MIN - 7.3 + np.repeat(np.arange(nights), per_night) + rng.uniform(0.3, 0.6, nights * per_night))
    phase = (t - T_MIN) / P
    y = 1 - 0.1 * np.cos(4 * np.pi * phase) - 0.02 * np.cos(2 * np.pi * phase) + rng.normal(0, 0.004, t.size)
    return t, y


def _page(qtbot, best=P):
    from astrowb.ui.lightcurve_fold import fold_stage
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    stage = fold_stage(page)
    qtbot.addWidget(stage)
    t, y = _w_uma()
    page.set_light_curve(t.tolist(), y.tolist(), "W UMa")
    page.show_result({"best": best, "periods": np.geomspace(0.1, 2, 200).tolist(), "power": [0.1] * 200})
    return page, stage


def _data(page):
    return next(s for s in page.plot.figure.panels[1].series if s.name == page._data_name())


def test_the_slider_steps_one_resolution_element_and_keys_double_halve_and_triple(qtbot):
    from PySide6.QtTest import QTest

    page, _ = _page(qtbot)
    step = P**2 / np.ptp(page.time)
    page.period_slider.setValue(1)
    assert np.isclose(page.best - P, step, rtol=1e-9)
    page.period_slider.setValue(-3)
    assert np.isclose(page.best - P, -3 * step, rtol=1e-9)
    page.fold_times(P / page.best)  # back to P: the slider recentres on it
    assert page.period_slider.value() == 0 and page.period_slider.anchor == page.best
    QTest.keyClick(page.plot, Qt.Key_Right)
    assert np.isclose(page.best - P, step, rtol=1e-6)
    QTest.keyClick(page.plot, Qt.Key_Left, Qt.ShiftModifier)  # a tenth back
    assert np.isclose(page.best - P, step - (P + step) ** 2 / np.ptp(page.time) / 10, rtol=1e-6)  # at the new P
    p = page.best
    for key, factor in ((Qt.Key_2, 2), (Qt.Key_H, 0.5), (Qt.Key_3, 3)):
        QTest.keyClick(page.plot, key)
        assert np.isclose(page.best, p * factor)
        p = page.best


def test_dragging_folds_a_subsample_and_letting_go_all_points(qtbot, monkeypatch):
    from astrowb.ui import fold_controls

    page, _ = _page(qtbot)
    monkeypatch.setattr(fold_controls, "DRAG_POINTS", 500)
    page.period_slider.setSliderDown(True)
    page.period_slider.setValue(2)
    assert len(_data(page).x) <= 500 and np.all(np.diff(_data(page).ids) == np.ceil(len(page.time) / 500))
    page.period_slider.setSliderDown(False)
    page.period_slider.sliderReleased.emit()
    assert len(_data(page).x) == len(page.time)


def test_colour_by_cycle_gives_each_point_its_cycle_number(qtbot):
    page, stage = _page(qtbot)
    assert _data(page).values is None
    from astrowb.ui.kit.fields import ChoiceField

    colour = next(c for c in stage.findChildren(ChoiceField) if c.findData("cycle") >= 0)
    colour.setValue("cycle")
    values = _data(page).values
    t = np.asarray(page.time)
    assert len(values) == len(t) and np.array_equal(values, np.floor((t - page._t0()) / page.best))
    assert page.plot.figure.panels[1].colourbar == "Cycle"


def test_t0_from_the_minimum_falls_on_the_true_primary(qtbot):
    from astrowb.ui.kit.fields import ChoiceField

    page, stage = _page(qtbot)
    t0 = next(c for c in stage.findChildren(ChoiceField) if c.findData("min") >= 0)
    t0.setValue("min")
    off = ((page._t0() - T_MIN) / P + 0.5) % 1.0 - 0.5
    assert abs(off) < 0.01
    t0.setValue("max")
    off = ((page._t0() - T_MIN) / P) % 0.5  # either maximum, a quarter from the minima
    assert abs(off - 0.25) < 0.03
    t0.setValue("point")
    assert page.fold_t0 is None


def test_p_or_2p_finds_the_orbital_period_from_half_of_it(qtbot):
    from PySide6.QtWidgets import QPushButton

    page, stage = _page(qtbot, best=P / 2)
    buttons = {b.text(): b for b in stage.findChildren(QPushButton)}
    assert not buttons["Use 2P"].isEnabled()
    buttons["P or 2P?"].click()
    assert "orbital period is 2P" in page.result.text() and "σ" in page.result.text()
    buttons["Use 2P"].click()
    assert np.isclose(page.best, P) and not buttons["Use 2P"].isEnabled()
