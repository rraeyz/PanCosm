"""The "Corner" results tab of the O−C window (OC-8): the posterior corner plot (ui/corner, shared with Models and
Exoplanets) of the thinned chain the fit keeps (oc_models._posterior "chain"), so a fit read back from the project log
draws it without sampling again. Added to the window at the first fit with a chain."""

from PySide6.QtCore import QCoreApplication

from .corner import draw_corner
from .empty_texts import empty_text
from .kit.widgets import PlotCanvas

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("OcWindow", "…") calls


def show_corner(win, page, f):
    """Draw the fit's chain (and on the first call add the tab); a fit without one empties it."""
    chain = (getattr(f, "mcmc", None) or {}).get("chain")
    canvas = getattr(page, "corner_canvas", None)
    if canvas is None:
        if not chain:
            return
        canvas = page.corner_canvas = PlotCanvas(win)
        canvas.set_empty_hint(empty_text("corner"))
        win.add_result_tab("corner", translate("OcWindow", "Corner"), canvas)
    canvas.figure.clear()
    if chain:
        draw_corner(canvas.figure, chain["samples"], chain["names"])
    canvas.canvas.draw_idle()
