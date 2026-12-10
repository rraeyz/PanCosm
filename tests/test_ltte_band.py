"""OC-6.5: the model's polynomial and light-time parts and the posterior's 1σ band, also beyond the last minimum."""

import numpy as np

from astrowb.timeseries import ltte

P, T0, Q = 0.4, 2450000.0, 3e-11
ORBIT = {"P3": 3000.0, "T3": T0 + 700, "e": 0.4, "omega": 120.0, "A": 0.008}
TRUTH = {"T0": T0, "P": P, "Q": Q} | {f"{k}_1": v for k, v in ORBIT.items()}


def _minima(seed=2, n=120, sigma=0.0004):
    rng = np.random.default_rng(seed)
    e = np.sort(rng.choice(np.arange(int(2.3 * ORBIT["P3"] / P)), n, replace=False)).astype(float)
    t = T0 + P * e + Q * e**2 + ORBIT["A"] * ltte.tau(T0 + P * e, *(ORBIT[k] for k in ("P3", "T3", "e", "omega")))
    return t + rng.normal(0, sigma, n), e, np.full(n, sigma)


def test_the_parts_sum_to_the_model_and_the_polynomial_is_the_parabola():
    grid = np.linspace(0, 20000, 300)
    model, poly, light = ltte.parts(TRUTH, grid, T0, P)
    assert np.allclose(model, poly + light)
    assert np.allclose(poly, Q * grid**2)
    assert np.ptp(light) > 0.01  # the orbit's full swing, 2 A (1 + e cos ω)-ish


def test_the_band_is_the_posteriors_1_sigma_range_and_widens_beyond_the_data():
    t, e, err = _minima()
    sw = np.sqrt(ORBIT["e"]) * np.array([np.cos(np.radians(ORBIT["omega"])), np.sin(np.radians(ORBIT["omega"]))])
    t_mid = float(np.median(t))
    f = ltte.fit(t, e, err, [ORBIT["P3"], (ORBIT["T3"] - t_mid) / ORBIT["P3"], *sw], order=2)
    post = ltte.posterior(t, e, err, f, steps=3000)
    assert all(isinstance(v, float) for v in post["samples"][0].values())  # JSON-serialisable rows
    inside = np.linspace(e.min(), e.max(), 200)
    future = np.linspace(e.max(), e.max() + 3 * 365.25 / P * 5, 200)[1:]  # 15 years on
    grid = np.concatenate([inside, future])
    low, high = ltte.band(post["samples"], grid, T0, P)
    rows = post["samples"][:: -(-len(post["samples"]) // 300)]
    models = np.array([ltte.parts(r, grid, T0, P)[0] for r in rows])
    assert np.allclose(low, np.percentile(models, 16, axis=0)) and np.allclose(high, np.percentile(models, 84, axis=0))
    median = np.median(models, axis=0)
    assert np.all((median >= low) & (median <= high))
    # coverage of the true curve is not asserted: in one realisation it scatters widely (seeds 0-7: 45-86 %)
    width = high - low
    assert np.median(width[200:]) > 2 * np.median(width[:200])
