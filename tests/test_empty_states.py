"""UI-6's acceptance: every window opened in a fresh profile, every plot and image view it shows says what will
appear there (data or words, never a blank rectangle)."""

import numpy as np
import pytest

from astrowb.settings import Settings


@pytest.fixture
def main(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    win.show()
    yield win
    win.engine.shutdown()


def test_every_view_says_what_will_appear(main, qtbot):
    from PySide6.QtWidgets import QApplication

    from astrowb.ui.kit.widgets import PlotCanvas
    from astrowb.ui.plot.view import PlotView
    from astrowb.ui.viewer import ImageViewer

    blank = []
    for key in main.WINDOWED:
        area = main.open_area(key) or main
        area.show()
        QApplication.processEvents()
        for view in area.findChildren(ImageViewer):
            if view.isVisible() and view.data is None and not view.empty_hint.strip():
                blank.append(f"{key}: image view {view.objectName() or type(view.parent()).__name__}")
        for plot in area.findChildren(PlotView):
            if plot.isVisible() and plot.is_empty() and not (plot.hint.isVisible() and plot.hint.text().strip()):
                blank.append(f"{key}: plot in {type(plot.parent()).__name__}")
        for plot in area.findChildren(PlotCanvas):
            drawn = any(ax.has_data() for ax in plot.figure.axes)
            if plot.isVisible() and not drawn and not (plot.hint.isVisible() and plot.hint.text().strip()):
                blank.append(f"{key}: plot in {type(plot.parent()).__name__}")
    assert not blank, blank


def test_every_shown_plot_has_its_own_words(main):
    """UI-6's table of views (ui/empty_texts.py): a plot in sight names what will appear there and what to do, not the
    general "Nothing to show yet"."""
    from PySide6.QtWidgets import QApplication

    from astrowb.ui.kit.widgets import PlotCanvas
    from astrowb.ui.plot.view import PlotView

    general = []
    for key in main.WINDOWED:
        area = main.open_area(key) or main
        area.show()
        QApplication.processEvents()
        for plot in [*area.findChildren(PlotView), *area.findChildren(PlotCanvas)]:
            if plot.isVisible() and plot._empty_text.startswith("Nothing to show yet"):
                general.append(f"{key}: plot in {type(plot.parent()).__name__}")
    assert not general, general


def test_a_plot_box_with_a_key_says_its_words_then_data_then_busy(qtbot):
    """The empty, loading and data states of one plot made by plot_box with a key of the table."""
    from astrowb.ui.empty_texts import empty_text
    from astrowb.ui.plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
    from astrowb.ui.plot.toolbar import plot_box

    box, plot = plot_box(None, "oc")
    qtbot.addWidget(box)
    box.resize(500, 300)
    box.show()
    qtbot.wait(20)  # the toolbar's tab order is set once shown (kit/focus)
    assert plot.is_empty() and plot.hint.isVisible() and plot.hint.text() == empty_text("oc")
    plot.set_busy("Working: O−C — 40 %")
    assert plot.hint.text() == "Working: O−C — 40 %"
    plot.set_busy(None)
    assert plot.hint.text() == empty_text("oc")
    plot.set_figure(
        FigureSpec(
            [
                PanelSpec(
                    AxisSpec("E"), AxisSpec("O−C"), [SeriesSpec("minima", np.array([1.0, 2.0]), np.array([0.1, 0.2]))]
                )
            ]
        )
    )
    assert not plot.is_empty() and not plot.hint.isVisible()
    with pytest.raises(KeyError):
        empty_text("no such plot")


def test_levels_and_photometry_checks_say_their_own_words(qtbot):
    """The plots shown only with data have their own words too: Levels before an image, the night's checks."""
    from types import SimpleNamespace

    from PySide6.QtWidgets import QWidget

    from astrowb.ui.empty_texts import empty_text
    from astrowb.ui.levels_dialog import LevelsDialog

    viewer = SimpleNamespace(data=None, cmap="gray", invert=False, limits=None, interval="zscale")
    parent = QWidget()
    qtbot.addWidget(parent)
    levels = LevelsDialog(viewer, parent)
    assert levels.plot.hint.text() == empty_text("levels")
    for key in ("checks", "rms", "dia"):
        assert empty_text(key) and "Nothing to show yet" not in empty_text(key)


def test_a_plot_with_an_empty_action_shows_its_buttons_only_under_its_words(qtbot):
    """UI-6: the action that fills a plot sits under its words; busy words or data hide it."""
    from astrowb.ui.plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
    from astrowb.ui.plot.toolbar import plot_box

    box, plot = plot_box(None, "oc")
    qtbot.addWidget(box)
    box.resize(500, 300)
    box.show()
    qtbot.wait(20)  # the toolbar's tab order is set once shown (kit/focus)
    pressed = []
    plot.set_empty_actions(("Open…", lambda: pressed.append("open")), lambda: pressed.append("practice"))
    row = plot.empty_actions
    assert row.isVisible() and row.geometry().top() > plot.hint.geometry().center().y()
    row.primary.click()
    row.findChild(type(row.primary), "empty_practice").click()
    assert pressed == ["open", "practice"]
    plot.set_busy("Working: O−C — 40 %")
    assert not row.isVisible()
    plot.set_busy(None)
    assert row.isVisible()
    series = SeriesSpec("minima", np.array([1.0, 2.0]), np.array([0.1, 0.2]))
    plot.set_figure(FigureSpec([PanelSpec(AxisSpec("E"), AxisSpec("O−C"), [series])]))
    assert not row.isVisible()


def test_each_core_areas_empty_view_offers_the_action_that_fills_it(main, qtbot, monkeypatch):
    """UI-6: Calibration, Light curves, O−C, Models, Photometry: the empty view's button opens what File → Open… or
    the stage's main button opens; the practice data's button asks for the practice folder."""
    from PySide6.QtWidgets import QApplication, QFileDialog, QPushButton

    asked = []
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: (asked.append("open"), ([], ""))[1])
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (asked.append("open"), ("", ""))[1])
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: (asked.append("folder"), "")[1])
    for key, practice in (("calibrate", True), ("timeseries", True), ("oc", True), ("orbits", False),
                          ("photometry", False)):  # fmt: skip
        win = main.open_area(key)
        win.show()
        QApplication.processEvents()
        shown = [b for b in win.findChildren(QPushButton, "empty_primary") if b.isVisible()]
        assert shown, key
        asked.clear()
        shown[0].click()
        assert asked == ["open"], key
        samples = [b for b in win.findChildren(QPushButton, "empty_practice") if b.isVisible()]
        assert bool(samples) == practice, key
        if samples:
            asked.clear()
            samples[0].click()
            assert asked == ["folder"], key
    page = main.photometry_page
    measure = page.plot.empty_actions.primary
    assert measure.isEnabled() == page.measure_button.isEnabled()
    page.measure_button.setEnabled(not measure.isEnabled())
    assert measure.isEnabled() == page.measure_button.isEnabled()
    plan = main.open_area("plan")
    assert plan.findChild(QPushButton, "empty_primary").text() == main.plan_page.plan_button.text()
