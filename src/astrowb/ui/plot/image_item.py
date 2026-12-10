"""The "image" series kind of plot/spec.py drawn by PlotView: a map on an even grid (a time–frequency map, PER-9)."""

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF


def image_item(x, y, values, cmap):
    """An ImageItem whose pixels are centred on the grid x (n) × y (m) holding values (m × n); NaN pixels clear."""
    v = np.asarray(values, float)
    finite = v[np.isfinite(v)]
    levels = (finite.min(), finite.max()) if finite.size else (0.0, 1.0)
    item = pg.ImageItem(axisOrder="row-major")
    item.setImage(v, levels=levels, lut=cmap.getLookupTable(nPts=256))
    dx = (x[-1] - x[0]) / (len(x) - 1) if len(x) > 1 else 1.0
    dy = (y[-1] - y[0]) / (len(y) - 1) if len(y) > 1 else 1.0
    item.setRect(QRectF(x[0] - dx / 2, y[0] - dy / 2, dx * len(x), dy * len(y)))
    return item
