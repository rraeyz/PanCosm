"""The loading and error states of a window's views (plans/interface.md UI-6).

busy_line(plot, 0.4)                       # skeleton: a thin progress line along the top of an empty view
busy_line(plot, None)                      # gone
error_banner(window, text, retry)          # an error InfoBanner over the top of the main view, with "Try again"
"""

from PySide6.QtCore import QCoreApplication, QEvent, QObject
from PySide6.QtWidgets import QProgressBar

translate = QCoreApplication.translate


def busy_line(view, fraction):
    """fraction 0…1 while a task runs and the view is empty; None hides the line."""
    line = view.findChild(QProgressBar, "busy_line")
    if fraction is None:
        if line is not None:
            line.hide()
        return
    if line is None:
        line = QProgressBar(view)
        line.setObjectName("busy_line")
        line.setTextVisible(False)
        line.setRange(0, 100)
        line.setFixedHeight(3)
    line.setValue(int(fraction * 100))
    line.setGeometry(0, 0, view.width(), 3)
    empty = getattr(view, "is_empty", lambda: True)()
    line.setVisible(empty)
    line.raise_()


class _Follow(QObject):
    """Keeps the banner over the top of the window's main view as the window is resized."""

    def __init__(self, window, banner):
        super().__init__(banner)
        self.window, self.banner = window, banner
        window.installEventFilter(self)

    def place(self):
        central = self.window.centralWidget()
        if central is None:
            return
        rect = central.geometry().adjusted(8, 8, -8, 0)
        height = max(self.banner.heightForWidth(rect.width()), self.banner.sizeHint().height())
        self.banner.setGeometry(rect.x(), rect.y(), rect.width(), height)
        self.banner.raise_()

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Resize, QEvent.LayoutRequest):
            self.place()
        return False


def error_banner(window, text, retry=None):
    """The error state: what went wrong and what to do (`text`), "Try again" when the work can be started again.
    One banner per window: a new error replaces the last one; Try again and × remove it."""
    from .banners import InfoBanner

    old = getattr(window, "error_banner", None)
    if old is not None:
        old.dismiss()
    actions = [(translate("ViewStates", "Try again"), lambda: (banner.dismiss(), retry()))] if retry else []
    banner = InfoBanner("error", text, actions, window)
    banner.opaque = True  # it lies over the view
    banner._edge = None
    banner._restyle()
    banner.dismissed.connect(banner.deleteLater)
    banner.dismissed.connect(lambda: setattr(window, "error_banner", None) if window.error_banner is banner else None)
    window.error_banner = banner
    _Follow(window, banner).place()
    banner.show()
    return banner


def show_busy(window, task):
    """Empty plots of the window say what is running (step, %, phase) over a thin progress line; task None: back to
    their own words."""
    from ..messages import translate as message
    from ..names import step_name
    from ..plot.view import PlotView
    from .widgets import PlotCanvas

    text = None
    if task is not None:
        phase = f" · {message(task.message)}" if getattr(task, "message", "") else ""
        text = translate("AreaWindow", "Working: {task}").format(
            task=f"{step_name(task.name)} — {int(task.progress * 100)} %{phase}"
        )
    for plot in [*window.findChildren(PlotCanvas), *window.findChildren(PlotView)]:
        plot.set_busy(text)
        busy_line(plot, task.progress if task is not None else None)


def failed(window, task, name, held):
    """The error state of a failed task (beside the error box): Try again presses the stage's main button that
    started it, when one did."""
    from ..messages import task_error

    retry = held.button.click if held is not None else None
    error_banner(window, f"{name}: {task_error(getattr(task, 'error', None) or '')}", retry)
