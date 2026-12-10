"""Edit the headers of many files… (plans/calibration.md CAL-23): the object's name and position, the times and the
airmass computed for every frame, previewed, written into copies — into the files themselves only after a question
that names how many."""

import threading

from astropy.table import Table
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
)

from .kit.dialogs import Dialog
from .kit.table import TableView


class _Relay(QObject):
    done = Signal(object)


class HeadersDialog(Dialog):
    def __init__(self, settings=None, parent=None):
        super().__init__(self.tr("Edit the headers of many files"), parent, settings, "headers")
        self.paths = []
        pick = QPushButton(self.tr("Choose the files…"), self)
        pick.clicked.connect(lambda: self.choose())
        self.count = QLabel(self.tr("No file chosen"), self)
        row = QHBoxLayout()
        row.addWidget(pick)
        row.addWidget(self.count, 1)
        self.body.addLayout(row)
        form = QFormLayout()
        self.object, self.ra, self.dec = QLineEdit(self), QLineEdit(self), QLineEdit(self)
        self.object.setPlaceholderText(self.tr("empty: left as it is"))
        self.ra.setPlaceholderText(self.tr("e.g. 13:38:48.1 or 204.70"))
        self.dec.setPlaceholderText(self.tr("e.g. -02:01:49 or -2.03"))
        resolve = QPushButton(self.tr("Resolve"), self)
        resolve.setToolTip(self.tr("Look the name up in SIMBAD and fill in the position"))
        resolve.clicked.connect(lambda: self.resolve())
        name_row = QHBoxLayout()
        name_row.addWidget(self.object, 1)
        name_row.addWidget(resolve)
        form.addRow(self.tr("Object (OBJECT)"), name_row)
        form.addRow(self.tr("Right ascension"), self.ra)
        form.addRow(self.tr("Declination"), self.dec)
        self.clock = QDoubleSpinBox(self)
        self.clock.setRange(-86400, 86400)
        self.clock.setDecimals(3)
        self.clock.setSuffix(" s")
        self.clock.setToolTip(self.tr("The camera clock's error, added to every time (e.g. −3600 for a clock left an "
                                      "hour ahead)"))  # fmt: skip
        form.addRow(self.tr("Clock correction"), self.clock)
        self._time_stamp_rows(form)
        self.computed = {}
        boxes = QHBoxLayout()
        for key in ("DATE-AVG", "JD_UTC", "HJD_UTC", "BJD_TDB", "AIRMASS"):
            box = QCheckBox(key, self)
            box.setChecked(key in ("DATE-AVG", "BJD_TDB", "AIRMASS"))
            self.computed[key] = box
            boxes.addWidget(box)
        form.addRow(self.tr("Write"), boxes)
        self.body.addLayout(form)
        self.preview_button = QPushButton(self.tr("Preview"), self)
        self.preview_button.clicked.connect(self.preview)
        self.table = TableView(self)
        self.names = (self.tr("File"), self.tr("Keyword"), self.tr("Now"), self.tr("New"))
        self.table.set_table(Table(names=self.names, dtype=(str,) * 4))
        self.copies_button = QPushButton(self.tr("Write copies…"), self)
        self.copies_button.clicked.connect(lambda: self.write())
        self.inplace_button = QPushButton(self.tr("Write into the files…"), self)
        self.inplace_button.clicked.connect(lambda: self.write(in_place=True))
        self.note = QLabel(self)
        self.note.setWordWrap(True)
        for w in (self.preview_button, self.table, self.copies_button, self.inplace_button, self.note):
            self.body.addWidget(w)

    def _time_stamp_rows(self, form):
        self.stamp = QComboBox(self)
        for text, value in ((self.tr("start"), "start"), (self.tr("middle"), "middle"), (self.tr("end"), "end")):
            self.stamp.addItem(text, value)
        self.stamp.setToolTip(self.tr("What the camera software's DATE-OBS marks; the mid-exposure time follows"))
        form.addRow(self.tr("DATE-OBS marks the exposure's"), self.stamp)
        self.fix_date_obs = QCheckBox(self.tr("Correct DATE-OBS to the exposure's start"), self)
        self.fix_date_obs.setToolTip(self.tr("The old value is kept in a HISTORY line"))
        form.addRow("", self.fix_date_obs)

    def resolve(self):
        """The typed name's position from SIMBAD (or the targets cache), looked up off the window's thread."""
        from ..settings import config_dir

        name, cache = self.object.text().strip(), config_dir() / "targets.json"
        if not name:
            self.note.setText(self.tr("Type the object's name first."))
            return
        self.note.setText(self.tr("Asking SIMBAD…"))
        self.relay = _Relay(self)
        self.relay.done.connect(self.show_position)
        relay = self.relay

        def work():
            from ..planning.targets import Resolver

            try:
                answer = Resolver(cache).resolve(name)
            except Exception as e:  # noqa: BLE001 - unknown name, the network: said in the window
                answer = e
            try:
                relay.done.emit(answer)
            except RuntimeError:  # the window was closed meanwhile
                pass

        threading.Thread(target=work, daemon=True).start()

    def show_position(self, answer):
        from .messages import translate

        if isinstance(answer, Exception):
            self.note.setText(translate(answer))
            return
        self.ra.setText(f"{answer.ra:.6f}")
        self.dec.setText(f"{answer.dec:.6f}")
        self.note.setText(self.tr("Position from {source}.").format(source=answer.source))

    def choose(self, paths=None):
        if paths is None:
            paths = QFileDialog.getOpenFileNames(self, self.tr("Choose the files"), "", "FITS (*.fits *.fit *.fts)")[0]
        self.paths = list(paths)
        self.count.setText(self.tr("{n} files").format(n=len(self.paths)))

    def rules(self):
        from ..planning.target_lists import _angle

        rules = {"computed": [k for k, b in self.computed.items() if b.isChecked()],
                 "clock_offset_s": self.clock.value(), "set": {}, "time_stamp": self.stamp.currentData(),
                 "correct_date_obs": self.fix_date_obs.isChecked()}  # fmt: skip
        if self.object.text().strip():
            rules["set"]["OBJECT"] = self.object.text().strip()
        ra, dec = self.ra.text().strip(), self.dec.text().strip()
        if ra and dec:
            ra_deg = _angle(ra, hours=":" in ra or " " in ra or "h" in ra)
            rules["target"] = {"ra": ra_deg, "dec": _angle(dec, hours=False)}
            rules["set"] |= {"RA": round(ra_deg, 6), "DEC": round(rules["target"]["dec"], 6)}
        return rules

    def preview(self):
        from ..calibration.headers import preview
        from .messages import translate

        try:
            rows = preview(self.paths, self.rules())
        except (OSError, ValueError, KeyError) as e:
            self.note.setText(translate(e))
            return []
        shown = [["" if row[k] is None else str(row[k]) for k in ("file", "key", "old", "new")] for row in rows[:500]]
        self.table.set_table(
            Table(rows=shown, names=self.names) if shown else Table(names=self.names, dtype=(str,) * 4)
        )
        self.note.setText(self.tr("{n} changes in {m} files.").format(n=len(rows), m=len(self.paths)))
        return rows

    def write(self, in_place=False, out_dir=None, confirmed=False):
        from ..calibration.headers import apply
        from .messages import translate

        if not self.paths:
            return []
        if in_place and not confirmed:
            ask = QMessageBox.question(self, self.tr("Write into the files"),
                                       self.tr("Change the headers of {n} files themselves? The old values are not "
                                               "kept.").format(n=len(self.paths)))  # fmt: skip
            if ask != QMessageBox.Yes:
                return []
        if not in_place and out_dir is None:
            out_dir = QFileDialog.getExistingDirectory(self, self.tr("Folder for the copies"))
            if not out_dir:
                return []
        try:
            written = apply(self.paths, self.rules(), out_dir, in_place)
        except (OSError, ValueError, KeyError) as e:
            self.note.setText(translate(e))
            return []
        self.note.setText(self.tr("{n} files written.").format(n=len(written)))
        return written
