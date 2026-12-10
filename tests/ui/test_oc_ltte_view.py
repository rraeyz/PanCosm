"""OC-6.5: the third-body model on the O−C diagram with its parts, the posterior's band and a prediction."""

import numpy as np

from astrowb.ui.oc_page import OCPage

T0, P, P3, A = 2455000.0, 0.5, 3000.0, 0.005


def _page(qtbot, mcmc=False):
    from astrowb.timeseries.oc_models import _tau

    rng = np.random.default_rng(2)
    e = np.sort(rng.choice(np.arange(0, 9000), 60, replace=False)).astype(float)
    t = T0 + P * e
    t = t + _tau(t, A, P3, T0 + 700.0, 0.3, 60.0) + rng.normal(0, 0.0003, e.size)
    page = OCPage()
    qtbot.addWidget(page)
    page.text.setPlainText("\n".join(f"{v:.6f} 0.0003 I" for v in t))
    page.period.setText(str(P))
    page.t0.setText(str(T0))
    page.ltte.setChecked(True)
    page.use_mcmc.setChecked(mcmc)
    page.mcmc_steps.setValue(400)
    assert page.run_fit() is not None
    return page


def _lines(page):
    return {s.name: s for s in page.plot.figure.panels[0].series if s.kind in ("line", "band")}


def test_the_parts_sum_to_the_model_and_extend_past_the_last_minimum_without_a_band(qtbot):
    page = _page(qtbot)
    assert set(_lines(page)) == {"model"}
    page.ltte_show.setCurrentIndex(1)
    lines = _lines(page)
    assert set(lines) == {"model", "polynomial ephemeris", "LTTE"}
    model, poly, light = (lines[k].y for k in ("model", "polynomial ephemeris", "LTTE"))
    assert np.allclose(model, poly + light)
    f = page.fit_result
    assert np.allclose(model, f.model_o_minus_c(lines["model"].x) * 1440, atol=1e-3)  # the page's own model
    last = f.epochs.max()
    page.ltte_extend.setValue(5)
    lines = _lines(page)
    assert lines["model (prediction)"].dash == "dash"
    assert lines["model (prediction)"].x.max() == np.float64(last + 5 * 365.25 / P)
    assert "No posterior yet" in page.ltte_note.text()
    assert not any(s.kind == "band" for s in lines.values())


def test_the_posterior_band_is_drawn_and_widens_into_the_future(qtbot):
    page = _page(qtbot, mcmc=True)
    page.ltte_extend.setValue(10)
    band = _lines(page)["1σ band (posterior)"]
    assert page.ltte_note.text() == ""
    last = page.fit_result.epochs.max()
    assert np.median(band.yerr[band.x > last]) > np.median(band.yerr[band.x <= last])
