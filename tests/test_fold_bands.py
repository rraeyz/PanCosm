"""PER-13: the folded plot stacked by band (one panel per band on the same phase axis)."""

import numpy as np

P = 0.5667  # an RRab-like period


def _ztf_like(seed=3):
    """Sparse g and r of one saw-tooth RR Lyrae-like curve: g with the larger amplitude, the bands on different
    nights, one point a night each, over two seasons."""
    rng = np.random.default_rng(seed)
    t, y, band = [], [], []
    for name, amp, n in (("g", 0.40, 140), ("r", 0.25, 160)):
        tt = 2459000.0 + np.sort(rng.choice(np.arange(600), n, replace=False) + rng.uniform(0.6, 0.9, n))
        phase = (tt / P) % 1
        t += tt.tolist()
        y += (1 + amp * (1 - phase) + rng.normal(0, 0.01, n)).tolist()  # a fast rise, a slow decline
        band += [name] * n
    order = np.argsort(t)
    return np.asarray(t)[order], np.asarray(y)[order], np.asarray(band)[order]


def _page(qtbot, bands=True):
    from astrowb.ui.fold_bands import set_bands
    from astrowb.ui.lightcurve_fold import fold_stage
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    page.stage = fold_stage(page)  # kept alive with the page, as the window keeps it
    qtbot.addWidget(page.stage)
    t, y, band = _ztf_like()
    page.set_light_curve(t.tolist(), y.tolist(), "ZTF g + r")
    set_bands(page, band.tolist() if bands else ["g"] * len(t))
    page.show_result({"best": P, "periods": np.geomspace(0.2, 2, 200).tolist(), "power": [0.1] * 200})
    return page, t, y, band


def test_the_stacked_fold_has_one_panel_per_band_on_the_same_phase_axis(qtbot):
    from astrowb.ui.period_page import fold_phase

    page, t, y, band = _page(qtbot)
    assert page.bands_stacked.isEnabled() and len(page.plot.figure.panels) == 2  # periodogram and fold
    page.bands_stacked.setChecked(True)
    figure = page.plot.figure
    assert [p.series[0].name for p in figure.panels] == ["g", "r"] and figure.shared_x
    assert len({(p.x.label, p.x.scale) for p in figure.panels}) == 1
    phase = fold_phase(t, P, page._t0())
    for panel, name in zip(figure.panels, ("g", "r"), strict=True):
        s = panel.series[0]
        assert np.allclose(s.x, phase[band == name]) and np.allclose(s.y, y[band == name])
        assert name in panel.y.label
    assert figure.panels[0].series[0].colour != figure.panels[1].series[0].colour
    assert np.ptp(figure.panels[0].series[0].y) > np.ptp(figure.panels[1].series[0].y)  # each its own range
    page.fold_times(2.0)  # a refold keeps the panels at the new period
    assert np.allclose(page.plot.figure.panels[1].series[0].x, fold_phase(t, 2 * P, page._t0())[band == "r"])
    page.bands_stacked.setChecked(False)
    assert page.plot.figure.panels[0].x.scale == "log"  # the periodogram and the fold again


def test_one_band_disables_the_option(qtbot):
    page, *_ = _page(qtbot, bands=False)
    assert not page.bands_stacked.isEnabled() and "one band" in page.bands_stacked.toolTip()
    page.bands_stacked.setChecked(True)  # even ticked, one band draws the page's own fold
    assert len(page.plot.figure.panels) == 2 and page.plot.figure.panels[0].x.scale == "log"
