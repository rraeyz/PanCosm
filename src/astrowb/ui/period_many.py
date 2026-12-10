"""The Many stars tab of Light curves (plans/period.md PER-17): every light-curve file of a folder searched with
Lomb–Scargle off the interface's thread, a row per star with its folded curve as a small picture; a double-click
opens the star in Period search."""

import threading

import numpy as np
from PySide6.QtCore import QCoreApplication, QObject, QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton, QVBoxLayout, QWidget

from .kit import tokens
from .kit.table_view import DataTable
from .messages import translate as message

translate = QCoreApplication.translate
THUMB = (96, 40)  # the folded curve's picture, pixels
LAZY_FROM = 200  # above this many rows only the rows in view get their picture (drawn as they scroll in)
PICTURE = 1  # the column of the picture


class _Relay(QObject):
    done = Signal(object)  # the batch's rows, sent from the worker thread


def thumbnail(t, y, period, size=THUMB):
    """The curve folded on period as dots on a transparent picture; phase 0 at the first point."""
    w, h = size
    pix = QPixmap(w, h)
    pix.fill(Qt.transparent)
    t, y = np.asarray(t, float), np.asarray(y, float)
    if not (np.isfinite(period) and period > 0 and len(y)):
        return pix
    phase = ((t - t.min()) / period) % 1
    lo, hi = np.percentile(y, [1, 99])
    span = hi - lo or 1.0
    painter = QPainter(pix)
    painter.setPen(QColor(tokens.role("target")))
    painter.drawPoints([QPointF(2 + p * (w - 4), h - 2 - (v - lo) / span * (h - 4))
                        for p, v in zip(phase, np.clip(y, lo, hi), strict=True)])  # fmt: skip
    painter.end()
    return pix


class ManyStarsTab(QWidget):
    def __init__(self, period_page, parent=None):
        super().__init__(parent)
        self.period_page, self.curves, self.rows, self.skipped = period_page, [], [], []
        lay = QVBoxLayout(self)
        self.folder_button = QPushButton(translate("ManyStars", "Folder…"), self)
        self.folder_button.setToolTip(
            translate(
                "ManyStars",
                "Searches every light-curve file of a folder (CSV, AAVSO, ZTF, ASAS-SN, light-curve files), one star "
                "per file, with Lomb–Scargle over the period range of the Period search tab",
            )
        )
        self.folder_button.clicked.connect(self.load_folder)
        lay.addWidget(self.folder_button)
        self.status = QLabel(translate("ManyStars", "Choose a folder of light curves."), self)
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        self.table = DataTable(self)
        self.table.setToolTip(translate("ManyStars", "Double-click a star to open it in the Period search tab"))
        self.table.table.cellDoubleClicked.connect(lambda row, _: self.open_star(row))
        self.table.table.verticalScrollBar().valueChanged.connect(lambda _: self._draw_visible())
        self.table.table.horizontalHeader().sortIndicatorChanged.connect(lambda *_: self._draw_visible())
        lay.addWidget(self.table, 1)
        self._relay = _Relay(self)
        self._relay.done.connect(self.show_rows)

    def load_folder(self, folder=None):
        """folder: given by a test; otherwise (a button click) asked."""
        if not isinstance(folder, str):
            folder = QFileDialog.getExistingDirectory(self, translate("ManyStars", "Folder of light curves"))
        if not folder:
            return
        from ..timeseries.batch import search_all
        from ..timeseries.curve_files import read_folder

        self.curves, self.skipped = read_folder(folder)
        p_min, p_max = self.period_page.p_min.value(), self.period_page.p_max.value()
        self.status.setText(translate("ManyStars", "Searching {n} stars…").format(n=len(self.curves)))
        self.folder_button.setEnabled(False)
        curves, relay = list(self.curves), self._relay

        def work():
            try:
                relay.done.emit(search_all(curves, p_min=p_min, p_max=p_max))
            except Exception as e:  # a star the method cannot take: said, never a crash
                relay.done.emit(e)

        threading.Thread(target=work, daemon=True).start()

    def show_rows(self, rows):
        self.folder_button.setEnabled(True)
        if isinstance(rows, Exception):
            return self.status.setText(message(rows))
        self.rows = rows
        text = translate("ManyStars", "{n} stars searched.").format(n=len(rows))
        for name, why in self.skipped:
            text += "\n" + translate("ManyStars", "Not read: {file}: {reason}").format(file=name, reason=message(why))
        self.status.setText(text)

        def num(v, fmt):
            return format(v, fmt) if np.isfinite(v) else ""

        header = [translate("ManyStars", "Star"), translate("ManyStars", "Folded"),
                  translate("ManyStars", "Period [d]"), translate("ManyStars", "Power"), translate("ManyStars", "FAP"),
                  translate("ManyStars", "Second peak [d]"), translate("ManyStars", "Second / best"),
                  translate("ManyStars", "Points")]  # fmt: skip
        cells = [[r["name"], "", num(r["period"], ".6f"), num(r["power"], ".3f"), num(r["fap"], ".2g"),
                  num(r["second"], ".6f"), num(r["ratio"], ".3f"), r["n"]] for r in rows]  # fmt: skip
        self.table.set_data(header, cells, keys=list(range(len(rows))))
        t = self.table.table
        t.setIconSize(t.iconSize().expandedTo(QPixmap(*THUMB).size()))
        t.verticalHeader().setDefaultSectionSize(THUMB[1] + 4)
        t.setColumnWidth(PICTURE, THUMB[0] + 8)
        self._draw_visible(every=len(rows) <= LAZY_FROM)

    def _draw_visible(self, every=False):
        t = self.table.table
        if not self.rows:
            return
        first, last = max(t.rowAt(0), 0), t.rowAt(t.viewport().height())
        if every or last < 0:  # all rows, or the view ends below the last row (or is not laid out yet)
            last = t.rowCount() - 1 if every else min(first + 50, t.rowCount() - 1)
        for row in range(0 if every else first, last + 1):
            item = t.item(row, PICTURE)
            if item is None or item.data(Qt.DecorationRole) is not None:
                continue
            i = self.table.key(row)
            item.setData(Qt.DecorationRole, thumbnail(self.curves[i][1], self.curves[i][2], self.rows[i]["period"]))

    def open_star(self, row):
        i = self.table.key(row)
        if i is None:
            return
        name, t, y, err = self.curves[i]
        self.period_page.set_light_curve(t, y, name, err=err)
        tabs = self.parent().parent() if self.parent() else None  # the QTabWidget (its stack is the parent)
        if hasattr(tabs, "setCurrentWidget"):
            tabs.setCurrentWidget(self.period_page)
