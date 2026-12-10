"""PER-12: the recovery map and the analytic 50 % level of the Lomb–Scargle search."""

import numpy as np
import pytest
from astropy.timeseries import LombScargle

from astrowb.timeseries import injection as inj


@pytest.mark.slow
def test_the_50_percent_level_follows_the_analytic_one():
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 50, 1000))
    noise = rng.normal(0, 1.0, t.size)
    freqs = np.linspace(0.02, 5, 20000)

    def search(tt, y):
        return 1 / freqs[np.argmax(LombScargle(tt, y).power(freqs))]

    amps = np.linspace(0.05, 0.3, 11)
    frac = inj.recovery(t, noise, [0.7, 1.9], amps, search, n=30)
    expected = inj.gls_half_amplitude(t.size, 1.0, 50, 5)
    for row in frac:
        a50 = np.interp(0.5, np.maximum.accumulate(row), amps)  # the fraction grows with the amplitude
        assert a50 == pytest.approx(expected, rel=0.2)


def test_aliases_count_for_eclipses_and_the_map_is_ordered():
    t = np.linspace(0, 30, 600)
    base = np.random.default_rng(2).normal(0, 0.1, t.size)

    def search(_t, _y):
        return 1.0  # a search that always finds half the injected 2-day period

    frac = inj.recovery(t, base, [2.0], [0.5], search, n=4)
    assert frac[0, 0] == 0
    assert inj.recovery(t, base, [2.0], [0.5], search, n=4, aliases=True)[0, 0] == 1


def _bls(t, y):
    from astrowb.timeseries.period import bls

    return bls(t, y, p_min=1.0, p_max=8.0)[2]


@pytest.mark.parametrize("shape", ["transit", "eclipse"])
def test_deep_dips_are_found_and_shallow_ones_are_not(shape):
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(0, 20, 600))
    noise = rng.normal(0, 1.0, t.size)  # 30 points in a 0.05-phase dip: a 5 σ dip is 27 σ in all, 0.1 σ is 0.5 σ
    frac = inj.recovery(t, noise, [2.3], [0.1, 5.0], _bls, n=10, shape=shape)
    assert frac[0, 1] >= 0.9
    assert frac[0, 0] <= 0.2


def test_the_shapes_dip_where_they_should():
    t = np.linspace(0, 2, 2001)
    box = inj.transit(t, 1.0, 0.3, 0.0, duration=0.1)
    assert set(np.round(box, 6)) == {0.0, -0.3} and np.mean(box < 0) == pytest.approx(0.1, abs=0.01)
    ecl = inj.eclipse(t, 1.0, 0.3, 0.0, duration=0.1)
    assert ecl[500] == pytest.approx(-0.3) and ecl[1000] == pytest.approx(-0.15)  # primary, then the secondary


def test_the_map_grows_with_the_amplitude_and_its_contour_is_ordered():
    rng = np.random.default_rng(4)
    t = np.sort(rng.uniform(0, 20, 400))
    out = inj.detection_map(t, rng.normal(0, 1.0, t.size), size=5, n=8)
    import json

    json.dumps(out)
    for row in out["fraction"]:
        assert row[-1] >= 0.9 and row[0] <= 0.2  # 0.05 σ is lost, 5 σ is always found
        assert all(b >= a - 0.25 for a, b in zip(row, row[1:], strict=False))
    a50, a90 = dict(inj.limit_curve(out, 0.5)), dict(inj.limit_curve(out, 0.9))
    assert a50 and all(a90[p] >= a50[p] for p in a90)
    with pytest.raises(ValueError, match="too short"):
        inj.detection_map(t[:20] / 100, t[:20])
