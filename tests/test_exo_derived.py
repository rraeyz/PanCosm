"""EXO-4: derived quantities against cases worked by hand from their papers' equations."""

import numpy as np
import pytest

from astrowb.exoplanets import derived as d

A_EARTH = d.AU / d.R_SUN  # a/R☉ of the Earth: 215.03


def test_constants_are_the_iau_2015_nominal_values():
    assert d.R_SUN == 6.957e8 and d.R_JUP == 7.1492e7 and d.R_EARTH == 6.3781e6
    assert d.S_EARTH == 1361.0


def test_the_sun_from_the_earth_orbit():
    assert d.density_from_a(A_EARTH, 365.25636) == pytest.approx(1.41, abs=0.01)  # the Sun's mean density
    assert d.a_from_density(1.41, 365.25636) == pytest.approx(A_EARTH, rel=0.003)
    assert d.equilibrium_temperature(5772, A_EARTH, albedo=0.3) == pytest.approx(255, abs=1)
    s, earths = d.incident_flux(5772, A_EARTH)
    assert earths == pytest.approx(1.0, abs=0.005)


def test_a_hot_jupiters_geometry():
    """P = 3 d, a/R★ = 8, i = 86°, k = 0.1 (Winn 2010 eqs. 7, 14, 15, 9 by hand)."""
    b = 8 * np.cos(np.radians(86))
    assert d.impact_parameter(8, 86) == pytest.approx(b)
    t14 = 3 / np.pi * np.arcsin(np.sqrt(1.1**2 - b * b) / (8 * np.sin(np.radians(86))))
    t23 = 3 / np.pi * np.arcsin(np.sqrt(0.9**2 - b * b) / (8 * np.sin(np.radians(86))))
    assert d.t14(3, 8, 86, 0.1) == pytest.approx(t14) and d.t23(3, 8, 86, 0.1) == pytest.approx(t23)
    assert d.transit_probability(8, 0.1) == pytest.approx(1.1 / 8)
    # eccentric: the transit is shorter when the planet passes near periastron (ω = 90°)
    b_e = b * 0.96 / 1.2  # b shrinks by (1 − e²)/(1 + e sin ω)
    t14_e = 3 / np.pi * np.arcsin(np.sqrt(1.1**2 - b_e**2) / (8 * np.sin(np.radians(86)))) * np.sqrt(0.96) / 1.2
    assert d.t14(3, 8, 86, 0.1, e=0.2, w=90) == pytest.approx(t14_e) and t14_e < t14
    assert d.impact_parameter(8, 86, 0.2, 90, occultation=True) > d.impact_parameter(8, 86, 0.2, 90)


def test_jupiter_mass_and_gravity_from_the_suns_velocity():
    """The Sun moves at 12.5 m/s around the Sun–Jupiter barycentre over 4332.6 d: 1 M_J; Jupiter's gravity."""
    assert d.planet_mass(0.01247, 4332.59, 1.0, e=0.0489) == pytest.approx(1.0, rel=0.01)
    a = 778.5e9  # m
    g = d.surface_gravity(0.01247, 4332.59, d.R_JUP / a, 90.0, e=0.0489)
    assert g == pytest.approx(24.8, rel=0.03)


def test_safronov_and_tsm():
    assert d.safronov(8.0, 0.1, 1.0, 1.0) == pytest.approx(80 * d.M_JUP / d.M_SUN)
    # Kempton et al. 2018 eq. 1 for a 2 R⊕, 5 M⊕, 500 K planet of a 0.5 R☉ star with J = 9
    assert d.tsm(2.0, 5.0, 500.0, 0.5, 9.0) == pytest.approx(1.26 * 8 * 500 / (5 * 0.25) * 10 ** (-9 / 5))


INC = np.degrees(np.arccos(0.3 / 8))  # b = 0.3 for a/R★ = 8, e = 0


