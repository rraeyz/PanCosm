"""MOD-13: scans over a parameter with the others refitted."""

import numpy as np
import pytest
from test_model_fitting import TRUTH, make, model

from astrowb.models import scan


def test_a_sharp_minimum_and_a_shallow_one():
    s = make()
    got = scan.scan(s, model, "incl", np.linspace(84, 88, 17))
    assert got["best"] == pytest.approx(TRUTH["incl"], abs=0.1) and got["verdict"] == "sharp"
    assert got["low"] <= TRUTH["incl"] <= got["high"]
    assert s.params["incl"].free and s["incl"] == pytest.approx(got["best"])
    # a curve without its eclipses (outside them the light is normalised): j is not decided at all
    flat = make(seed=2)
    d = flat.data[0]
    keep = np.abs(((d.time + 0.25) % 0.5) - 0.25) > 0.15
    d.time, d.value, d.error = d.time[keep], d.value[keep], d.error[keep]
    assert scan.scan(flat, model, "j", np.linspace(0.3, 0.9, 7))["verdict"] == "shallow"
    grid = scan.scan2(make(), model, ("incl", "r2"), (np.linspace(85, 87, 3), np.linspace(0.11, 0.13, 3)))
    assert grid.shape == (3, 3) and np.unravel_index(np.argmin(grid), grid.shape) == (1, 1)


TRUTH_LC = {"period": 1.7, "t0": 0.25, "r_sum": 0.3, "k": 0.6, "incl": 86.0, "j": 0.5, "ecosw": 0.0, "esinw": 0.0,
            "l3": 0.0}  # fmt: skip


def light_curve_file(path):
    """A light curve made by the Models window's model with a known inclination."""
    from astrowb.models import fit

    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(0, 10, 800))
    f = fit.model(t, TRUTH_LC, (0.4, 0.2), (0.4, 0.2)) + rng.normal(0, 0.003, t.size)
    path.write_text("time,rel_flux,rel_flux_err\n" + "\n".join(f"{a},{b},0.003" for a, b in zip(t, f, strict=True)))
    return str(path)


def test_the_scan_step_finds_the_inclination_and_stops_on_cancel(tmp_path):
    from astrowb.engine.steps import execute
    from astrowb.engine.tasks import Cancelled

    class Ctx:
        calls = 0

        def progress(self, *a):
            pass

        def check(self):
            Ctx.calls += 1
            if self.stop_after and Ctx.calls > self.stop_after:
                raise Cancelled()

    inputs = {"light_curve": light_curve_file(tmp_path / "lc.csv"), "start": TRUTH_LC | {"incl": 84.0, "k": 0.65}}
    params = {"key": "incl", "low": 84.0, "high": 88.0, "steps": 9, "free": ["t0", "r_sum", "k", "incl"],
              "ld1": (0.4, 0.2), "ld2": (0.4, 0.2)}  # fmt: skip
    ctx = Ctx()
    ctx.stop_after = 0
    out = execute("models.eb_scan", inputs, params, ctx)["scan"]
    assert abs(out["best"] - 86.0) <= 0.5 and out["key"] == "incl" and len(out["chi2"]) == 9 == Ctx.calls
    assert out["low"] <= 86.0 <= out["high"] and isinstance(out["grid"], list)
    ctx.stop_after, Ctx.calls = 2, 0
    with pytest.raises(Cancelled):
        execute("models.eb_scan", inputs, params, ctx)
    assert Ctx.calls == 3
