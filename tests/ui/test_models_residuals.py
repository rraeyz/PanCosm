"""MOD-12 item 7: the Models window's Residual checks tab after a fit; synthetic light curve."""

import numpy as np
import pytest
from test_models_history import TRUTH

from astrowb.models import fit
from astrowb.settings import Settings


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_residual_checks_show_one_row_per_data_set(window, qtbot, tmp_path):
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(2459500, 2459510, 300))
    f = fit.model(t, TRUTH, (0.4, 0.2), (0.4, 0.2)) + rng.normal(0, 0.003, len(t))
    path = tmp_path / "lc.csv"
    path.write_text("BJD_TDB,rel_flux,rel_flux_err\n" + "\n".join(f"{a},{b},0.003" for a, b in zip(t, f, strict=True)))
    page = window.models_page
    page.file.edit.setText(str(path))
    for r, name in enumerate(("period", "t0")):
        page.table.item(r, 1).setText(str(TRUTH[name]))
    page.fit_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=60000)
    assert page.residual_view.table.rowCount() == len(page.result["residual_checks"]) == 1
    assert page.residual_view.table.columnCount() == 8
    assert len(page.residual_plot.original.panels) == len(page.residual_acf_plot.original.panels) == 1
