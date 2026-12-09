"""Application look: Fusion style with our own palette and style sheet, applied to every page, tab and
plot. Themes: dark (default, blue-black) and light. A saved theme that no longer exists falls back to dark.
The text size (points) is the user's (View → Larger / Smaller text), 10 pt by default.
"""

from pathlib import Path

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette

from .kit import tokens

THEMES = tokens.THEMES
DEFAULT = tokens.DEFAULT
FONT_PT, FONT_MIN, FONT_MAX = 10.0, 7.0, 18.0


def colors(name):
    """The theme's tokens (kit/tokens.py) under the names the style sheet and older code use."""
    t = tokens.theme(name)
    return {
        "window": t["surface.0"], "panel": t["surface.1"], "raised": t["surface.2"], "hover": t["surface.3"],
        "text": t["text"], "muted": t["text.muted"], "faint": t["text.faint"], "accent": t["accent"],
        "accent_hover": t["accent.hover"], "accent_pressed": t["accent.pressed"], "accent_text": t["on.accent"],
        "border": t["border"], "border_strong": t["border.strong"], "ok": t["ok"], "attention": t["attention"],
        "error": t["error"], "image": t["image.background"],
    }  # fmt: skip


MARKS = Path(__file__).resolve().parents[1] / "resources" / "icons" / "own"  # arrow_up, arrow_down, check_mark
_marks_dir = []


def marks(c):
    """{"arrow_up.text": path, …}: the spin box, combo box and check box marks in the theme's colours as files (a
    style sheet takes images only by path); {} when they cannot be written (Qt's own marks are drawn then)."""
    import os
    import tempfile

    # shortcut: tinted copies in the temporary folder, one folder per process; a Qt resource would avoid the files
    try:
        if not _marks_dir:
            _marks_dir.append(Path(tempfile.gettempdir()) / f"astrowb-marks-{os.getpid()}")
        folder = _marks_dir[0]
        folder.mkdir(exist_ok=True)
        out = {}
        for name in ("arrow_up", "arrow_down", "check_mark"):
            svg = (MARKS / f"{name}.svg").read_text(encoding="utf-8")
            for key in ("text", "faint", "accent_text"):
                path = folder / f"{name}-{c[key].lstrip('#')}.svg"
                if not path.exists():
                    path.write_text(svg.replace("currentColor", c[key]), encoding="utf-8")
                out[f"{name}.{key}"] = path.as_posix()
        return out
    except OSError:
        return {}


