"""The system as a picture under the light curve (plans/models.md MOD-16): the fitted stars drawn with
models.roche_render at the phase under the mouse on the light-curve plot, seen by the observer or from above the
orbital plane; the faces the observer cannot see are dimmed in the top view."""

from PySide6.QtCore import QCoreApplication, QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QSplitter, QVBoxLayout, QWidget

from ..models import roche_lc, roche_render
from .kit import tokens

translate = QCoreApplication.translate
DIM = 0.4  # brightness of faces eclipsed for the observer: a drawing choice, not a physical value


class SystemView(QWidget):
    """Paints the faces of roche_render.scene, far to near, coloured by star and shaded by emergent intensity."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stars, self.incl, self.phase, self.view, self.scene = None, 90.0, 0.0, "observer", None
        self.setMinimumSize(160, 120)

    def set_system(self, star1, star2, incl):
        self.stars = None if star1 is None else (star1, star2)
        self.incl = incl
        self._redraw()

    def set_phase(self, phase):
        self.phase = float(phase) % 1.0
        self._redraw()

    def set_view(self, view):
        self.view = view
        self._redraw()

    def _redraw(self):
        self.scene = None if self.stars is None else roche_render.scene(*self.stars, self.phase, self.incl, self.view)
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), self.palette().base())
        sc = self.scene
        if sc is None:
            return
        p.setRenderHint(QPainter.Antialiasing)
        extent = 0.5 + max(s["r_max"] for s in self.stars)  # fixed for all phases: the picture does not jump
        scale = 0.95 * min(self.width(), self.height()) / (2 * extent)
        cx, cy = self.width() / 2 - sc["centre"][0] * scale, self.height() / 2 + sc["centre"][1] * scale
        base = [QColor(tokens.role("comparison")), QColor(tokens.role("check"))]
        top = max(float(sc["shade"].max()), 1e-300)
        dim = self.view != "observer"
        for poly, shade, n, hidden in zip(sc["polygons"], sc["shade"], sc["star"], sc["hidden"], strict=True):
            h, s, v, _a = base[n].getHsvF()
            c = QColor.fromHsvF(h, s, v * shade / top * (DIM if dim and hidden else 1.0))
            pen = QPen(c)
            pen.setCosmetic(True)  # the edges in the face colour close the seams between faces
            p.setPen(pen)
            p.setBrush(c)
            p.drawPolygon(QPolygonF([QPointF(cx + x * scale, cy - y * scale) for x, y in poly]))
        p.end()


def set_result(view, result):
    """The fitted model of the page (models.fit: two spheres, radii in units of the separation, J, quadratic limb
    darkening) as the view's stars; None clears it."""
    if not result:
        view.set_system(None, None, 90.0)
        return
    d, p = result["derived"], result["params"]
    # shortcut: drawn on a circular orbit (separation 1) even when e > 0; the eccentric positions would need eb's
    # true anomaly here
    s1 = roche_lc.star(d["r1"], 1.0, ("quadratic", tuple(result["ld1"])), n_theta=24)
    s2 = roche_lc.star(d["r2"], p["j"], ("quadratic", tuple(result["ld2"])), n_theta=24, second=True)
    view.set_system(s1, s2, p["incl"])


def with_system(page, plot_box):
    """plot_box above a "System" panel (hidden until a fit): the view, its view choice and Save picture. The view
    follows the mouse over page.plot (x is the phase)."""
    split = QSplitter(Qt.Vertical, page)
    split.addWidget(plot_box)
    panel = page.system_panel = QWidget(page)
    lay = QVBoxLayout(panel)
    lay.setContentsMargins(0, 0, 0, 0)
    row = QHBoxLayout()
    row.addWidget(QLabel(translate("ModelsSystem", "System"), panel))
    view = page.system = SystemView(panel)
    view.setToolTip(
        translate(
            "ModelsSystem",
            "The fitted stars at the phase under the mouse on the light curve, shaded by their limb-darkened "
            "brightness; drawn on a circular orbit",
        )
    )
    choice = QComboBox(panel)
    choice.addItem(translate("ModelsSystem", "As the observer sees it"), "observer")
    choice.addItem(translate("ModelsSystem", "From above the orbital plane"), "top")
    choice.currentIndexChanged.connect(lambda _i: view.set_view(choice.currentData()))
    choice.setToolTip(translate("ModelsSystem", "Where the system is seen from"))
    row.addWidget(choice, 1)
    save = QPushButton(translate("ModelsSystem", "Save picture…"), panel)
    save.setToolTip(translate("ModelsSystem", "Save the drawing of the system as a PNG picture"))
    save.clicked.connect(lambda: save_picture(page))
    row.addWidget(save)
    lay.addLayout(row)
    lay.addWidget(view, 1)
    split.addWidget(panel)
    split.setSizes([600, 260])
    panel.hide()

    def follow(_text):
        if page.plot.cursor_x is not None and view.stars is not None:
            view.set_phase(page.plot.cursor_x)

    page.plot.cursor_moved.connect(follow)
    return split


def save_picture(page, path=None):
    """The view as it is on screen, as a PNG file."""
    if path is None:
        path, _ = QFileDialog.getSaveFileName(page, "", "system.png", "PNG (*.png)")
    if path and not page.system.grab().save(path):
        page.status.setText(translate("ModelsSystem", "Cannot write {path}").format(path=path))
