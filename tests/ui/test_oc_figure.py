"""OC-12: the O−C publication figure (two panels: O−C with the model, residuals; years on top; symbols by kind and
method with a legend) from the O−C window after a fit; synthetic minima (linear + a small LTTE-like wave)."""

import numpy as np
import pytest
from astropy.time import Time

T0, P = 2455000.3, 0.8


def _text():
    rows = []
    for k, e in enumerate(range(0, 6000, 150)):
        for kind, half in (("I", 0.0), ("II", 0.5)):
            t = T0 + P * (e + half) + 0.002 * np.sin(2 * np.pi * e / 2000)
            rows.append(f"{t:.6f} 0.0004 {kind} {'ccd' if k % 2 else 'vis'}")
    return "\n".join(rows)


@pytest.fixture
def page(qtbot, tmp_path):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    win.open_area("oc")
    p = win.oc_page
    p.text.setPlainText(_text())
    p.period.setText(str(P))
    p.t0.setText(str(T0))
    yield p
    win.engine.shutdown()


def test_the_publication_figure_has_two_panels_years_on_top_and_a_legend_per_kind_and_method(page):
    from astrowb.ui.plot.publish import figure

    f = page.run_fit()
    spec = page.plot.figure
    assert np.allclose(f.residuals, f.o_minus_c - f.model_o_minus_c(f.epochs))
    res = spec.panels[1].series[0]
    assert np.allclose(res.y, (f.o_minus_c - f.model_o_minus_c(f.epochs)) * 1440, atol=1e-5)  # minutes
    points = [s for s in spec.panels[0].series if s.kind == "points"]
    assert {s.name for s in points} == {"primary · vis", "secondary · vis", "primary · CCD", "secondary · CCD"}
    assert all(s.hollow == s.name.startswith("secondary") for s in points)  # primary filled, secondary open
    colours = {s.name.split(" · ")[1]: set() for s in points}
    for s in points:
        colours[s.name.split(" · ")[1]].add(s.colour)
    assert all(len(c) == 1 for c in colours.values()) and len(set().union(*colours.values())) == 2  # one per method

    fig = figure(spec)
    top, bottom = fig.axes[:2]
    assert top.get_shared_x_axes().joined(top, bottom)
    years = [int(t.get_text()) for t in top.child_axes[0].get_xticklabels()]
    first, last = Time([f.ref_t0 + f.epochs.min() * f.ref_period, f.ref_t0 + f.epochs.max() * f.ref_period],
                       format="jd").decimalyear  # fmt: skip
    assert years and first <= min(years) and max(years) <= last
    positions = top.child_axes[0].get_xticks()
    jd = Time([f"{y}-01-01" for y in years], scale="utc").jd
    assert np.allclose(positions, (jd - f.ref_t0) / f.ref_period)
    legend = [t.get_text() for t in top.get_legend().get_texts()]
    assert sorted(n for n in legend if n != "model") == sorted(s.name for s in points)
    assert bottom.get_legend() is None
    hollow = {ln.get_label() for ln in top.get_lines() if ln.get_markerfacecolor() == "none"}
    assert hollow == {"secondary · vis", "secondary · CCD"}


def test_the_window_writes_the_figure_after_a_fit(page, tmp_path):
    from astrowb.ui.plot.toolbar import PlotToolbar

    toolbar = page.plot.parent().findChild(PlotToolbar)
    assert toolbar.export_publication(str(tmp_path / "before.pdf")) is None  # nothing plotted before a fit
    page.run_fit()
    out = toolbar.export_publication(str(tmp_path / "oc.pdf"))
    assert out and (tmp_path / "oc.pdf").stat().st_size > 1000


def test_the_oldest_minimum_is_in_view(page, qtbot):
    """A lone old minimum far left of the rest (the owner's 2018 night before four TESS sectors) stayed outside the
    view: the residual panel, sharing the x axis, set it again and slid it."""
    rows = [f"{T0 + e * P:.6f} 0.0004 I ccd" for e in (*range(3000, 3100, 3), *range(9000, 9100, 3))]
    page.text.setPlainText(f"{T0:.6f} 0.0004 I ccd\n" + "\n".join(rows))  # one old minimum, two recent groups
    win = page.window()
    win.show()
    qtbot.waitExposed(win)
    page.fit_button.click()
    qtbot.waitUntil(lambda: page.fit_result is not None, timeout=20000)
    qtbot.wait(200)
    f = page.fit_result
    for plot in page.plot.plots:
        x0, x1 = plot.getViewBox().viewRange()[0]
        assert x0 < f.epochs.min() and x1 > f.epochs.max()
