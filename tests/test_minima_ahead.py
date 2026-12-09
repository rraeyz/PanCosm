"""OC-14: the next minima of a fitted ephemeris with their σ, and their observability by Planning's own code;
synthetic ephemerides with a known covariance."""

import numpy as np
import pytest
from astropy.coordinates import SkyCoord

from astrowb.planning.events import annotate, sigma
from astrowb.planning.visibility import Site, events, night
from astrowb.timeseries.minima_ahead import at_site, predicted, tangent

T0, P, Q = 2460000.3, 0.73, 2e-10
S_T0, S_P, S_Q = 2e-4, 3e-7, 1e-11
LINEAR_COV = [[S_T0**2, -0.5 * S_T0 * S_P], [-0.5 * S_T0 * S_P, S_P**2]]


def test_linear_times_and_sigma_are_planning_s_formula():
    start = T0 + 2000 * P - 0.1
    rows = predicted([T0, P], LINEAR_COV, start, start + 5)
    assert [r["kind"] for r in rows[:2]] == ["I", "II"]
    for r in rows:
        assert r["time"] == pytest.approx(T0 + r["epoch"] * P, abs=1e-9)
        want = sigma(r["epoch"], S_T0, S_P, LINEAR_COV[0][1]) * 1440
        assert r["sigma_min"] == pytest.approx(want, rel=1e-12)
    assert len(rows) == len(np.arange(np.ceil((start - T0) / P * 2), (start + 5 - T0) / P * 2 + 1e-9))


def test_quadratic_sigma_propagates_the_whole_covariance():
    rho = np.array([[1, 0.2, -0.3], [0.2, 1, 0.4], [-0.3, 0.4, 1]])
    sd = np.array([S_T0, S_P, S_Q])
    cov = rho * np.outer(sd, sd)
    for r in predicted([T0, P, Q], cov, T0 + 3000 * P, T0 + 3003 * P, secondary=False):
        e = r["epoch"]
        assert r["kind"] == "I" and r["time"] == pytest.approx(T0 + P * e + Q * e * e, abs=1e-9)
        var = (sd[0] ** 2 + (e * sd[1]) ** 2 + (e * e * sd[2]) ** 2 + 2 * e * cov[0, 1] + 2 * e * e * cov[0, 2]
               + 2 * e**3 * cov[1, 2])  # fmt: skip
        assert r["sigma_min"] == pytest.approx(np.sqrt(var) * 1440, rel=1e-9)


def test_tangent_of_a_quadratic():
    cov = np.diag([S_T0**2, S_P**2, S_Q**2])
    t0, p, st0, sp, c = tangent([T0, P, Q], cov, 1000.0)
    assert t0 == pytest.approx(T0 + 1000 * P + Q * 1e6, abs=1e-9) and p == pytest.approx(P + 2 * Q * 1000, rel=1e-15)
    assert st0**2 == pytest.approx(S_T0**2 + (1000 * S_P) ** 2 + (1e6 * S_Q) ** 2, rel=1e-12)
    assert sp**2 == pytest.approx(S_P**2 + (2000 * S_Q) ** 2, rel=1e-12)
    assert c == pytest.approx(1000 * S_P**2 + 2e9 * S_Q**2, rel=1e-12)


def test_at_site_is_planning_s_answer_night_by_night():
    site = Site("test", 39.9, 32.8, 900.0)
    coord = SkyCoord(45.0, 40.0, unit="deg")
    rows = at_site([T0, P], LINEAR_COV, coord, site, "2026-12-10", nights=3)
    want = []
    target = {"t0": T0, "period": P, "t0_err": S_T0, "period_err": S_P, "cov": LINEAR_COV[0][1]}
    for day in ("2026-12-10", "2026-12-11", "2026-12-12"):
        dusk, dawn = night(site, day)
        for e in events(T0, P, coord, site, dusk, dawn, None, True, 20.0):
            want.append(annotate({"kind": e.kind, "mid": e.mid.jd, "alt": e.alt_mid, "full": e.fully_observable},
                                 target))  # fmt: skip
    assert len(rows) == len(want) > 0 and any(r["observable"] for r in rows)
    for r, w in zip(rows, want, strict=True):
        assert r["kind"] == ("I" if w["kind"] == "primary" else "II")
        assert r["mid"] == pytest.approx(w["mid"], abs=1e-7) and r["alt"] == pytest.approx(w["alt"], abs=1e-3)
        assert r["observable"] == w["full"]
        assert r["sigma_min"] == pytest.approx(w["sigma_min"], rel=1e-9)
        assert r["epoch"] == w["epoch"] + (0.5 if r["kind"] == "II" else 0)
