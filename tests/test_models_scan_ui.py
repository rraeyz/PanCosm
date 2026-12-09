"""MOD-13: the Models window's "Scan a parameter" runs models.eb_scan, plots χ² with its minimum and puts the best
value back as the start."""

import pytest
from test_model_scan import TRUTH_LC, light_curve_file

from astrowb.settings import Settings


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path / "cfg"))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_scan_dialog_plots_and_applies_the_best_value(window, qtbot, tmp_path):
    page = window.models_page
    page.file.edit.setText(light_curve_file(tmp_path / "lc.csv"))
    for r, name in enumerate(("period", "t0")):
        page.table.item(r, 1).setText(str(TRUTH_LC[name]))
    for s in (*page.ld[0], *page.ld[1]):
        s.setValue(0.4 if s in (page.ld[0][0], page.ld[1][0]) else 0.2)
    page.table.item(4, 1).setText("84")
    page.scan_button.click()
    dlg = page.scan_dialog
    keys = [dlg.key.itemData(i) for i in range(dlg.key.count())]
    assert "incl" in keys and "period" not in keys  # only the ticked (fitted) parameters
    dlg.key.setCurrentIndex(keys.index("incl"))
    dlg.low.setValue(84.0)
    dlg.high.setValue(88.0)
    dlg.steps.setValue(9)
    dlg.run.click()
    qtbot.waitUntil(lambda: dlg.result is not None, timeout=60000)
    assert abs(dlg.result["best"] - 86.0) <= 0.5
    kinds = [s.kind for s in dlg.plot.original.panels[0].series]
    assert kinds == ["line", "points", "span", "vline"] and "Best" in dlg.status.text()
    dlg.use.click()
    assert float(page.table.item(4, 1).text()) == pytest.approx(dlg.result["best"])
    page.undo_stack.undo()
    assert page.table.item(4, 1).text() == "84"
    dlg.low.setValue(90.0)  # a range the wrong way round is refused on the dialog
    dlg.run.click()
    assert "From below To" in dlg.status.text()
