"""PER-2: the Clean stage's history list; switching an entry off restores the earlier curve exactly."""

import numpy as np
from PySide6.QtCore import Qt

from astrowb.timeseries import fourier


def _curve():
    rng = np.random.default_rng(4)
    t = np.arange(0, 10, 0.01)
    y = 1 + 0.1 * t / 10 + 0.01 * np.sin(2 * np.pi * 10 * t) + rng.normal(0, 0.001, t.size)
    y[[50, 400, 777]] = 1.5  # outliers for the clip
    return t, y, np.full(t.size, 0.001)


def _switch(page, row, on):
    page.history_list.item(row).setCheckState(Qt.Checked if on else Qt.Unchecked)


def test_switching_clean_steps_off_restores_the_earlier_curve_exactly(qtbot):
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t, y, e = _curve()
    page.set_light_curve(t, y, "test", err=e)
    page.clip_button.click()
    page.highpass_button.click()
    gone = [page.time[10], page.time[20]]
    page.delete_points([10, 20])
    assert page.history_list.count() == 3 and len(page.left_out) == 2
    keep = fourier.sigma_clip(y, page.clip_sigma.value(), t, None)
    direct = ~np.isin(t, gone) & keep
    _switch(page, 1, False)  # the high-pass off
    assert np.array_equal(page.time, t[direct]) and np.array_equal(page.flux, y[direct])
    assert np.array_equal(page.err, e[direct]) and len(page.left_out) == 2
    for row in range(3):
        _switch(page, row, False)
    assert np.array_equal(page.time, t) and np.array_equal(page.flux, y) and np.array_equal(page.err, e)
    assert not page.left_out
    page.undo_stack.undo()  # the last switch comes back on
    assert page.history[2]["on"] and page.history_list.item(2).checkState() == Qt.Checked
    assert len(page.time) == len(t) - 2
    page.set_light_curve(t, y, "another")
    assert page.history == [] and page.history_list.count() == 0


def test_switching_a_step_off_and_on_gives_the_same_curve(qtbot):
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t, y, e = _curve()
    page.set_light_curve(t, y, "test", err=e)
    page.highpass_button.click()
    page.units_button.click()
    before = (list(page.time), list(page.flux), list(page.err))
    _switch(page, 0, False)
    assert page.magnitudes and not np.array_equal(page.flux, before[1])
    _switch(page, 0, True)
    assert (page.time, page.flux, page.err) == before
    page.undo_button.click()  # back to the loaded curve: the list empties
    assert np.array_equal(page.flux, y) and page.history_list.count() == 0 and not page.magnitudes
