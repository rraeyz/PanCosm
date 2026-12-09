"""PHO-18: a close pair measured by PSF, and by apertures after the neighbour is removed."""

import numpy as np
import pytest

from astrowb.photometry import psf


def frame(seed=0, pair_ratio=3.0, fwhm=3.0, shape=(200, 200), target_flux=20000.0, noise_seed=None):
    rng = np.random.default_rng(seed)
    yy, xx = np.indices(shape)
    s = fwhm / 2.3548
    img = np.full(shape, 200.0)
    jitter = rng.uniform(-0.5, 0.5, (25, 2))  # sub-pixel positions: the ePSF needs them to be sampled
    field = [(x + jitter[k, 0], y + jitter[k, 1], 30000.0)
             for k, (x, y) in enumerate((x, y) for x in range(25, 180, 38) for y in range(25, 180, 38))
             if (x, y) != (101, 101)]  # the pair stands there  # fmt: skip
    target = (100.3, 99.6, target_flux)
    neighbour = (100.3 + 1.5 * fwhm, 99.6, 20000.0 * pair_ratio)
    for x, y, f in [*field, target, neighbour]:
        img += f / (2 * np.pi * s * s) * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))
    img = (rng if noise_seed is None else np.random.default_rng(noise_seed)).poisson(img).astype(float)
    return img, field, target, neighbour


def aperture_flux(img, x, y, r=4.5, r_in=10, r_out=15):
    yy, xx = np.indices(img.shape)
    d = np.hypot(xx - x, yy - y)
    sky = np.median(img[(d >= r_in) & (d < r_out)])
    return float(np.sum(img[d < r] - sky))


def test_a_close_pair():
    img, field, target, neighbour = frame()
    keep = [i for i, (x, y, _f) in enumerate(field) if abs(x - 100) > 20 or abs(y - 100) > 20]
    xy = np.array([field[i][:2] for i in keep], float)
    chosen = psf.select_psf_stars(img, xy, [field[i][2] for i in keep], others=[target[:2], neighbour[:2]])
    assert len(chosen) >= 10
    epsf = psf.build_epsf(img, xy[chosen], oversampling=4)
    # differential photometry: the target against an isolated star measured the same way (the ePSF's own
    # normalisation, a couple of per cent, cancels)
    flux, err, table = psf.measure(img, epsf, [target[:2], xy[0]], 3.0, neighbours=[neighbour[:2]])
    assert flux[0] / flux[1] == pytest.approx(20000 / 30000, rel=0.01)
    plain = aperture_flux(img, *target[:2]) / aperture_flux(img, *xy[0])
    assert abs(plain / (2 / 3) - 1) > 0.10  # the neighbour spoils a plain aperture
    clean = psf.subtract(img, epsf, table, rows=[2])
    assert aperture_flux(clean, *target[:2]) / aperture_flux(clean, *xy[0]) == pytest.approx(2 / 3, rel=0.015)
    g_flux, _e, _t = psf.measure(img, psf.gaussian(3.0), [target[:2], xy[0]], 3.0, neighbours=[neighbour[:2]])
    assert g_flux[0] / g_flux[1] == pytest.approx(2 / 3, rel=0.02)


def test_eclipse_of_the_fainter_star_of_a_pair():
    """Accept 2: the fainter star (1 : 3) of a blended pair loses 30 %; PSF and aperture-after-removal recover the
    depth within its error, a plain aperture dilutes it to about half."""
    out, field, target, neighbour = frame(seed=1)
    inn = frame(seed=1, target_flux=14000.0, noise_seed=2)[0]
    keep = [i for i, (x, y, _f) in enumerate(field) if abs(x - 100) > 20 or abs(y - 100) > 20]
    xy = np.array([field[i][:2] for i in keep], float)
    chosen = psf.select_psf_stars(out, xy, [field[i][2] for i in keep], others=[target[:2], neighbour[:2]])
    epsf = psf.build_epsf(out, xy[chosen], oversampling=4)
    ratio, plain, clean, err = [], [], [], []
    for img in (out, inn):
        flux, e, table = psf.measure(img, epsf, [target[:2], xy[0]], 3.0, neighbours=[neighbour[:2]])
        ratio.append(flux[0] / flux[1])
        err.append(e[0] / flux[1])
        cl = psf.subtract(img, epsf, table, rows=[2])
        clean.append(aperture_flux(cl, *target[:2]) / aperture_flux(cl, *xy[0]))
        plain.append(aperture_flux(img, *target[:2]) / aperture_flux(img, *xy[0]))
    depth = lambda r: 1 - r[1] / r[0]  # noqa: E731
    sigma = float(np.hypot(*err) / ratio[0])
    assert abs(depth(ratio) - 0.30) < max(sigma, 0.01)
    assert abs(depth(clean) - 0.30) < 0.015
    assert depth(plain) < 0.2  # diluted


