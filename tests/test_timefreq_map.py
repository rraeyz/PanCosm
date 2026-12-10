"""PER-9: the sliding GLS, the step timeseries.timefreq and the Light curves window's Time–frequency tab."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from astrowb.engine.steps import get
from astrowb.timeseries import timefreq as tf


class _Ctx:
    def progress(self, *_):
        pass


def switch(seed=1):
    """1.0 c/d before day 100, 1.3 c/d after, 200 days of nightly-ish random sampling."""
    rng = np.random.default_rng(seed)
    t = np.sort(rng.uniform(0, 200, 3000))
    y = np.where(t < 100, np.sin(2 * np.pi * t), np.sin(2 * np.pi * 1.3 * t)) + rng.normal(0, 0.3, t.size)
    return t, y


def run(t, y, **params):
    s = get("timeseries.timefreq")
    return s.func({"time": list(t), "flux": list(y)}, {**s.defaults, **params}, _Ctx())["timefreq"]


def test_sliding_gls_traces_a_frequency_switch():
    t, y = switch()
    freqs = np.linspace(0.8, 1.5, 141)
    step = freqs[1] - freqs[0]
    centres, power = tf.sliding_gls(t, y, None, freqs, window=20.0, step=5.0)
    f = tf.ridge(freqs, power)
    before, after = centres + 10 < 100, centres - 10 > 100  # windows wholly on one side of the switch
    assert before.sum() >= 5 and after.sum() >= 5
    assert np.all(np.abs(f[before] - 1.0) <= step) and np.all(np.abs(f[after] - 1.3) <= step)


def test_windows_with_too_few_points_are_nan():
    t, y = switch()
    keep = (t < 60) | (t > 140)  # an 80-day gap
    centres, power = tf.sliding_gls(t[keep], y[keep], None, np.linspace(0.8, 1.5, 50), 20.0, 5.0, min_points=10)
    tk = t[keep]
    few = np.array([np.sum(np.abs(tk - c) <= 10) < 10 for c in centres])
    assert few.sum() >= 10 and np.isnan(power[:, few]).all()
    assert np.isfinite(power[:, ~few]).all()
    with pytest.raises(ValueError, match="must be above 0"):
        tf.sliding_gls(t, y, None, [1.0], 0.0, 5.0)


@pytest.mark.parametrize("method", ["wwz", "sliding_gls"])
def test_the_step_is_json_and_finds_the_frequency(method):
    t, y = switch()
    keep = (t < 60) | (t > 140)
    out = run(t[keep], y[keep], method=method, f_min=0.8, f_max=1.5, n_freq=71, n_times=40, window=20.0, c=0.002)
    json.dumps(out, allow_nan=False)
    grid = np.asarray(out["map"], float)
    assert grid.shape == (71, len(out["times"])) and np.isnan(grid).all(axis=0).any()  # the gap is empty
    ridge = np.asarray(out["ridge"], float)
    times = np.asarray(out["times"])
    assert np.nanmedian(ridge[times < 40]) == pytest.approx(1.0, abs=0.02)
    assert np.nanmedian(ridge[times > 160]) == pytest.approx(1.3, abs=0.02)
    assert out["notes"] and "left empty" in out["notes"][0]
    with pytest.raises(ValueError, match="must rise from above 0"):
        run(t, y, f_min=2.0, f_max=1.0)


def test_the_tab_draws_two_panels_with_the_map_and_the_ridge(qtbot):
    import pyqtgraph as pg

    from astrowb.ui.timefreq_tab import TimeFreqTab

    t, y = switch()
    page = SimpleNamespace(time=list(t), flux=list(y), magnitudes=False)
    tab = TimeFreqTab(page)
    qtbot.addWidget(tab)
    tab.show()
    qtbot.wait(20)  # the toolbar's tab order is set once shown (kit/focus)
    asked = []
    tab.run_requested.connect(lambda inputs, params: asked.append(params))
    tab.method.setCurrentIndex(1)
    tab.run_button.click()
    assert asked[0]["method"] == "sliding_gls"
    tab.show_result({"timefreq": run(t, y, method="sliding_gls", f_min=0.8, f_max=1.5, n_freq=50, n_times=30)})
    plot = tab.plot
    assert len(plot.plots) == 2 and len(plot.colourbars) == 1
    kinds = {e["spec"].kind: e for e in plot.items}
    assert isinstance(kinds["image"]["item"], pg.ImageItem) and "line" in kinds
    assert kinds["image"]["vb"] is plot.plots[1].vb and plot.plots[1].getViewBox().linkedView(0) is plot.plots[0].vb
