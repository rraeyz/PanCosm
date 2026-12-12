"""PER-10, PER-14, PER-15: the steps timeseries.fourier_shape, timeseries.seismology and timeseries.flares."""

import json

import numpy as np
import pytest
from test_lc_shape import series
from test_seismology import red_giant

from astrowb.engine.steps import get


class _Ctx:
    def progress(self, *_):
        pass


def run(step_id, inputs, **params):
    s = get(step_id)
    out = s.func(inputs, {**s.defaults, **params}, _Ctx())
    json.dumps(out, allow_nan=False)  # the project log stores it as JSON
    return out


def test_seismology_step():
    t, flux = red_giant()
    out = run("timeseries.seismology", {"time": t, "flux": flux}, f_max=280.0, numax_min=20.0, numax_max=250.0,
              teff=4800.0)["seismology"]  # fmt: skip
    assert out["numax"] == pytest.approx(100.0, rel=0.03) and out["dnu"] == pytest.approx(9.0, rel=0.03)
    assert out["mass"] > 0 and out["radius"] > 0 and out["notes"] == []
    assert len(out["freq"]) == len(out["psd"]) == len(out["background"]["model"])
    assert out["background"]["nu_max"] == pytest.approx(100.0, rel=0.1)
    bare = run("timeseries.seismology", {"time": t, "flux": flux}, f_max=280.0, numax_min=20.0, numax_max=250.0,
               fit_background=False)["seismology"]  # fmt: skip
    assert bare["mass"] is None and bare["background"] is None and "no Teff" in bare["notes"][0]


def test_flares_step():
    t = np.arange(0, 5, 2 / 1440)
    y = np.ones(t.size) + np.random.default_rng(2).normal(0, 0.001, t.size)
    after = t >= 2.5
    y[after] += 0.02 * np.exp(-(t[after] - 2.5) / 0.01)
    inputs = {"time": t.tolist(), "flux": y.tolist(), "flux_err": [0.001] * t.size}
    (f,) = run("timeseries.flares", inputs, l_quiescent=1e30)["flares"]
    assert f["peak"] == pytest.approx(2.5, abs=0.002) and f["start"] < f["peak"] < f["end"]
    # ∫ A e^(−t/τ) dt up to the flare's end (where it sinks below 3σ), in seconds
    assert f["ed"] == pytest.approx(0.02 * 0.01 * 86400 * (1 - np.exp(-(f["end"] - 2.5) / 0.01)), rel=0.1)
    assert 0 < f["ed_err"] < f["ed"] and f["energy"] == pytest.approx(f["ed"] * 1e30)
    assert "energy" not in run("timeseries.flares", {"time": t, "flux": y})["flares"][0]


def test_fourier_shape_step():
    # SW And (Jurcsik & Kovács 1996's CDS table, as in tests/test_lc_shape.py): an RRab inside the validity
    p, a, phi = 0.442265902, [0.3218, 0.1803, 0.1057, 0.0590, 0.0336, 0.0203], [0.0179, 2.614, 5.485, 2.0787,
                                                                                 4.7398, 1.2538]  # fmt: skip
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 30, 600))
    y = series(t / p % 1, a, phi) + rng.normal(0, 0.01, t.size)
    out = run("timeseries.fourier_shape", {"time": t, "flux": y}, period=p)["fourier_shape"]
    assert out["order"] >= 6 and out["amplitudes"][0] == pytest.approx(0.3218, abs=0.01)
    r21, e21 = out["R_k1"]["2"]
    assert r21 == pytest.approx(0.1803 / 0.3218, abs=3 * e21) and len(out["phi_k1"]["3"]) == 2
    assert 0 < out["rise_time"] < 0.5
    m = out["rrab_metallicity"]
    assert m["feh"] == pytest.approx(-0.12, abs=0.05) and m["valid"] is True
    with pytest.raises(ValueError, match="period"):
        run("timeseries.fourier_shape", {"time": t, "flux": y})
