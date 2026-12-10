"""OC-3: the step timeseries.eclipse_times and the Light curves window's Eclipse times tab."""

import numpy as np
import pytest

from astrowb.engine.steps import get
from astrowb.settings import Settings

P, T0, SIGMA = 1.3, 2459000.3, 0.03


def eb(t):
    """A detached binary: Gaussian primary (30 %) and secondary (10 %) dips."""
    out = np.ones_like(t)
    for shift, depth in ((0.0, 0.3), (0.5, 0.1)):
        mid = T0 + (np.round((t - T0) / P - shift) + shift) * P
        out -= depth * np.exp(-0.5 * ((t - mid) / SIGMA) ** 2)
    return out


def run(t, y, **params):
    s = get("timeseries.eclipse_times")
    return s.func({"time": list(t), "flux": list(y)}, {**s.defaults, "t0": T0, "period": P, **params}, _Ctx())


class _Ctx:
    def progress(self, *_):
        pass


def dense():
    t = np.arange(T0 - 0.2, T0 + 19.6 * P, 2 / 1440)  # 20 primaries, cycles 0 … 19
    return t, eb(t) + np.random.default_rng(1).normal(0, 0.002, t.size)


def test_dense_light_curve_every_primary_within_three_sigma():
    t, y = dense()
    out = run(t, y)["eclipses"]
    assert out["mode"] == "dense" and out["dropped"] == 0
    prim = [
        (c, tm, e) for c, tm, e, k in zip(out["cycle"], out["time"], out["error"], out["kind"], strict=True) if k == "I"
    ]
    assert [c for c, *_ in prim] == list(range(20))
    c, tm, e = np.array(prim).T
    off = tm - (T0 + c * P)
    common = off.mean()  # the template is the star's own fold: its zero point is shared by every time
    assert abs(common) < np.median(e) and np.all(np.abs(off - common) < 3 * e)  # checked on seeds 1 … 8
    assert all(c % 1 == 0.5 for c, k in zip(out["cycle"], out["kind"], strict=True) if k == "II")


def test_odd_even_and_magnitudes():
    t, y = dense()
    out = run(t, -2.5 * np.log10(y) + 11, odd_even=True, magnitudes=True)["eclipses"]
    assert 18 <= len(out["time"]) <= 20  # 20 primaries and 20 secondaries, two cycles to a point


def test_sparse_survey_uses_sparse_mode_on_auto():
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(T0, T0 + 8 * 365, 1200))
    out = run(t, eb(t) + rng.normal(0, 0.01, t.size))["eclipses"]
    assert out["mode"] == "sparse" and len(out["time"]) >= 30


def test_no_eclipse_says_so():
    t = np.arange(T0, T0 + 5, 2 / 1440)
    with pytest.raises(ValueError, match="no eclipse could be timed"):
        run(t, np.ones_like(t))


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_the_tab_fills_the_table_and_sends_to_oc(window, qtbot):
    t, y = dense()
    window.open_area("timeseries")
    lc = window.lightcurve_page
    lc.period_page.set_light_curve(t, y, "test")
    lc.period_page.best = P
    tab = lc.eclipse_times_tab
    lc.setCurrentWidget(tab)
    assert abs(float(tab.period.text()) - P) < 1e-9 and tab.t0.text()  # prefilled from the period search
    tab.t0.setText(repr(T0))
    tab.run_button.click()
    qtbot.waitUntil(lambda: tab.result is not None, timeout=60000)
    n = len(tab.result["time"])
    assert n >= 38 and tab.table.table.rowCount() == n and tab.send_button.isEnabled()
    tab.send_button.click()
    assert window.oc_page.text.toPlainText().count("this work (template)") == n
    assert window.area_windows["oc"].isVisible()
