"""OC-8: per-parameter priors of the O−C MCMC, the thinned chain kept as JSON with the fit (the project log) and drawn
as the Corner tab without sampling again, and a run that has not converged said so; synthetic apsidal-motion minima."""

import json

import numpy as np
import pytest

from astrowb.timeseries.apsidal import times as exact_times
from astrowb.timeseries.ephemeris import Minimum
from astrowb.timeseries.oc_models import CHAIN_KEPT, fit_apsidal, from_dict, to_dict

T0, PS = 2445000.3, 2.5


def _minima():
    rng = np.random.default_rng(6)
    e = np.arange(0, 3000, 75.0)
    kinds = np.array(["I", "II"] * (len(e) // 2))
    t = exact_times(e + 0.5 * (kinds == "II"), T0, PS, 0.05, 60.0, 0.1) + rng.normal(0, 0.0002, len(e))
    return [Minimum(float(x), 0.0002, k) for x, k in zip(t, kinds, strict=True)]


def _e_draws(f):
    chain = f.mcmc["chain"]
    return np.asarray(chain["samples"])[:, chain["names"].index("e")]


def test_priors_narrow_and_bound_the_posterior():
    flat = fit_apsidal(_minima(), T0, PS, mcmc_steps=400)
    mid, lo, hi = flat.mcmc["params"]["e"]
    mu, sigma = mid - 2 * lo, lo / 3  # a prior three times narrower than the data, two data-σ below
    tight = fit_apsidal(_minima(), T0, PS, mcmc_steps=400, priors={"e": ("gaussian", mu, sigma)})
    t_mid, t_lo, t_hi = tight.mcmc["params"]["e"]
    assert mu < t_mid < mid and max(t_lo, t_hi) < 0.6 * min(lo, hi)
    box = (flat.e - 5e-5, flat.e + 5e-5)
    bounded = fit_apsidal(_minima(), T0, PS, mcmc_steps=400, priors={"e": ("uniform", *box)})
    assert box[0] <= _e_draws(bounded).min() and _e_draws(bounded).max() <= box[1]
    assert _e_draws(flat).max() > box[1]  # the data alone go beyond it
    with pytest.raises(ValueError, match="no parameter p3"):
        fit_apsidal(_minima(), T0, PS, mcmc_steps=200, priors={"p3": ("uniform", 0, 1)})


def test_the_chain_is_kept_as_json_and_draws_the_corner_again():
    from matplotlib.figure import Figure

    from astrowb.ui.corner import draw_corner

    f = fit_apsidal(_minima(), T0, PS, mcmc_steps=200)
    back = from_dict(json.loads(json.dumps(to_dict(f))))  # what the project log stores and gives back
    assert type(back) is type(f) and back.d_omega == f.d_omega and np.allclose(back.residuals, f.residuals)
    chain = back.mcmc["chain"]
    assert len(chain["samples"]) == CHAIN_KEPT and chain["names"][:2] == ["t0", "period"]
    fig = Figure()
    draw_corner(fig, chain["samples"], chain["names"])
    assert len(fig.axes) == len(chain["names"]) ** 2


def test_an_unconverged_run_is_provisional_and_the_window_draws_its_corner(qtbot, tmp_path):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    window = MainWindow(Settings(tmp_path))
    qtbot.addWidget(window)
    win = window.open_area("oc")
    page = window.oc_page
    minima = _minima()
    page.text.setPlainText("\n".join(f"{m.time:.6f} 0.0002 {m.kind}" for m in minima))
    page.t0.setText(str(T0))
    page.period.setText(str(PS))
    page.apsidal.setChecked(True)
    f = fit_apsidal(minima, T0, PS, mcmc_steps=200)  # 200 steps: R̂ and ESS are not reached
    assert not f.mcmc["converged"] and f.mcmc["rhat"] > 1.0
    assert "result_corner" not in win.docks
    page.show_fit(f, minima)
    assert "provisional" in page.result.text() and "provisional" in page.fit_table()[1]
    assert "result_corner" in win.docks and len(page.corner_canvas.figure.axes) == 36


def test_the_priors_table_follows_the_model_and_reaches_the_fit(qtbot):
    from astrowb.ui.oc_page import OCPage
    from astrowb.ui.oc_priors import read

    page = OCPage()
    qtbot.addWidget(page)
    page.text.setPlainText("\n".join(f"{m.time:.6f} 0.0002 {m.kind}" for m in _minima()))
    page.t0.setText(str(T0))
    page.period.setText(str(PS))
    table = page.priors_table
    assert table.rowCount() == 0  # linear: no chains
    page.ltte.setChecked(True)
    assert table.rowCount() == 7
    page.apsidal.setChecked(True)
    assert table.rowCount() == 5 and table.item(2, 0).text() == "e"
    table.cellWidget(2, 1).setCurrentIndex(2)  # Gaussian
    table.item(2, 2).setText("0,05")
    table.item(2, 3).setText("")
    page.use_mcmc.setChecked(True)
    page.mcmc_steps.setValue(200)
    assert page.run_fit() is None and "the prior of e needs two numbers" in page.result.text()
    table.item(2, 3).setText("0.01")
    assert read(page) == {"e": ("gaussian", 0.05, 0.01)}
    calls = []
    page.background = lambda *args: calls.append(args)
    page.run_fit()
    assert calls[0][-1] == {"e": ("gaussian", 0.05, 0.01)}
