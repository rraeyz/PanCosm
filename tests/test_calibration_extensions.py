"""CAL-4 in the run: a two-amplifier night calibrates to a seamless sky equal to calibrating each amplifier by hand,
and a multi-extension night is calibrated extension by extension and written back with the same extensions."""

import numpy as np
from astropy.io import fits

from astrowb.engine.steps import execute
from astrowb.io import fits as fitsio

NY = 200
AMPS = ((0, 100, 200, 220, 1.5), (100, 200, 220, 240, 1.8))  # data columns, overscan columns, gain
AMP_CARDS = {"DATASEC1": f"[1:100,1:{NY}]", "BIASSEC1": f"[201:220,1:{NY}]", "GAIN1": 1.5,
             "DATASEC2": f"[101:200,1:{NY}]", "BIASSEC2": f"[221:240,1:{NY}]", "GAIN2": 1.8}  # fmt: skip


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _run(folder, **params):
    scan = execute("calibration.scan", {"folder": str(folder)}, {}, Ctx())
    return execute("calibration.run", {"frames": scan["frames"], "output_dir": str(folder / "cal")}, params, Ctx())


def _two_amp(electrons, levels, pattern):
    """A raw frame: each amplifier's electrons / its gain + its bias level (the overscan's, flat) + a bias pattern."""
    raw = np.zeros((NY, 240))
    for (x0, x1, b0, b1, gain), level in zip(AMPS, levels, strict=True):
        raw[:, x0:x1] = electrons[:, x0:x1] / gain + level + pattern[:, x0:x1]
        raw[:, b0:b1] = level
    return raw


def _by_hand(raw, levels):
    """Each amplifier's part minus its own overscan level, in ADU of amplifier 1."""
    return np.hstack(
        [(raw[:, x0:x1] - lv) * (g / AMPS[0][4]) for (x0, x1, _, _, g), lv in zip(AMPS, levels, strict=True)]
    )


def test_a_two_amplifier_night_calibrates_seamlessly_and_as_by_hand(tmp_path):
    rng = np.random.default_rng(5)
    pattern = rng.normal(0, 4, (NY, 240))  # the bias structure, the same in every frame
    response = 1 + 0.2 * np.linspace(-1, 1, 240)[None, :] + 0.05 * rng.normal(0, 1, (NY, 240))
    bias_lv = [(500.0 + i, 530.0 - i) for i in range(5)]  # each amplifier its own level, drifting frame to frame
    flat_lv, light_lv = [(505.0, 525.0 + i) for i in range(3)], (502.0, 528.0)
    zero = np.zeros((NY, 240))
    for i, lv in enumerate(bias_lv):
        h = fits.Header(AMP_CARDS | {"IMAGETYP": "BIAS", "EXPTIME": 0.0})
        fits.PrimaryHDU(_two_amp(zero, lv, pattern).astype(np.float32), h).writeto(tmp_path / f"b{i}.fits")
    for i, lv in enumerate(flat_lv):
        h = fits.Header(AMP_CARDS | {"IMAGETYP": "FLAT", "EXPTIME": 2.0, "FILTER": "V"})
        data = _two_amp(30000.0 * (1 + i / 10) * response, lv, pattern)
        fits.PrimaryHDU(data.astype(np.float32), h).writeto(tmp_path / f"f{i}.fits")
    sky = 3000.0
    light = _two_amp(rng.poisson(sky * response), light_lv, pattern).astype(np.float32)
    h = fits.Header(AMP_CARDS | {"IMAGETYP": "LIGHT", "EXPTIME": 30.0, "FILTER": "V"})
    fits.PrimaryHDU(light, h).writeto(tmp_path / "l00.fits")

    out = _run(tmp_path)
    data, header = fitsio.read_image(out["calibrated"][0])[:2]
    assert data.shape == (NY, 200) and "DATASEC1" not in header and header["GAIN"] == 1.5

    bias = np.mean([_by_hand(_two_amp(zero, lv, pattern), lv) for lv in bias_lv], axis=0)
    flat = _by_hand(_two_amp(30000.0 * response, flat_lv[0], pattern), flat_lv[0]) - bias
    flat /= np.nanmedian(flat[::4, ::4])
    flat /= np.nanmedian(flat)
    hand = (_by_hand(light.astype(np.float64), light_lv) - bias) / flat
    np.testing.assert_allclose(data, hand, rtol=1e-4, atol=0.05)

    sigma = np.std(data[:, :90])
    step = abs(np.mean(data[:, 100:110]) - np.mean(data[:, 90:100]))
    assert step < 0.1 * sigma, (step, sigma)