def _controls(c, m):
    """The kit's inputs, choices, sliders and boxes (UI-1 item 2); the marks `m` from marks()."""
    url = lambda key: f"image: url({m[key]});" if key in m else ""  # noqa: E731
    spin = "QSpinBox, QDoubleSpinBox, QDateTimeEdit, QDateEdit, QTimeEdit"
    return f"""
{spin}, QComboBox {{
    background: {c["panel"]}; border: 1px solid {c["border"]}; border-radius: 6px; padding: 2px 6px;
    min-height: 22px; selection-background-color: {c["accent"]}; selection-color: {c["accent_text"]};
}}
QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{ border-color: {c["border_strong"]}; }}
QSpinBox:focus, QDoubleSpinBox:focus, QDateTimeEdit:focus, QComboBox:focus {{ border-color: {c["accent"]}; }}
QSpinBox:disabled, QDoubleSpinBox:disabled, QDateTimeEdit:disabled, QComboBox:disabled {{
    color: {c["faint"]}; background: {c["window"]};
}}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    subcontrol-origin: border; width: 16px; border: none; border-left: 1px solid {c["border"]};
}}
QAbstractSpinBox::up-button {{ subcontrol-position: top right; border-top-right-radius: 6px; }}
QAbstractSpinBox::down-button {{ subcontrol-position: bottom right; border-bottom-right-radius: 6px; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: {c["hover"]}; }}
QAbstractSpinBox::up-arrow {{ {url("arrow_up.text")} width: 10px; height: 10px; }}
QAbstractSpinBox::down-arrow {{ {url("arrow_down.text")} width: 10px; height: 10px; }}
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::up-arrow:off {{ {url("arrow_up.faint")} }}
QAbstractSpinBox::down-arrow:disabled, QAbstractSpinBox::down-arrow:off {{ {url("arrow_down.faint")} }}
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 18px; border: none; }}
QComboBox::down-arrow {{ {url("arrow_down.text")} width: 12px; height: 12px; }}
QComboBox::down-arrow:disabled {{ {url("arrow_down.faint")} }}
QComboBox QAbstractItemView {{
    background: {c["panel"]}; border: 1px solid {c["border"]}; outline: 0;
    selection-background-color: {c["accent"]}; selection-color: {c["accent_text"]};
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 14px; height: 14px; border: 1px solid {c["border_strong"]}; background: {c["panel"]};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {c["accent"]}; }}
QCheckBox::indicator:checked {{
    background: {c["accent"]}; border-color: {c["accent"]}; {url("check_mark.accent_text")}
}}
QCheckBox::indicator:indeterminate {{ background: {c["accent_pressed"]}; border-color: {c["accent"]}; }}
QRadioButton::indicator:checked {{ background: {c["accent_text"]}; border: 4px solid {c["accent"]}; width: 8px;
    height: 8px; }}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    background: {c["window"]}; border-color: {c["border"]};
}}
QCheckBox:disabled, QRadioButton:disabled {{ color: {c["faint"]}; }}
QSlider::groove:horizontal {{ height: 4px; background: {c["border"]}; border-radius: 2px; }}
QSlider::groove:vertical {{ width: 4px; background: {c["border"]}; border-radius: 2px; }}
QSlider::sub-page:horizontal, QSlider::add-page:vertical {{ background: {c["accent"]}; border-radius: 2px; }}
QSlider::handle {{ background: {c["accent"]}; border: 2px solid {c["panel"]}; border-radius: 8px; }}
QSlider::handle:horizontal {{ width: 12px; margin: -6px 0; }}
QSlider::handle:vertical {{ height: 12px; margin: 0 -6px; }}
QSlider::handle:hover {{ background: {c["accent_hover"]}; }}
QSlider::handle:disabled, QSlider::sub-page:disabled {{ background: {c["faint"]}; }}
QGroupBox {{ border: 1px solid {c["border"]}; border-radius: 8px; margin-top: 10px; padding-top: 4px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {c["muted"]}; }}
QToolButton {{ border: 1px solid transparent; border-radius: 6px; padding: 2px; }}
QToolButton:hover {{ background: {c["hover"]}; }}
QToolButton:checked, QToolButton:pressed {{ background: {c["raised"]}; border-color: {c["border_strong"]}; }}
QScrollBar::handle:hover {{ background: {c["border_strong"]}; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QMenu::separator {{ height: 1px; background: {c["border"]}; margin: 4px 8px; }}
QMenu::item:disabled {{ color: {c["faint"]}; }}
QTableCornerButton::section {{ background: {c["raised"]}; border: none; }}
QDockWidget {{ color: {c["muted"]}; }}
"""


