"""PER-10: Fourier parameters with honest errors, rise time, skewness."""

import numpy as np
import pytest

from astrowb.timeseries import shape


def series(phase, a, phi):
    return 12.0 + sum(ak * np.sin(2 * np.pi * k * phase + pk) for k, (ak, pk) in enumerate(zip(a, phi, strict=True), 1))


A, PHI = [0.3, 0.15, 0.1, 0.05], [0.4, 2.0, 4.1, 1.0]


def test_the_parameters_and_their_errors():
    inside = {"R21": 0, "phi31": 0}
    for seed in range(200):
        rng = np.random.default_rng(seed)
        ph = rng.uniform(0, 1, 300)
        d = shape.decompose(ph, series(ph, A, PHI) + rng.normal(0, 0.02, ph.size), max_order=8)
        r21, e21 = d["R"][2]
        p31, e31 = d["phi_k1"][3]
        inside["R21"] += abs(r21 - 0.5) < e21
        truth31 = (4.1 - 3 * 0.4) % (2 * np.pi)
        inside["phi31"] += abs((p31 - truth31 + np.pi) % (2 * np.pi) - np.pi) < e31
    assert d["order"] >= 4
    assert all(0.6 <= v / 200 <= 0.76 for v in inside.values()), inside


def test_rise_time_and_skewness():
    ph = np.linspace(0, 1, 500, endpoint=False)
    # a sawtooth-like RRab: fast rise; in magnitudes the brightening is the fall of the value
    saw = sum(-((-1) ** k) / k * np.sin(2 * np.pi * k * ph) for k in range(1, 9)) * 0.2
    d = shape.decompose(ph, 12.0 + saw, order=8)
    assert shape.rise_time(d) < 0.25
    # a brief brightening (magnitudes fall): the brightness is skewed towards the rare high values
    pulse = shape.decompose(ph, 12 - 0.5 * np.exp(-0.5 * ((ph - 0.5) / 0.05) ** 2), order=10)
    assert shape.skewness(pulse) > 1
    sym = shape.decompose(ph, 12 + 0.3 * np.sin(2 * np.pi * ph), order=1)
    assert shape.rise_time(sym) == pytest.approx(0.5, abs=1e-3) and abs(shape.skewness(sym)) < 1e-6


# Jurcsik & Kovács 1996: P (d), A_1..6 (mag), φ_1..6 (rad) of their CDS table J/A+A/312/111/table1, and their
# Table 8 values ([Fe/H] from Eq. 3, D_m) for the same stars.
JK96 = {
    "RZ Cet": (0.5106085, [0.3526, 0.1679, 0.1045, 0.0520, 0.0303, 0.0192],
               [4.3388, 4.8548, 5.3734, 6.2061, 0.4993, 1.0343], -1.17, 3.8),
    "RX Leo": (0.653418, [0.2629, 0.1278, 0.0685, 0.0347, 0.0159, 0.0093],
               [5.5107, 1.0641, 3.2476, 5.4977, 1.6819, 4.4821], -1.08, 3.0),
    "W Tuc": (0.642237, [0.4002, 0.2145, 0.1344, 0.0886, 0.0406, 0.0297],
              [5.2118, 0.3417, 2.0102, 3.9515, 5.5835, 0.7075], -1.48, 5.9),
}  # fmt: skip


def test_rrab_metallicity_reproduces_jurcsik_kovacs_table_8():
    for name, (p, a, phi, feh, dm) in JK96.items():
        d = {"order": 6, "A": np.array(a), "phi": np.array(phi), "phi_k1": {3: (0.0, 0.0)}}
        r = shape.rrab_metallicity(d, p)
        assert r["feh"] == pytest.approx(feh, abs=0.01), name
        assert r["dm"] == pytest.approx(dm, abs=0.1), name
        assert r["valid"] is (r["dm"] < 3) and (r["valid"] or "compatibility" in r["reason"]), name


def test_rrab_metallicity_of_a_fitted_curve():
    # SW And from the same CDS table (P, A_1..6, φ_1..6): a calibrating star inside the compatibility condition
    p, a, phi = (
        0.442265902,
        [0.3218, 0.1803, 0.1057, 0.0590, 0.0336, 0.0203],
        [0.0179, 2.614, 5.485, 2.0787, 4.7398, 1.2538],
    )
    rng = np.random.default_rng(1)
    ph = rng.uniform(0, 1, 400)
    d = shape.decompose(ph, series(ph, a, phi) + rng.normal(0, 0.01, ph.size), order=6)
    r = shape.rrab_metallicity(d, p)
    assert r["phi31"] == pytest.approx(phi[2] - 3 * phi[0], abs=3 * d["phi_k1"][3][1])  # 5.4313, nearest to 5.1
    assert r["feh"] == pytest.approx(-5.038 - 5.394 * p + 1.345 * r["phi31"], abs=1e-12)
    assert r["feh"] == pytest.approx(-0.12, abs=0.03)
    assert r["feh_err"] >= 1.345 * d["phi_k1"][3][1]
    assert r["valid"] is True and r["dm"] < 3 and r["reason"] == ""
    assert all(isinstance(v, (float, bool, str)) for v in r.values())


def test_a_sinusoid_is_not_an_rrab():
    ph = np.linspace(0, 1, 300, endpoint=False)
    d = shape.decompose(
        ph, series(ph, [0.3, 0.01, 0.005, 0.003, 0.002, 0.001], [0.0, 1.0, 3.0, 0.5, 2.0, 4.0]), order=6
    )
    r = shape.rrab_metallicity(d, 0.4)
    assert r["valid"] is False and r["dm"] > 3
    assert shape.rrab_metallicity(shape.decompose(ph, series(ph, [0.3], [0.0]), order=1), 0.4)["feh"] is None
