"""OC-8: a fit logged in the project is reopened in the O−C window from the stored JSON, without sampling again."""

import numpy as np

T0, PS = 2445000.3, 2.5


def _minima():
    from astrowb.timeseries.apsidal import times as exact_times
    from astrowb.timeseries.ephemeris import Minimum

    rng = np.random.default_rng(6)
    e = np.arange(0, 3000, 75.0)
    kinds = np.array(["I", "II"] * (len(e) // 2))
    t = exact_times(e + 0.5 * (kinds == "II"), T0, PS, 0.05, 60.0, 0.1) + rng.normal(0, 0.0002, len(e))
    return [Minimum(float(x), 0.0002, k) for x, k in zip(t, kinds, strict=True)]


def test_a_logged_fit_reopens_with_its_corner_without_sampling(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QInputDialog

    from astrowb.engine.project import Project
    from astrowb.settings import Settings
    from astrowb.timeseries import oc_models
    from astrowb.ui.main_window import MainWindow
    from astrowb.ui.oc_minima_table import as_text

    minima = _minima()
    f = oc_models.fit_apsidal(minima, T0, PS, mcmc_steps=200)
    project = Project(tmp_path / "p.astroproj")
    params = {"model": "apsidal", "t0": T0, "period": PS, "mcmc_steps": 200, "priors": None}
    run_id = project.start_run("timeseries.oc_fit", {"minima": as_text(minima)}, params)
    project.finish_run(run_id, "done", {"fit": oc_models.to_dict(f)})
    project.finish_run(project.start_run("timeseries.oc_fit", {"minima": ""}, params), "failed", error="x")

    window = MainWindow(Settings(tmp_path))
    qtbot.addWidget(window)
    window.engine.project = project
    win = window.open_area("oc")
    page = window.oc_page

    def no_sampling(*a, **k):
        raise AssertionError("sampled again")

    monkeypatch.setattr(oc_models, "_posterior", no_sampling)
    shown = []
    monkeypatch.setattr(QInputDialog, "getItem", lambda *a: (shown.extend(a[3]) or a[3][0], True))
    page.saved_fit_action.trigger()
    assert len(shown) == 1  # the failed run is not offered
    back = page.fit_result
    assert back.d_omega == f.d_omega and page.apsidal.isChecked() and float(page.period.text()) == PS
    assert "Apsidal motion" in page.result.text() and "MCMC" in page.result.text()
    assert "result_corner" in win.docks and len(page.corner_canvas.figure.axes) == 36
    assert page.parameters_view.table.model().rowCount() == len(page.fit_table()[0])
    project.close()


def test_without_a_saved_fit_it_says_so(qtbot, tmp_path):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    window = MainWindow(Settings(tmp_path))
    qtbot.addWidget(window)
    window.open_area("oc")
    window.oc_page.saved_fit_action.trigger()
    assert "no finished" in window.oc_page.result.text()
