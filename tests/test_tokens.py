"""UI-1: colours come from kit/tokens.py; text is readable on every surface; no new colour literals in ui/."""

import json
import re
from pathlib import Path

import pytest

from astrowb.ui.kit import tokens

UI = Path(__file__).parents[1] / "src" / "astrowb" / "ui"
ALLOWED = json.loads((Path(__file__).parent / "data" / "colour_literals.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["dark", "light"])
def test_text_is_readable_on_every_surface(name):
    t = tokens.theme(name)
    for surface in ("surface.0", "surface.1", "surface.2", "surface.3"):
        for text, least in (("text", 4.5), ("text.muted", 4.5), ("text.faint", 2.5)):
            assert tokens.contrast(t[text], t[surface]) >= least, (name, text, surface)
    assert tokens.contrast(t["on.accent"], t["accent"]) >= 3.0  # buttons' text: large / bold UI text


def test_no_new_colour_literals_outside_the_tokens():
    """A colour written in ui/ is a token not used: the count per file may only fall (UI-16 removes the rest)."""
    for path in UI.rglob("*.py"):
        rel = path.relative_to(UI).as_posix()
        if rel == "kit/tokens.py":
            continue
        n = len(re.findall(r"#[0-9a-fA-F]{6}\b", path.read_text(encoding="utf-8")))
        assert n <= ALLOWED.get(rel, 0), (
            f"{rel}: {n} colour literals (allowed {ALLOWED.get(rel, 0)}): use kit/tokens.py"
        )


def test_themes_filters_and_roles():
    from astrowb.ui import theme

    assert (
        theme.colors("night") == theme.colors("dark") and theme.colors("light")["window"] == tokens.LIGHT["surface.0"]
    )
    assert tokens.filter_colour("V") == tokens.filter_colour("v") == "#3aa657"
    assert tokens.filter_colour("Rc") == tokens.FILTERS["R"] and tokens.filter_colour("SG") == tokens.FILTERS["g'"]
    assert tokens.filter_colour("Halpha") is None and tokens.role("comparison") == "#e8642c"
    assert tokens.contrast("#000000", "#ffffff") == pytest.approx(21.0)


def test_tabular_figures_with_either_tag_constructor(monkeypatch):
    """PySide 6.8 (the Linux ARM build) has no QFont.Tag(str) (the ARM installer stopped at start-up on it): the
    theme tries Tag.fromString, and goes on without tabular figures when there is neither."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QFont

    from astrowb.ui import theme

    assert theme._tabular_figures(QFont())

    real = QFont.Tag

    class OldTag:
        def __init__(self, *args):
            if args:
                raise TypeError("PySide6.QtGui.QFont.Tag.__init__(str)")

        fromString = staticmethod(lambda s: real(s))  # noqa: N815

    monkeypatch.setattr(QFont, "Tag", OldTag)
    assert theme._tabular_figures(QFont())
    del OldTag.fromString  # PySide 6.8: no way to name a tag
    assert theme._tabular_figures(QFont()) is False


def test_the_style_sheet_covers_every_kit_control_with_its_own_marks():
    """UI-1 item 2: every control the kit wraps has rules, spin and combo arrows and the check mark are our SVGs in
    the theme's colours, and no colour in the sheet is outside the theme's tokens."""
    from astrowb.ui import theme

    for name in ("dark", "light"):
        c = theme.colors(name)
        m = theme.marks(c)
        sheet = theme.style_sheet(c, theme.FONT_PT, m)
        controls = ("QPushButton", "QLineEdit", "QAbstractSpinBox::up-arrow", "QComboBox::down-arrow",
                    "QCheckBox::indicator:checked", "QRadioButton::indicator", "QSlider::handle", "QTabBar::tab",
                    "QTableView", "QHeaderView::section", "QScrollBar::handle", "QMenu::item", "QToolTip",
                    "QDockWidget::title", "QSplitter::handle", "QProgressBar::chunk", "QGroupBox::title")  # fmt: skip
        for control in controls:
            assert control in sheet, (name, control)
        assert set(re.findall(r"#[0-9a-fA-F]{6}", sheet)) <= set(c.values())
        up = Path(m["arrow_up.text"]).read_text(encoding="utf-8")
        assert c["text"] in up and "currentColor" not in up and f"url({m['arrow_up.text']})" in sheet


def test_kit_icons_are_painted_again_when_the_theme_changes(qtbot):
    """UI-1 item 5: a kit icon (tool button, banner, empty state) takes the new theme's text colour at once."""
    from PySide6.QtWidgets import QApplication

    from astrowb.ui import theme
    from astrowb.ui.kit.banners import InfoBanner
    from astrowb.ui.kit.buttons import ToolButton

    app = QApplication.instance()
    button = ToolButton("zoom_in", "Zoom in")
    banner = InfoBanner("error", "x")
    for w in (button, banner):
        qtbot.addWidget(w)

    def ink(icon):
        image = icon.pixmap(20, 20).toImage()
        return {
            image.pixelColor(x, y).name() for x in range(20) for y in range(20) if image.pixelColor(x, y).alpha() == 255
        }

    try:
        theme.apply(app, "dark")
        dark = ink(button.icon())
        dark_sheet = banner.styleSheet()
        theme.apply(app, "light")
        assert theme.colors("light")["text"] in ink(button.icon()) and ink(button.icon()) != dark
        assert banner.styleSheet() != dark_sheet and theme.colors("light")["error"] in banner.styleSheet()
    finally:
        theme.apply(app, "dark")


def test_the_start_windows_area_icons_follow_the_theme(qtbot, tmp_path):
    """UI-1 item 5: the start window's area blocks and Continue cards are painted again on a theme change."""
    from PySide6.QtWidgets import QApplication, QLabel

    from astrowb.ui import theme
    from astrowb.ui.start_page import StartPage

    app = QApplication.instance()
    page = StartPage()
    qtbot.addWidget(page)
    path = tmp_path / "night.csv"
    path.write_text("t,m\n")
    page.set_recent([("oc", str(path))])
    icons = [w for w in page.findChildren(QLabel) if w.parent().objectName().startswith("start_") and w.pixmap()]
    icons = [w for w in icons if not w.pixmap().isNull()]
    assert icons

    def ink():
        return [w.pixmap().toImage() for w in icons], page.continue_list.item(0).icon().pixmap(28, 28).toImage()

    try:
        theme.apply(app, "dark")
        dark_blocks, dark_card = ink()
        theme.apply(app, "light")
        light_blocks, light_card = ink()
        assert all(d != light for d, light in zip(dark_blocks, light_blocks, strict=True)) and dark_card != light_card
    finally:
        theme.apply(app, "dark")
