"""OC-14: "Next minima at my site" in the Fit and report stage; synthetic minima, a fixed site and date."""

import pytest

from astrowb.ui import automatic, oc_minima_ahead
from astrowb.ui.oc_minima_ahead import add_minima_ahead, forecast
from astrowb.ui.oc_page import OCPage
from astrowb.ui.oc_to_planning import add_button

T0, P = 2460000.3, 0.73


@pytest.fixture
def page(qtbot, tmp_path, monkeypatch):
    from astrowb.core import profiles
    from astrowb.settings import Settings

    settings = Settings(tmp_path)
    monkeypatch.setattr(automatic, "_SETTINGS", [settings])
    monkeypatch.setattr(oc_minima_ahead, "NIGHTS", 2)
    p = OCPage()
    qtbot.addWidget(p)
    add_button(p)
    add_minima_ahead(p)
    p.text.setPlainText("\n".join(f"{T0 + P * k:.6f} 0.0002 I" for k in range(0, 2000, 100)))
    p.period.setText(repr(P))
    p.t0.setText(repr(T0))
    p.star.setText("Test Star")
    return p, settings, profiles


def test_says_what_is_missing_then_lists_the_observable_minima(page, qtbot):
    p, settings, profiles = page
    assert not p.minima_ahead_button.isEnabled()
    p.run_fit()
    assert p.minima_ahead_button.isEnabled()
    assert forecast(p, "2026-12-10") is None and "Look up" in p.minima_ahead_line.text()
    p.star_coords = ("Test Star", 45.0, 40.0)
    assert forecast(p, "2026-12-10") is None and "site" in p.minima_ahead_line.text()
    profiles.update(settings, "site", name="Test site", lat=39.9, lon=32.8, height=900.0)
    forecast(p, "2026-12-10").join(120)
    qtbot.waitUntil(lambda: "observable" in p.minima_ahead_line.text(), timeout=5000)
    text = p.minima_ahead_line.text()
    assert "Next 2 nights at Test site" in text and "UTC" in text and "± " in text


def test_lines_cap_the_list():
    rows = [{"mid": 2461385.4 + k, "kind": "I", "sigma_min": 0.31, "alt": 40.0, "observable": k % 2 == 0}
            for k in range(30)]  # fmt: skip
    text = oc_minima_ahead.lines(rows, "", 30)
    assert "15 observable minima (30 in the dark)" in text and "… and 3 more" in text
    assert "2026-12-10" in text and "± 0.3 min" in text


def test_the_table_keeps_the_observable_minima_above_planning_s_limit(page, qtbot):
    from astropy.coordinates import SkyCoord

    from astrowb.planning.visibility import Site
    from astrowb.timeseries.minima_ahead import at_site
    from astrowb.ui.oc_to_planning import ephemeris_of_fit

    p, settings, profiles = page
    p.run_fit()
    p.star_coords = ("Test Star", 45.0, 40.0)
    profiles.update(settings, "site", name="Test site", lat=39.9, lon=32.8, height=900.0, horizon=30.0)
    forecast(p, "2026-12-10").join(120)
    qtbot.waitUntil(lambda: "observable" in p.minima_ahead_line.text(), timeout=5000)
    every = at_site(*ephemeris_of_fit(p.fit_result), SkyCoord(45.0, 40.0, unit="deg"),
                    Site("Test site", 39.9, 32.8, 900.0), "2026-12-10", 2, 30.0)  # fmt: skip
    kept = [r for r in every if r["observable"]]
    assert kept and len(kept) < len(every)  # the case has minima both kept and dropped
    t = p.minima_ahead_table.table
    assert not p.minima_ahead_table.isHidden() and t.rowCount() == len(kept)
    assert all(float(t.item(r, 4).text()) >= 30.0 for r in range(t.rowCount()))
    assert t.horizontalHeaderItem(2).text() == "Time (not stated)" and t.horizontalHeaderItem(3).text() == "UTC"
    profiles.update(settings, "site", horizon=85.0)  # nothing climbs that high: every minimum is dropped
    forecast(p, "2026-12-10").join(120)
    qtbot.waitUntil(lambda: "0 observable" in p.minima_ahead_line.text(), timeout=5000)
    assert p.minima_ahead_table.isHidden() and t.rowCount() == 0


def test_send_adds_the_star_to_planning_with_the_fitted_ephemeris(page, qtbot):
    from astrowb.ui.plan_page import PlanPage

    p, settings, _profiles = page
    plan = PlanPage(settings)
    qtbot.addWidget(plan)
    p.planning_requested.connect(lambda t: plan.add_target({"ra": 45.0, "dec": 40.0} | t))
    p.run_fit()
    p.to_planning.click()
    (target,) = plan.targets()
    assert target["name"] == "Test Star" and target["period"] == pytest.approx(P, rel=1e-9)
    assert (target["t0"] - T0) / P == pytest.approx(round((target["t0"] - T0) / P), abs=1e-6)
