"""Calibration → Process → Library of masters… (plans/calibration.md CAL-7): the library's masters with their age and
validity, two of them compared (their ratio and the dust shadows that moved), retired or deleted."""

import threading
from datetime import datetime
from pathlib import Path

from astropy.table import Table
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QPushButton

from .kit.dialogs import Dialog
from .kit.table import TableView


class _Relay(QObject):
    done = Signal(object)


class LibraryDialog(Dialog):
    def __init__(self, settings=None, parent=None, folder=None):
        super().__init__(self.tr("Library of masters"), parent, settings, "master_library")
        if folder is None:
            from ..calibration.library_use import library_folder
            from ..settings import Settings

            folder = library_folder(settings if settings is not None else Settings())
        self.folder, self.lib, self.entries = str(folder), None, []
        self.table = TableView(self)
        self.names = (self.tr("Kind"), self.tr("Filter"), self.tr("Exposure (s)"), self.tr("Temperature (°C)"),
                      self.tr("Binning"), self.tr("Read-out"), self.tr("Date"), self.tr("Age (days)"),
                      self.tr("Valid"), self.tr("Retired"), self.tr("File"))  # fmt: skip
        self.dtypes = (str, str, float, float, str, str, str, float, str, str, str)
        self.table.view.selectionModel().selectionChanged.connect(lambda *_: self._enable())
        self.compare_button = QPushButton(self.tr("Compare two…"), self)
        self.compare_button.setToolTip(self.tr("The ratio of two masters of the same kind and size, and the dust "
                                               "shadows that moved between them"))  # fmt: skip
        self.compare_button.clicked.connect(lambda: self.compare())
        self.retire_button = QPushButton(self.tr("Retire"), self)
        self.retire_button.setToolTip(self.tr("Kept on disk, no longer offered for a night without its own masters"))
        self.retire_button.clicked.connect(lambda: self.retire())
        self.delete_button = QPushButton(self.tr("Delete…"), self)
        self.delete_button.setToolTip(self.tr("Removes the file and its entry in the library"))
        self.delete_button.clicked.connect(lambda: self.delete())
        row = QHBoxLayout()
        for b in (self.compare_button, self.retire_button, self.delete_button):
            row.addWidget(b)
        row.addStretch(1)
        from .viewer import ImageViewer

        self.viewer = ImageViewer(self)
        self.viewer.setMinimumSize(320, 240)
        self.stats = QLabel(self)
        self.stats.setWordWrap(True)
        self.note = QLabel(self)
        self.note.setWordWrap(True)
        self.body.addWidget(self.table, 1)
        self.body.addLayout(row)
        for w in (self.note, self.viewer, self.stats):
            self.body.addWidget(w)
        self.refresh()

    def refresh(self):
        from ..calibration.library import _days
        from ..calibration.library_use import open_library

        self.lib = open_library(self.folder)
        self.entries = list(self.lib.entries) if self.lib else []
        now, yes, no = datetime.now().isoformat(), self.tr("yes"), self.tr("no")
        table = Table(names=self.names, dtype=self.dtypes)
        for e in self.entries:
            age = _days(e["date"], now)
            table.add_row([e["kind"], e["filter"], _number(e["exptime"]), _number(e["temperature"]),
                           "×".join(str(b) for b in e["binning"]), e["readout"], e["date"], age,
                           yes if age <= self.lib.valid.get(e["kind"], float("inf")) else no,
                           yes if e["retired"] else no, Path(e["path"]).name])  # fmt: skip
        self.table.set_table(table)
        self.note.setText(
            ""
            if self.lib
            else self.tr(
                "No library of masters at {folder} yet: the masters of a calibration run are "
                "added to it (Settings → Files)."
            ).format(folder=self.folder)  # fmt: skip
        )
        self._enable()

    def _chosen(self):
        return [self.entries[i] for i in self.table.selected_rows()]

    def _enable(self):
        chosen = self._chosen()
        pair = len(chosen) == 2 and all(e[k] == chosen[0][k] for e in chosen for k in ("kind", "shape"))
        self.compare_button.setEnabled(pair)
        self.retire_button.setEnabled(bool(chosen))
        self.delete_button.setEnabled(bool(chosen))

    def compare(self):
        """The two chosen masters divided off the window's thread (the dust search takes a while on a big frame)."""
        chosen = self._chosen()
        if len(chosen) != 2:
            return
        a, b = (e["path"] for e in chosen)
        self.compare_button.setEnabled(False)
        self.note.setText(self.tr("Comparing…"))
        self.relay = _Relay(self)
        self.relay.done.connect(self.show_comparison)
        relay = self.relay

        def work():
            from ..calibration import masters
            from ..calibration.library import compare

            try:
                answer = compare(masters.load(a)[0], masters.load(b)[0])
            except Exception as e:  # noqa: BLE001 - an unreadable file, two sizes: said in the window
                answer = e
            try:
                relay.done.emit(answer)
            except RuntimeError:  # the window was closed meanwhile
                pass

        threading.Thread(target=work, daemon=True).start()

    def show_comparison(self, answer):
        from .messages import translate

        self._enable()
        if isinstance(answer, Exception):
            self.note.setText(translate(answer))
            return
        self.note.setText("")
        self.comparison = answer
        self.viewer.set_image(answer["ratio"].astype("float32"))
        text = self.tr("Ratio: mean {mean:.4f}, median {median:.4f}, std {std:.4f}.").format(
            mean=answer["ratio_mean"], median=answer["ratio_median"], std=answer["ratio_rms"]
        )
        moved = answer["moved_dust"]
        where = ", ".join(f"({d['x']:.0f}, {d['y']:.0f})" for d in moved)
        text += " " + (self.tr("{n} dust shadows moved: {where}.").format(n=len(moved), where=where) if moved
                       else self.tr("No dust shadow moved."))  # fmt: skip
        self.stats.setText(text)

    def retire(self):
        self._change(lambda e: self.lib.retire(e["path"]))

    def delete(self, confirmed=False):
        chosen = self._chosen()
        if not chosen:
            return
        if not confirmed:
            names = ", ".join(Path(e["path"]).name for e in chosen)
            ask = QMessageBox.question(self, self.tr("Delete masters"),
                                       self.tr("Delete {names} from the library and from the disk?").format(
                                           names=names))  # fmt: skip
            if ask != QMessageBox.Yes:
                return
        self._change(lambda e: self.lib.delete(e["path"]))

    def _change(self, act):
        from .messages import translate

        try:
            for e in self._chosen():
                act(e)
        except (OSError, ValueError) as e:
            self.refresh()  # what was done before the error stays shown
            self.note.setText(translate(e))
            return
        self.refresh()


def _number(value):
    return float("nan") if value is None else float(value)
