"""PHO-21: an object of constant brightness moving 300 px through a star field gives a flat curve, with the frames
where it passes a star flagged."""

import numpy as np
import pytest

from astrowb.photometry import moving_lc

ZP0 = 23.0


def scene(rng, shape=(220, 420)):
    n = 120
    xy = np.column_stack([rng.uniform(15, shape[1] - 15, n), rng.uniform(15, shape[0] - 15, n)])
    mags = rng.uniform(11.5, 16.5, n)
    # one bright star right on the track, so some frames are blended
    xy[0], mags[0] = (210.0, 110.4), 12.0
    return xy, mags


def render(shape, xy, flux, sky, rng, sigma=1.6):
    yy, xx = np.indices(shape)
    img = np.full(shape, sky)
    for (x, y), f in zip(xy, flux, strict=True):
        sl = (slice(max(0, int(y) - 10), int(y) + 11), slice(max(0, int(x) - 10), int(x) + 11))
        img[sl] += f / (2 * np.pi * sigma**2) * np.exp(-((xx[sl] - x) ** 2 + (yy[sl] - y) ** 2) / (2 * sigma**2))
    return rng.poisson(img).astype(float)


def test_a_constant_object_across_the_field():
    rng = np.random.default_rng(8)
    shape = (220, 420)
    xy, mags = scene(rng)
    times = np.linspace(0, 0.2, 40)
    track = moving_lc.linear_track(times, (0.0, 60.0, 110.0), (0.2, 360.0, 110.0))  # 300 px
    obj_mag = 13.5
    frames, fields = [], []
    for k, (x, y) in enumerate(track):
        zp = ZP0 - 0.2 * k / 40 + rng.normal(0, 0.01)  # extinction and thin cloud change the zero point
        flux = 10 ** (-0.4 * (np.r_[mags, obj_mag] - zp))
        frames.append(render(shape, np.vstack([xy, [x, y]]), flux, 200.0, rng))
        on = (xy[:, 0] > 20) & (xy[:, 0] < shape[1] - 20) & (xy[:, 1] > 20) & (xy[:, 1] < shape[0] - 20)
        fields.append([(a, b, m) for (a, b), m in zip(xy[on], mags[on], strict=True)])
    rows = moving_lc.measure(frames, track, fields, 5.0, 10.0, 15.0)
    flagged = np.array([r["blended"] for r in rows])
    near = np.hypot(track[:, 0] - 210.0, track[:, 1] - 110.4) < 15.0
    assert np.array_equal(flagged[near], near[near]) and near.sum() >= 2
    clean = ~flagged
    mag = np.array([r["mag"] for r in rows])[clean]
    err = np.array([r["err"] for r in rows])[clean]
    assert np.mean(mag) == pytest.approx(obj_mag, abs=0.01)
    assert np.std(mag) < 1.2 * np.sqrt(np.mean(err**2))  # flat to its predicted error


def test_reduced_magnitude_and_light_time():
    assert moving_lc.reduced(15.0, 2.0, 1.0) == pytest.approx(15.0 - 5 * np.log10(2.0))
    assert moving_lc.light_time(2461000.5, 1.0) == pytest.approx(2461000.5 - 499.004784 / 86400, abs=1e-8)


def test_comet_mode_gives_afrho_along_the_track():
    """PHO-39: a 1/ρ coma moving across a star field while Δ changes keeps its Afρ (within 2 %) when the aperture
    follows it at a fixed radius in km; the value is the single-image Afρ at the true zero point."""
    from astrowb.photometry.comet import afrho_mag, comet_flux

    rng = np.random.default_rng(3)
    shape, scale, zp, m_sun = (240, 420), 1.0, 24.0, -26.7  # m_sun: a value passed in, as the caller does
    geometry = {"rho_km": 10000.0, "sky_in_km": 45000.0, "sky_out_km": 55000.0, "pixel_scale": scale,
                "m_sun": m_sun, "delta_au": np.linspace(0.9, 1.1, 6), "r_h_au": 1.5}  # fmt: skip
    stars = np.array([(x, y) for x in np.arange(30.0, 400.0, 40.0) for y in (20.0, 220.0)])  # apart, off the coma
    mags = rng.uniform(12, 15, len(stars))
    track = moving_lc.linear_track(np.arange(6), (0, 120.0, 120.0), (5, 300.0, 120.0))
    yy, xx = np.indices(shape)
    frames, fields, truth = [], [], []
    for (x, y), delta in zip(track, geometry["delta_au"], strict=True):
        r = np.hypot(xx - x, yy - y)
        coma = np.where(r < 50, 2000.0 / delta / np.maximum(r, 1.0), 0.0)  # A ∝ 1/Δ: Afρ the same on every frame
        frames.append(100.0 + coma + _stars(shape, stars, mags, zp))
        fields.append([(a, b, m) for (a, b), m in zip(stars, mags, strict=True)])
        f, _, _ = comet_flux(100.0 + coma, (x, y), 10000.0, delta, scale, 45000.0, 55000.0)
        truth.append(afrho_mag(zp - 2.5 * np.log10(f), m_sun, 1.5, delta, 10000.0))
    rows = moving_lc.comet(frames, track, fields, (5.0, 10.0, 15.0), geometry, refine=False)
    value = np.array([row["afrho_cm"] for row in rows])
    assert value == pytest.approx(truth, rel=0.015)  # zero point from its stars (a 5 px circle holds 99 % of a star)
    assert value.max() / value.min() - 1 < 0.02
    assert rows[0]["aperture_px"] > rows[-1]["aperture_px"]  # the circle shrinks as the comet recedes


def _stars(shape, xy, mags, zp, sigma=1.6):
    yy, xx = np.indices(shape)
    img = np.zeros(shape)
    for (x, y), m in zip(xy, mags, strict=True):
        f = 10 ** (-0.4 * (m - zp))
        img += f / (2 * np.pi * sigma**2) * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sigma**2))
    return img