def style_sheet(c, font_pt=FONT_PT, m=None):
    big, small = f"{font_pt * 1.1:g}pt", f"{font_pt * 0.8:g}pt"
    return (
        _controls(c, m or {})
        + f"""
* {{ font-size: {font_pt:g}pt; }}
QWidget {{ color: {c["text"]}; }}
QMainWindow, QDialog {{ background: {c["window"]}; }}
QToolTip {{ background: {c["raised"]}; color: {c["text"]}; border: 1px solid {c["border"]}; padding: 4px; }}
QLabel[muted="true"] {{ color: {c["muted"]}; }}
QListWidget#sidebar {{
    background: {c["panel"]}; border: none; border-right: 1px solid {c["border"]};
    font-size: {big}; padding: 8px 6px; outline: 0;
}}
QListWidget#sidebar::item {{ padding: 6px 12px; margin: 1px 0; border-radius: 8px; }}
QListWidget#sidebar::item:hover {{ background: {c["raised"]}; }}
QListWidget#sidebar::item:selected {{ background: {c["accent"]}; color: {c["accent_text"]}; }}
QListWidget#sidebar::item:disabled {{
    background: transparent; color: {c["muted"]}; font-size: {small}; font-weight: bold; padding: 8px 12px 0px 12px;
}}
QPushButton {{
    background: {c["raised"]}; border: 1px solid {c["border"]}; border-radius: 7px;
    padding: 6px 14px; min-height: 18px;
}}
QPushButton:hover {{ background: {c["hover"]}; border-color: {c["border_strong"]}; }}
QPushButton:pressed, QPushButton:checked {{ background: {c["accent_pressed"]}; color: {c["accent_text"]}; }}
QPushButton:disabled {{ color: {c["faint"]}; border-color: {c["raised"]}; }}
QPushButton:focus, QToolButton:focus {{ border: 2px solid {c["accent"]}; }}
QPushButton:default, QPushButton[primary="true"] {{
    background: {c["accent"]}; color: {c["accent_text"]}; border: none;
}}
QPushButton:default:hover, QPushButton[primary="true"]:hover {{ background: {c["accent_hover"]}; }}
QPushButton[kind="quiet"] {{ background: transparent; border-color: transparent; }}
QPushButton[kind="quiet"]:hover {{ background: {c["hover"]}; }}
QPushButton[kind="danger"] {{ color: {c["error"]}; border-color: {c["error"]}; }}
QPushButton[kind="danger"]:disabled {{ color: {c["faint"]}; border-color: {c["raised"]}; }}
QPushButton[kind="quiet"]:disabled {{ color: {c["faint"]}; border-color: transparent; }}
QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser {{
    background: {c["panel"]}; border: 1px solid {c["border"]}; border-radius: 6px; padding: 4px 6px;
    selection-background-color: {c["accent"]}; selection-color: {c["accent_text"]};
}}
QLineEdit:focus, QPlainTextEdit:focus {{
    border-color: {c["accent"]};
}}
QTabWidget::pane {{ border: 1px solid {c["border"]}; border-radius: 8px; top: -1px; background: {c["window"]}; }}
QTabBar {{ qproperty-drawBase: 0; }}
QTabBar::tab {{
    background: transparent; color: {c["muted"]}; padding: 8px 16px; margin-right: 2px;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:hover {{ color: {c["text"]}; }}
QTabBar::tab:selected {{ color: {c["text"]}; border-bottom: 2px solid {c["accent"]}; }}
QTableWidget, QTableView, QListWidget, QTreeWidget {{
    background: {c["panel"]}; alternate-background-color: {c["raised"]}; border: 1px solid {c["border"]};
    border-radius: 6px; gridline-color: {c["border"]};
    selection-background-color: {c["accent"]}; selection-color: {c["accent_text"]};
}}
QHeaderView::section {{
    background: {c["raised"]}; color: {c["muted"]}; border: none; border-bottom: 1px solid {c["border"]};
    border-right: 1px solid {c["border"]}; padding: 5px 8px;
}}
QMenuBar {{ background: {c["window"]}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {c["accent"]}; color: {c["accent_text"]}; }}
QMenu {{ background: {c["panel"]}; border: 1px solid {c["border"]}; padding: 4px; }}
QMenu::item {{ padding: 5px 20px; border-radius: 5px; }}
QStatusBar {{ background: {c["panel"]}; color: {c["muted"]}; }}
QProgressBar {{ background: {c["panel"]}; border: 1px solid {c["border"]}; border-radius: 6px; text-align: center; }}
QProgressBar::chunk {{ background: {c["accent"]}; border-radius: 6px; }}
QSplitter::handle {{ background: {c["border"]}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle {{ background: {c["border"]}; border-radius: 5px; min-height: 24px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 15px; height: 15px; }}
QDockWidget::title {{ background: {c["panel"]}; padding: 5px; }}
QGraphicsView {{ background: {c["image"]}; border: none; }}
"""
    )


FONTS = Path(__file__).resolve().parents[1] / "resources" / "fonts"  # Inter, JetBrains Mono (SIL OFL 1.1)
MONO = "JetBrains Mono"  # numbers in tables, read-outs, logs
_families = []


