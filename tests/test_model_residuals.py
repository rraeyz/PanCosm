"""MOD-12 item 7: residual diagnostics on synthetic residuals."""

import json

import numpy as np

from astrowb.models.residuals_check import diagnose


def test_white_noise_shows_no_pattern():
    rng = np.random.default_rng(3)
    phase = rng.uniform(-0.25, 0.75, 2000)
    out = diagnose(phase, rng.normal(0, 0.01, 2000), np.full(2000, 0.01), time=np.arange(2000.0))
    assert out["patterns"] == [] and abs(out["dw"] - 2) < 0.2 and out["p"] > 0.01
    assert out["normality"] == "shapiro" and abs(out["chi2r"] - 1) < 0.1
    json.dumps(out)


def test_a_bump_is_flagged_by_its_phase_and_sign():
    rng = np.random.default_rng(4)
    phase = rng.uniform(0, 1, 3000)
    r = rng.normal(0, 0.01, 3000) + 0.01 * np.exp(-0.5 * ((phase - 0.35) / 0.03) ** 2)
    out = diagnose(phase, r)
    assert len(out["patterns"]) == 1 and out["chi2r"] is None
    start, end, mean = out["patterns"][0]
    assert start <= 0.35 <= end and mean > 0


def test_red_noise_is_autocorrelated():
    rng = np.random.default_rng(5)
    r = np.zeros(3000)
    for i in range(1, 3000):
        r[i] = 0.8 * r[i - 1] + rng.normal(0, 0.01)
    t = np.arange(3000.0)
    out = diagnose((t / 97.3) % 1, r, time=t)
    assert out["acf"][0] > 0.6 and out["dw"] < 1
    big = diagnose(rng.uniform(0, 1, 6000), rng.normal(0, 1, 6000))
    assert big["normality"] == "normaltest"
