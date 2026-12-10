"""PER-5 "Send to …" on the Fold stage: the fold's P and T0 to O−C, Models and Exoplanets; a synthetic eclipse curve."""

import numpy as np
import pytest

P, T_MIN = 0.3512, 2460000.1234


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def _folded(window):
    window.open_area("timeseries")
    page = window.period_page  # its window has built the Fold stage with the button
    rng = np.random.default_rng(3)
    t = np.sort(T_MIN + rng.uniform(0, 20, 800))
    y = 1 - 0.1 * np.cos(4 * np.pi * (t - T_MIN) / P) - 0.02 * np.cos(2 * np.pi * (t - T_MIN) / P)
    page.archive_target.setText("XX Syn")
    page.set_light_curve(t.tolist(), y.tolist(), "XX Syn (TESS)", err=[0.004] * t.size)
    assert not page.send_button.isEnabled()  # no fold yet
    page.show_result({"best": P, "periods": np.geomspace(0.1, 2, 200).tolist(), "power": [0.1] * 200})
    assert page.send_button.isEnabled()
    return page


def _choose(page, i):
    page.send_button.menu().actions()[i].trigger()


def test_send_to_oc_fills_the_ephemeris_and_the_name(window):
    page = _folded(window)
    _choose(page, 0)
    oc = window.oc_page
    assert float(oc.period.text()) == page.best and float(oc.t0.text()) == float(page._t0())
    assert oc.star.text() == "XX Syn"


def test_send_to_models_loads_the_curve_and_the_ephemeris(window):
    from astrowb.models.data import read_light_curve

    page = _folded(window)
    _choose(page, 1)
    m = window.models_page
    assert float(m.table.item(0, 1).text()) == page.best and float(m.table.item(1, 1).text()) == float(page._t0())
    assert len(read_light_curve(m.file.text())[0]) == len(page.time)


def test_send_to_exoplanets_loads_the_curve_and_the_ephemeris(window):
    page = _folded(window)
    _choose(page, 2)
    exo = window.exoplanets_page
    assert len(exo.sets) == 1 and len(exo.sets[0][1]["time"]) == len(page.time)
    assert exo.period.value() == pytest.approx(page.best, abs=1e-7)  # the field keeps 7 decimals
    assert exo.tc.value() == pytest.approx(page._t0(), abs=1e-6)
    page._convert()  # magnitudes: refused, the Exoplanets window fits relative flux
    _choose(page, 2)
    assert len(exo.sets) == 1 and "relative flux" in page.result.text()
