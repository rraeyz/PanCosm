"""The action inside each core area's empty view (plans/interface.md UI-6): a button that fills the view — what the
stage's main button or File → Open… does — and "Try with practice data" where a practice set opens in that area
(`practice_sets.SETS`). Each area window's builder calls `wire` once."""

from contextlib import suppress

from PySide6.QtCore import QT_TRANSLATE_NOOP, QCoreApplication, Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .action_follow import follow_enabled

translate = QCoreApplication.translate
PRACTICE_TIP = QT_TRANSLATE_NOOP("EmptyState", "Writes a small practice set into a folder you choose and opens it here")


def buttons(parent, primary, sample=None):
    """A row: the primary action (name, slot) and, with `sample` (a slot), the practice data's flat button."""
    row = QWidget(parent)
    lay = QHBoxLayout(row)
    lay.setContentsMargins(0, 0, 0, 0)
    name, slot = primary
    row.primary = QPushButton(name, row)
    row.primary.setObjectName("empty_primary")
    row.primary.setProperty("primary", True)  # the theme's primary style
    row.primary.setToolTip(
        translate("EmptyState", "Does what fills this view: {action}").format(action=name.rstrip("…"))
    )
    row.primary.clicked.connect(lambda: slot())
    lay.addWidget(row.primary)
    if sample is not None:
        practice = QPushButton(translate("EmptyState", "Try with practice data"), row)
        practice.setObjectName("empty_practice")
        practice.setFlat(True)
        practice.setToolTip(translate("EmptyState", PRACTICE_TIP))
        practice.clicked.connect(lambda: sample())
        lay.addWidget(practice)
    row.adjustSize()
    return row


def _practice(main, key):
    from .practice_sets import choose

    return lambda: choose(main, key)


def _press(button, view, name):
    """The stage's main button as the plot's empty action, enabled exactly when the button is."""
    view.set_empty_actions((name, button.click))
    follow_enabled(button, view.empty_actions.primary)


def _viewer(viewer, primary):
    """The buttons under an image view's empty words (drawn by the viewer), shown while it has no image."""
    row = buttons(viewer.viewport(), primary)
    lay = QVBoxLayout(viewer.viewport())
    lay.setContentsMargins(0, 4 * viewer.fontMetrics().lineSpacing(), 0, 0)  # centred two lines below the words
    lay.addStretch(1)
    lay.addWidget(row, 0, Qt.AlignHCenter)
    lay.addStretch(1)
    for name in ("set_image", "clear"):
        method = getattr(viewer, name)

        def wrapped(*args, _m=method, **kw):
            out = _m(*args, **kw)
            row.setVisible(viewer.data is None)
            return out

        setattr(viewer, name, wrapped)
    row.setVisible(viewer.data is None)
    return row


def _frames(main, page, win):
    """Calibration's frame table, empty: what will be listed and how to get the frames."""
    from .empty_texts import empty_text
    from .kit.empty import EmptyState

    table = page.table
    empty = EmptyState("open", translate("EmptyAction", "No frames yet"), empty_text("frames"),
                       (translate("EmptyAction", "Open the night's frames…"), win.open_dialog),
                       sample=_practice(main, "night"), parent=table.viewport())  # fmt: skip
    tips = (
        translate("EmptyState", "Choose the folder that holds the night's frames"),
        translate("EmptyState", PRACTICE_TIP),
    )
    for button, name, tip in zip(empty.buttons, ("empty_primary", "empty_practice"), tips, strict=True):
        button.setObjectName(name)
        button.setToolTip(tip)
    QVBoxLayout(table.viewport()).addWidget(empty)

    def follow(*_):
        with suppress(RuntimeError):  # the model outlived its table (window closed)
            empty.setVisible(table.rowCount() == 0)

    model = table.model()
    for signal in (model.rowsInserted, model.rowsRemoved, model.modelReset):
        signal.connect(follow)
    follow()
    return empty


def wire(main, key, page, win):
    """The empty views of area `key` get their action (areas without one here are left as they are)."""
    open_light_curve = (translate("EmptyAction", "Open a light curve…"), win.open_dialog)
    if key == "plan":
        _press(page.plan_button, page.plot, translate("EmptyAction", "Plan the night"))
    elif key == "calibrate":
        _frames(main, page, win)
    elif key == "photometry":
        _viewer(page.viewer, (translate("EmptyAction", "Choose images…"), page.load_button.click))
        _press(page.measure_button, page.plot, translate("EmptyAction", "Measure light curve"))
    elif key == "timeseries":
        page.period_page.plot.set_empty_actions(open_light_curve, _practice(main, "pulsator"))
    elif key == "oc":
        name = translate("EmptyAction", "Open the times of minimum…")
        page.plot.set_empty_actions((name, win.open_dialog), _practice(main, "minima"))
    elif key == "orbits":
        page.plot.set_empty_actions(open_light_curve)