def test_ingress_and_fwhm_durations_winn_eqs_18_19():
    """P = 3 d, a/R★ = 8, k = 0.1, b = 0.3: T0 = 3/(8π), T = T0 √0.91, τ = T0 · 0.1/√0.91."""
    t0 = 3 / (8 * np.pi)
    tau, tf = d.ingress_duration(3, 8, INC, 0.1), d.t_fwhm(3, 8, INC, 0.1)
    assert tau == pytest.approx(t0 * 0.1 / np.sqrt(0.91)) and tf == pytest.approx(t0 * np.sqrt(0.91))
    t14, t23 = d.t14(3, 8, INC, 0.1), d.t23(3, 8, INC, 0.1)
    assert t14 >= tf >= t23
    # the approximations against the exact contacts: 1 % here (R★/a = 1/8 is not ≪ 1)
    assert tf == pytest.approx((t14 + t23) / 2, rel=0.01) and tau == pytest.approx((t14 - t23) / 2, rel=0.01)
    # e = 0.2, ω = 60°: b = 0.3 · 0.96 / (1 + 0.2 sin 60°), both times scaled by √0.96 / (1 + 0.2 sin 60°)
    f = 1 + 0.2 * np.sin(np.radians(60))
    b_e, t0_e = 0.3 * 0.96 / f, t0 * np.sqrt(0.96) / f
    assert d.t_fwhm(3, 8, INC, 0.1, 0.2, 60) == pytest.approx(t0_e * np.sqrt(1 - b_e**2))
    assert d.ingress_duration(3, 8, INC, 0.1, 0.2, 60) == pytest.approx(t0_e * 0.1 / np.sqrt(1 - b_e**2))
    k = np.array([0.05, 0.1, 0.15])  # posterior samples
    assert np.allclose(d.ingress_duration(3, 8, INC, k), t0 * k / np.sqrt(0.91))


def test_occultation_and_periastron_times():
    assert d.occultation_time(100.0, 3.0) == pytest.approx(101.5)
    # Winn eq. 33: P/2 (1 + 4/π · 0.2 cos 60°) = 1.5 (1 + 0.4/π)
    assert d.occultation_time(100.0, 3.0, 0.2, 60) == pytest.approx(100 + 1.5 * (1 + 0.4 / np.pi))
    # first order: within O(e²) of the exact phase of models.orbit_terms
    from astrowb.models.orbit_terms import conjunction_phases

    exact = conjunction_phases(0.2, 60)[0] * 3
    assert d.occultation_time(0.0, 3.0, 0.2, 60) == pytest.approx(exact, abs=3 * 0.2**2)
    # circular, ω = 90°: the transit is at true anomaly 0, the periastron itself
    assert d.periastron_time(100.0, 3.0, 0.0, 90) == pytest.approx(100.0)
    # e = 0.2, ω = 60°: f = 30°, E = 2 atan(√(0.8/1.2) tan 15°), M = E − 0.2 sin E
    ecc = 2 * np.arctan(np.sqrt(0.8 / 1.2) * np.tan(np.radians(15)))
    m = ecc - 0.2 * np.sin(ecc)
    assert d.periastron_time(100.0, 3.0, 0.2, 60) == pytest.approx(100 - 3 * m / (2 * np.pi))
    e = np.array([0.0, 0.1, 0.2])
    assert d.occultation_time(0.0, 3.0, e, 0.0) == pytest.approx(1.5 * (1 + 4 / np.pi * e))
    assert d.periastron_time(np.zeros(3), 3.0, e, 60).shape == (3,)


def test_esm_kempton_eq_4():
    """By hand with the Planck function, and Kempton et al. 2018 Table 4's TESS-Sim 284 (ESM 112.5)."""
    h, kb, cl, lam = d.c.h.value, d.c.k_B.value, d.c.c.value, 7.5e-6

    def planck(t):
        return 1 / np.expm1(h * cl / (lam * kb * t))

    by_hand = 4.29e6 * planck(1.10 * 1000) / planck(5000) * 0.01 * 10 ** (-8 / 5)
    assert d.esm(1000, 5000, 0.1, 8.0) == pytest.approx(by_hand)
    k = 1.43 * d.R_EARTH / (0.23 * d.R_SUN)
    # the table's ESM follow with T_day = its Tp column (Tp / 1.10 as T_eq); 3 %: its rounded inputs
    assert d.esm(980 / 1.10, 2560, k, 6.80) == pytest.approx(112.5, rel=0.03)
    assert d.esm(np.array([800.0, 1000.0]), 5000, 0.1, 8.0).shape == (2,)