def test_light_curve_with_a_variable_neighbour_removed(tmp_path):
    """A constant target with a variable star 1.5 FWHM away: plain apertures follow the neighbour, apertures after
    removing it stay flat."""
    from astropy.io import fits
    from test_apertures import STARS, field

    from astrowb.photometry.lightcurve import light_curve

    paths = []
    for i, nb in enumerate((5e4, 1.5e5, 3e5)):
        stars = [*STARS, (STARS[0][0] + 6.0, STARS[0][1] + 0.4, nb)]
        h = fits.Header({"DATE-OBS": f"2026-11-15T20:{i:02d}:00", "EXPTIME": 30.0})
        fits.PrimaryHDU(field(4.0, stars=stars, seed=20 + i).astype(np.float32), h).writeto(tmp_path / f"f{i}.fits")
        paths.append(tmp_path / f"f{i}.fits")
    xy = [s[:2] for s in STARS]
    rel = lambda lc: np.asarray(lc["target_flux"]) / np.asarray(lc["comp_flux"]).sum(axis=1)  # noqa: E731
    plain = rel(light_curve(paths, xy[0], xy[1:3], 6, 15, 20))
    night = light_curve(paths, xy[0], xy[1:3], 6, 15, 20, remove_neighbours=True)
    clean = rel(night)
    assert plain.max() / plain.min() > 1.2
    assert clean / clean.mean() == pytest.approx(np.ones(3), abs=0.015)
    from astrowb.photometry.live import LiveLightCurve  # PHO-19: the live path measures with the same code

    live = LiveLightCurve(xy[0], xy[1:3], 6, 15, 20, remove_neighbours=True)
    for p in paths:
        live.add(p)
    assert live.light_curve()["rel_flux"] == pytest.approx(night["rel_flux"], rel=1e-9)


def test_psf_light_curve_fits_each_frame_epsf_and_the_unmarked_neighbour(tmp_path):
    """The light-curve step's PSF choice: every frame's own ePSF, the neighbour (1.5 FWHM, 3x brighter, not marked)
    found on the reference frame and fitted with the target: the target / comparison ratio within 1 % over the night
    (each frame within 3 of its errors, about 0.75 % for the blend)."""
    from astropy.io import fits

    from astrowb.photometry.lightcurve import light_curve

    paths = []
    for i in range(6):
        img, field, target, _neighbour = frame(seed=3, noise_seed=10 + i)
        h = fits.Header({"DATE-OBS": f"2026-12-09T20:{i:02d}:00", "EXPTIME": 30.0})
        fits.PrimaryHDU(img.astype(np.float32), h).writeto(tmp_path / f"f{i}.fits")
        paths.append(tmp_path / f"f{i}.fits")
    comps = [
        min(field, key=lambda s, c=c: np.hypot(s[0] - c[0], s[1] - c[1]))[:2] for c in ((63, 63), (139, 63), (63, 139))
    ]
    lc = light_curve(paths, target[:2], comps, 4.5, 10, 15, psf=True, fixed=[0])  # a centroid: pulled to the neighbour
    assert lc["psf_epsf"] == [True] * 6
    ratio = np.asarray(lc["target_flux"]) / np.asarray(lc["comp_flux"]).mean(axis=1) / (2 / 3)
    assert ratio.mean() == pytest.approx(1.0, abs=0.01)
    assert np.all(np.abs(ratio - 1) < 3 * np.asarray(lc["rel_flux_err"]) / np.asarray(lc["rel_flux"]))