def mono_font(pt=None):
    """The bundled mono font for numbers; the system fixed font when it is not installed. Never raises."""
    try:
        load_fonts()
        if MONO in QFontDatabase.families():
            f = QFont(MONO)
        else:
            f = QFontDatabase.systemFont(QFontDatabase.FixedFont)
    except Exception:  # noqa: BLE001  # a missing font must not stop a table from showing
        f = QFont("monospace")
    if pt:
        f.setPointSizeF(float(pt))
    return f


def load_fonts():
    """Register the bundled fonts once; returns the interface family ("" when they cannot be read)."""
    if not _families:
        for f in sorted(FONTS.glob("*.ttf")):
            i = QFontDatabase.addApplicationFont(str(f))
            _families.extend(QFontDatabase.applicationFontFamilies(i) if i >= 0 else [])
        _families.append("")  # tried: not again
    return next((f for f in _families if f.startswith("Inter")), "")  # "Inter Variable" from the variable file


def font_size(settings):
    """The user's text size in points, kept within the range the windows are tested at."""
    try:
        return min(FONT_MAX, max(FONT_MIN, float(settings.get("ui.font_pt", FONT_PT))))
    except (TypeError, ValueError):
        return FONT_PT


def _tabular_figures(font):
    """Figures of one width, so columns of numbers line up (Qt 6.7+). PySide 6.8 (the Linux ARM builds) can make
    no tag from a name (neither Tag(str) nor Tag.fromString): there the figures stay proportional."""
    tag_type = getattr(QFont, "Tag", None)
    if tag_type is None or not hasattr(font, "setFeature"):
        return False
    try:
        tag = tag_type("tnum")
    except TypeError:
        tag = tag_type.fromString("tnum") if hasattr(tag_type, "fromString") else None
    if tag is None:
        return False
    font.setFeature(tag, 1)
    return True


def apply(app, name=DEFAULT, font_pt=FONT_PT):
    """Apply a theme and text size to the whole application (widgets and matplotlib plots)."""
    import matplotlib as mpl

    c = colors(name)
    app.setStyle("Fusion")
    family = load_fonts()
    if family:
        font = QFont(family)
        font.setPointSizeF(font_pt)
        _tabular_figures(font)
        app.setFont(font)
    pal = QPalette()
    for role, key in (
        (QPalette.Window, "window"),
        (QPalette.Base, "panel"),
        (QPalette.AlternateBase, "raised"),
        (QPalette.Button, "raised"),
        (QPalette.Text, "text"),
        (QPalette.WindowText, "text"),
        (QPalette.ButtonText, "text"),
        (QPalette.ToolTipBase, "raised"),
        (QPalette.ToolTipText, "text"),
        (QPalette.PlaceholderText, "muted"),
        (QPalette.Highlight, "accent"),
        (QPalette.HighlightedText, "accent_text"),
        (QPalette.Link, "accent"),
    ):
        pal.setColor(role, QColor(c[key]))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor(c["faint"]))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(c["faint"]))
    app.setPalette(pal)
    app.setStyleSheet(style_sheet(c, font_pt, marks(c)))
    from .kit.icons import repaint_all

    repaint_all()
    cycle = [*tokens.SERIES, c["muted"]]  # the plot series palette of the design system
    mpl.rcParams.update(
        {
            "font.size": font_pt,
            "figure.facecolor": c["window"],
            "axes.facecolor": c["panel"],
            "savefig.facecolor": "auto",  # the toolbar's Save keeps what is on screen; print: "Publication figure…"
            "axes.edgecolor": c["border"],
            "axes.labelcolor": c["text"],
            "text.color": c["text"],
            "xtick.color": c["muted"],
            "ytick.color": c["muted"],
            "grid.color": c["border"],
            "legend.facecolor": c["raised"],
            "legend.edgecolor": c["border"],
            "axes.prop_cycle": mpl.cycler(color=cycle),
        }
    )
    return c


def change_font(app, settings, step):
    """step +1 / -1 one point larger / smaller, 0 back to the default; applied at once to every window."""
    size = FONT_PT if step == 0 else min(FONT_MAX, max(FONT_MIN, font_size(settings) + step))
    settings.set("ui.font_pt", size)
    apply(app, settings.get("ui.theme", DEFAULT), size)
    return size
