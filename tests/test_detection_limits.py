"""PER-12: the Detection limits dialog runs the step on the Period search tab's light curve and draws two contours."""

from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PySide6")


def test_the_dialog_runs_a_small_grid_and_draws_the_50_and_90_percent_lines(qapp):
    from astrowb.engine.steps import get
    from astrowb.ui.detection_limits import DetectionLimitsDialog

    rng = np.random.default_rng(5)
    t = np.sort(rng.uniform(0, 20, 300))
    page = SimpleNamespace(time=t.tolist(), flux=rng.normal(0, 1.0, t.size).tolist())
    ran = []

    def run_step_for(area, step_id, inputs, params, on_done, on_fail):
        ran.append(step_id)
        step = get(step_id)
        on_done(step.func(inputs, step.defaults | params, SimpleNamespace(progress=lambda *a: None)))

    dlg = DetectionLimitsDialog(SimpleNamespace(run_step_for=run_step_for), page)
    dlg.size.setValue(3)
    dlg.n.setValue(4)
    dlg.run()
    assert ran == ["timeseries.detection_limits"]
    assert np.shape(dlg.result["fraction"]) == (3, 3)
    names = [s.name for s in dlg.plot.figure.panels[0].series]
    assert names == ["Injected grid", "50 % recovered", "90 % recovered"]
    assert dlg.run_button.isEnabled()
    dlg.close()


def test_without_a_light_curve_it_says_what_to_do(qapp):
    from astrowb.ui.detection_limits import DetectionLimitsDialog

    dlg = DetectionLimitsDialog(SimpleNamespace(), SimpleNamespace(time=None, flux=None))
    dlg.run()
    assert "Period search" in dlg.status.text()
    dlg.close()
