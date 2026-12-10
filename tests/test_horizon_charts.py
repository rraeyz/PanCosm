"""PLN-1: the site's horizon profile in the Plan window's charts and in what counts as observable."""

import matplotlib

matplotlib.use("Agg")
import numpy as np
from matplotlib.figure import Figure

from astrowb.engine.steps import execute
from astrowb.ui.plan_figures import night_figure
from astrowb.ui.plan_more import draw_sky

WALL = [(0.0, 0.0), (89.9, 0.0), (90.0, 30.0), (180.0, 30.0), (180.1, 0.0)]  # 30° from azimuth 90 to 180


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _night(horizon):
    site = {"name": "Test", "lat": 36.8, "lon": 30.3, "height": 2500.0, "horizon": horizon}
    targets = [{"name": "Star E", "ra": 60.0, "dec": 0.0}]  # rises in the east, crosses the meridian at night
    return execute("planning.night", {"site": site, "date": "2026-11-13", "targets": targets},
                   {"min_alt": 0.0, "step_min": 10.0}, Ctx())["night"]  # fmt: skip


def _hours(n):
    jd = np.asarray(n["jd"])
    return (jd - (np.floor(jd[0] + 0.5) - 0.5)) * 24


def test_behind_the_wall_then_observable():
    t = _night(WALL)["targets"][0]
    az, alt, floor = (np.asarray(t[k]) for k in ("az", "alt", "limit"))
    behind = (az > 91) & (az < 179) & (alt > 0) & (alt < 30)
    after = (az > 181) & (alt > 1)
    assert behind.any() and np.all(alt[behind] < floor[behind])  # up, but behind the wall: not observable
    assert after.any() and np.all(alt[after] >= floor[after])  # past the wall: observable


def test_the_altitude_chart_draws_the_horizon_per_target():
    n = _night(WALL)
    t = n["targets"][0]
    (panel,) = night_figure(n, _hours(n), 3.0, 0.0).panels
    dashed = [s for s in panel.series if s.kind == "line" and s.dash == "dash" and s.name.startswith("Star E")]
    assert len(dashed) == 1
    az = np.asarray(t["az"])
    want = np.where((az >= 90) & (az <= 180), 30.0, 0.0)
    inside = (np.abs(az - 90) > 0.2) & (np.abs(az - 180) > 0.2)  # away from the wall's edges
    assert np.allclose(dashed[0].y[inside], want[inside])


def test_without_a_profile_the_charts_are_as_before():
    n = _night([])
    (panel,) = night_figure(n, _hours(n), 3.0, 0.0).panels
    assert not any(s.name.startswith("Star E") and s.dash == "dash" for s in panel.series)
    walled = night_figure(_night(WALL), _hours(n), 3.0, 0.0).panels[0]
    assert len(walled.series) == len(panel.series) + 1  # only the horizon line is new
    ax = draw_sky(Figure(), n, _hours(n), 10)
    assert not ax.collections and "Horizon" not in [t.get_text() for t in ax.get_legend().get_texts()]


def test_the_sky_chart_fills_the_horizon():
    n = _night(WALL)
    ax = draw_sky(Figure(), n, _hours(n), 10)
    assert len(ax.collections) == 1 and "Horizon" in [t.get_text() for t in ax.get_legend().get_texts()]