def _mef(path, chips, **cards):
    hdus = [fits.PrimaryHDU(header=fits.Header(cards))]
    hdus += [fits.ImageHDU(c.astype(np.float32), name=f"CCD{i + 1}") for i, c in enumerate(chips)]
    fits.HDUList(hdus).writeto(path)


def test_a_multi_extension_night_is_calibrated_per_extension_and_written_back(tmp_path):
    rng = np.random.default_rng(7)
    shape, n = (48, 40), 2
    frames = {
        **{f"b{i}": ([300 + 10 * c + rng.normal(0, 3, shape) for c in range(n)], "BIAS", 0.0) for i in range(4)},
        **{f"d{i}": ([300 + 10 * c + 5 + rng.normal(0, 3, shape) for c in range(n)], "DARK", 30.0) for i in range(3)},
        **{
            f"f{i}": ([20000 * (1 + 0.1 * c) + rng.normal(0, 50, shape) for c in range(n)], "FLAT", 2.0)
            for i in range(3)
        },  # fmt: skip
        **{
            f"l{i:02d}": ([1000 + 40 * c + rng.normal(0, 10, shape) for c in range(n)], "LIGHT", 30.0) for i in range(2)
        },
    }
    mef = tmp_path / "mef"
    mef.mkdir()
    for name, (chips, kind, t) in frames.items():
        _mef(mef / f"{name}.fits", chips, IMAGETYP=kind, EXPTIME=t, FILTER="V")
        for c, chip in enumerate(chips):  # the same chip as a single-image file, one folder per chip
            (tmp_path / f"chip{c}").mkdir(exist_ok=True)
            h = fits.Header({"IMAGETYP": kind, "EXPTIME": t, "FILTER": "V"})
            fits.PrimaryHDU(chip.astype(np.float32), h).writeto(tmp_path / f"chip{c}" / f"{name}.fits")

    out = _run(mef)
    assert len(out["calibrated"]) == 2 and len(out["masters"]) == 2 * 3
    singles = [_run(tmp_path / f"chip{c}")["calibrated"] for c in range(n)]
    for j, path in enumerate(out["calibrated"]):
        with fits.open(path) as hdul:
            assert [h.name for h in hdul] == ["PRIMARY", "CCD1", "CCD2"] and hdul[0].data is None
            for c in range(n):
                np.testing.assert_array_equal(hdul[f"CCD{c + 1}"].data, fitsio.read_image(singles[c][j])[0])
    assert not list((mef / "cal" / "CCD1").glob("l*.fits"))  # the per-extension lights merged and removed


def test_a_frame_with_its_own_variance_and_mask_planes_is_one_image(tmp_path):
    import numpy as np
    from astropy.io import fits

    from astrowb.calibration.extensions import images

    path = tmp_path / "light.fits"
    hdus = [fits.PrimaryHDU(np.zeros((4, 4), np.float32))]
    hdus += [
        fits.ImageHDU(np.zeros((4, 4), np.float32), name="VAR"),
        fits.ImageHDU(np.zeros((4, 4), np.uint8), name="DQ"),
    ]
    fits.HDUList(hdus).writeto(path)
    assert images(path) == [(0, "")]
