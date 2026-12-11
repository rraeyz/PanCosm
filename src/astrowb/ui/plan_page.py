"""Plan: observing site, date, targets (SIMBAD or coordinates, optional ephemeris), altitude chart, events."""

from datetime import UTC, datetime

import numpy as np
from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import profiles
from .converter_dialog import converter_button
from .kit.help import help_line
from .kit.table_view import DataTable
from .kit.widgets import _title
from .messages import translate
from .plan_almanac import almanac_label
from .plan_profile_save import with_save_button
from .plot.toolbar import plot_box
from .undo import Undoable, track_typing

AUTO = -13.0  # the UTC offset box's lowest value, shown as "Auto": this computer's time zone
TARGET_COLUMNS = ("name", "ra", "dec", "t0", "period", "duration", "secondary")


def _read_only(parent, header):
    """A DataTable of cells the page fills itself, not editable; returns it and its inner table."""
    frame = DataTable(parent)
    frame.prepare(header)
    frame.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    frame.table.setEditTriggers(QTableWidget.NoEditTriggers)
    return frame, frame.table


class PlanPage(Undoable, QWidget):
    resolve_requested = Signal(str)
    ephemeris_requested = Signal(str)  # name: VSX or NASA Exoplanet Archive
    plan_requested = Signal(dict, str, list, dict)  # site, date (YYYY-MM-DD), targets, params
    schedule_requested = Signal(list)  # blocks for the Observe page
    profile_requested = Signal()  # Settings → Profiles, for a new user without a site

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.init_undo()
        self.settings, self.result = settings, None
        split = QSplitter(Qt.Horizontal, self)
        left = QWidget(self)
        lay = QVBoxLayout(left)
        lay.addWidget(_title(self.tr("Planning"), self))
        from .kit.widgets import StepGuide

        self.guide = StepGuide(
            [
                (
                    self.tr("Set the site and the night"),
                    self.tr("Choose the observatory or type its latitude, longitude and height, and set the date."),
                ),
                (
                    self.tr("Add the targets"),
                    self.tr("Type a name and press Add; for eclipses and transits press Add with ephemeris."),
                ),
                (
                    self.tr("Plan the night: altitude, airmass, the Moon, events"),
                    self.tr("Press Plan the night and look at the visibility chart."),
                ),
                (
                    self.tr("Optional: exposure time"),
                    self.tr("Exposure time… estimates the exposure for a signal-to-noise."),
                ),
                (
                    self.tr("Make a schedule and send it to the Observing window"),
                    self.tr("Press Make a schedule, check it, then Send to the Observing window."),
                ),
            ],
            self,
        )
        lay.addWidget(self.guide)
        self._left, self.stage_boxes = lay, {}
        lay = self._box("site")
        site = profiles.section(self.settings, "site")
        grid = QGridLayout()
        self.site_name = QLineEdit(site["name"], self)
        self.site_name.setPlaceholderText(self.tr("observatory name, e.g. TUG, Roque de los Muchachos"))
        self.site_name.setToolTip(self.tr("Type the name of a known observatory to fill in its position"))
        from PySide6.QtWidgets import QCompleter

        from ..planning.sites import observatories

        completer = QCompleter(sorted(observatories(), key=str.lower), self)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        self.site_name.setCompleter(completer)
        completer.activated.connect(self._known_site)
        self.site_name.editingFinished.connect(lambda: self._known_site(self.site_name.text()))
        self.lat, self.lon, self.height = (
            self._spin(site[k], lo, hi, d)
            for k, lo, hi, d in (("lat", -90, 90, 4), ("lon", -180, 180, 4), ("height", -500, 6000, 0))
        )
        for row, (label, w) in enumerate(
            (
                (self.tr("Site"), self.site_name),
                (self.tr("Latitude (°, N+)"), self.lat),
                (self.tr("Longitude (°, E+)"), self.lon),
                (self.tr("Height (m)"), self.height),
            )
        ):
            grid.addWidget(QLabel(label, self), row, 0)
            grid.addWidget(w, row, 1)
        self.date = QDateEdit(QDate.currentDate(), self)
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("yyyy-MM-dd")
        grid.addWidget(QLabel(self.tr("Night starting on"), self), 4, 0)
        grid.addWidget(self.date, 4, 1)
        self.min_alt = self._spin(site.get("horizon") or 20.0, 0, 80, 0)  # the profile's horizon, when given
        grid.addWidget(QLabel(self.tr("Lowest altitude (°)"), self), 5, 0)
        self.min_alt.setToolTip(
            self.tr(
                "Targets below this altitude count as not observable (trees, buildings, thick air near the horizon)"
            )
        )
        grid.addWidget(with_save_button(self, self.min_alt, "site", "horizon", self.tr("horizon"), "°"), 5, 1)
        self.utc_offset = self._spin(self.settings.get("plan.utc_offset", AUTO), AUTO, 14, 1)
        self.utc_offset.setSingleStep(0.5)
        self.utc_offset.setSpecialValueText(self.tr("Auto"))
        self.utc_offset.setToolTip(
            self.tr(
                "Hours to add to UTC for the local time shown above the chart and in the events (Turkey: 3). Auto: "
                "this computer's time zone on the night's date, summer time included, when it fits the site; for a "
                "site far from it, the hour nearest to its longitude. Type the offset when you know it"
            )
        )
        grid.addWidget(QLabel(self.tr("Local time (hours from UTC)"), self), 6, 0)
        grid.addWidget(self.utc_offset, 6, 1)
        self._site_extras(grid)
        lay.addLayout(grid)

        lay = self._box("targets")
        lay.addWidget(QLabel(self.tr("Targets: name (looked up in SIMBAD), coordinates, or a planet / the Moon"), self))
        row = QHBoxLayout()
        self.target_input = QLineEdit(self)
        self.target_input.setPlaceholderText("HAT-P-32  |  02:04:10 +46:41:16  |  Saturn")
        self.target_input.returnPressed.connect(self._add)
        self.target_input.setToolTip(
            self.tr(
                "A star name (looked up in SIMBAD, needs the internet), coordinates RA Dec, or a planet / the Moon "
                "(followed through the night, works offline); Enter adds it"
            )
        )
        self.add_button = add = QPushButton(self.tr("Add"), self)
        add.clicked.connect(self._add)
        add.setToolTip(
            self.tr(
                "Adds the target with its coordinates only: enough to see when it is high in the sky. Several "
                "targets (stars, planets, the Moon) are drawn together in one chart"
            )
        )
        self.ephemeris_button = ephem = QPushButton(self.tr("Add with ephemeris"), self)
        ephem.setToolTip(
            self.tr(
                "An ephemeris is the timetable of a variable star or planet: the time of one minimum or transit (T0) "
                "and the period, from which every later one is computed. This button adds the target with its "
                "coordinates and its T0, period and duration from VSX (variable stars) or the NASA Exoplanet "
                "Archive; the night plan then lists the eclipses / transits you can observe"
            )
        )
        ephem.clicked.connect(self._add_ephemeris)
        row.addWidget(self.target_input)
        row.addWidget(add)
        row.addWidget(ephem)
        lay.addLayout(row)
        hint = help_line(self.tr("Add: position only. Add with ephemeris: also the times of its eclipses or "
                                 "transits."), "planning-adding-targets", self)  # fmt: skip
        lay.addWidget(hint)
        frame = DataTable(self)
        frame.prepare(
            [
                self.tr("Name"),
                "RA (°)",
                "Dec (°)",
                self.tr("T0 (BJD)"),
                self.tr("Period (d)"),
                self.tr("Duration (d)"),
                self.tr("Secondary"),
            ]
        )
        self.table = frame.table
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.setToolTip(self.tr("Enter T0 and period to list minima / transits of the night."))
        lay.addWidget(frame, 1)
        track_typing(self, self.table, self.tr("type a value"))
        self.remove_button = remove = QPushButton(self.tr("Remove selected"), self)
        remove.clicked.connect(
            lambda: self.edit(self.tr("remove a target"), self.table.removeRow, self.table.currentRow())
        )
        remove.setToolTip(self.tr("Removes the selected target from the list"))
        self.exposure_button = exposure = QPushButton(self.tr("Exposure time…"), self)
        exposure.setToolTip(self.tr("How long to expose for a wanted signal-to-noise, and when a star saturates"))
        exposure.clicked.connect(self.exposure_dialog)
        row = QHBoxLayout()
        for w in (remove, exposure, converter_button(self)):
            row.addWidget(w)
        lay.addLayout(row)
        lay = self._box("night")
        self.plan_button = QPushButton(self.tr("Plan the night"), self)
        self.plan_button.clicked.connect(self._plan)
        self.plan_button.setToolTip(
            self.tr(
                "Altitude of every target through the night with twilight and the Moon, and the minima / "
                "transits that fall in the dark hours"
            )
        )
        lay.addWidget(self.plan_button)
        lay = self._box("schedule")
        row = QHBoxLayout()
        self.schedule_button = QPushButton(self.tr("Make a schedule"), self)
        self.schedule_button.setToolTip(
            self.tr("Eclipses and transits first, then the highest target in each hour of the night")
        )
        self.schedule_button.clicked.connect(self.make_schedule)
        self.send_button = QPushButton(self.tr("Send to the Observing window"), self)
        self.send_button.clicked.connect(lambda: self.schedule_requested.emit(self.blocks))
        self.send_button.clicked.connect(lambda: self.guide.set_state(4, "done"))
        self.send_button.setToolTip(
            self.tr(
                "The schedule becomes the night plan of the Observing window; you still check it and start it there"
            )
        )
        for b in (self.schedule_button, self.send_button):
            b.setEnabled(False)
            row.addWidget(b)
        lay.addLayout(row)
        self.status = QLabel(self)
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        from PySide6.QtWidgets import QScrollArea

        # the fields scroll on their own: on a short window the whole page scrolled and the chart's lower part
        # (below ~20°) was out of sight — the owner thought the chart started at 20°
        scroll = QScrollArea(self)
        scroll.setWidget(left)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(left.sizeHint().width() + 20)
        split.addWidget(scroll)

        right = QSplitter(Qt.Vertical, self)
        box, self.plot = plot_box(self, "plan")
        # always in sight beside the chart, not inside a stage (owner's report 2026-11-27); on the toolbar's
        # own row, so the page needs no more height on a short window
        toolbar = box.layout().takeAt(0).widget()
        chart_row = QHBoxLayout()
        chart_row.addWidget(toolbar, 1)
        chart_row.addWidget(self._more_button())
        box.layout().insertLayout(0, chart_row)
        self.more_button.setEnabled(False)
        right.addWidget(box)
        events, self.events = _read_only(
            self,
            [self.tr("Target"), self.tr("Event"), self.tr("Start (UTC)"), self.tr("Middle (UTC)"),
             self.tr("Middle (local)"), self.tr("End (UTC)"), self.tr("Observable")],
        )  # fmt: skip
        right.addWidget(events)
        schedule, self.schedule_table = _read_only(
            self, [self.tr("Target"), self.tr("Start (UTC)"), self.tr("End (UTC)"), self.tr("Why")]
        )
        schedule.filter.hide()  # a handful of blocks; the window must stay short enough to scroll its fields
        right.addWidget(schedule)
        right.setSizes([700, 120, 100])
        right.setStretchFactor(0, 1)  # the chart takes what the window gives; the tables keep their share
        self.blocks = []
        self._asked = self._planned = []
        split.addWidget(right)
        split.setSizes([430, 800])
        QVBoxLayout(self).addWidget(split)

    def _spin(self, value, lo, hi, decimals):
        w = QDoubleSpinBox(self)
        w.setRange(lo, hi)
        w.setDecimals(decimals)
        w.setValue(value)
        return w

    def site(self):
        return {
            "name": self.site_name.text(),
            "lat": self.lat.value(),
            "lon": self.lon.value(),
            "height": self.height.value(),
        }

    def _add(self):
        text = self.target_input.text().strip()
        if text:
            self.status.setText(self.tr("Looking up {name}…").format(name=text))
            self.resolve_requested.emit(text)

    # --- undo / redo (Edit menu, Ctrl+Z / Ctrl+Y) -----------------------------
    def undo_state(self):
        return tuple(
            (*(self._cell(r, c) for c in range(6)), bool(w and w.isChecked()))
            for r in range(self.table.rowCount())
            for w in [self.table.cellWidget(r, 6)]
        )

    def set_undo_state(self, rows):
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        for row in rows:
            r = self.table.rowCount()
            self.table.insertRow(r)
            for c, text in enumerate(row[:6]):
                self.table.setItem(r, c, QTableWidgetItem(text))
            self._secondary_box(r, row[6])
        self.table.blockSignals(False)

    def _secondary_box(self, r, on):
        check = QCheckBox(self.table)
        check.setChecked(on)
        check.setToolTip(self.tr("Also list the secondary minima (half a period after the primary)"))
        check.toggled.connect(lambda _on: self.record(self.tr("secondary minima"), self._typed_from))
        self.table.setCellWidget(r, 6, check)

    def add_target(self, target: dict):
        self.edit(self.tr("add a target"), self._add_target, target)

    def _add_target(self, target: dict):
        for i in (0, 1):
            self.guide.set_state(i, "done")
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, key in enumerate(TARGET_COLUMNS[:3]):
            value = target[key]
            self.table.setItem(r, c, QTableWidgetItem(f"{value:.5f}" if isinstance(value, float) else str(value)))
        for c, key in zip(range(3, 6), ("t0", "period", "duration"), strict=True):
            value = target.get(key)
            self.table.setItem(r, c, QTableWidgetItem("" if value is None else repr(float(value))))
        self._secondary_box(r, bool(target.get("secondary")))
        self.target_input.clear()
        self.status.setText(self.tr("{name} added ({source}).").format(name=target["name"], source=target["source"]))

    def _add_ephemeris(self):
        name = self.target_input.text().strip()
        if name:
            self.status.setText(self.tr("Looking up {name}…").format(name=name))
            self.ephemeris_requested.emit(name)

    def _cell(self, r, c):
        item = self.table.item(r, c)
        return item.text().strip() if item else ""

    def targets(self):
        out = []
        for r in range(self.table.rowCount()):
            t = {"name": self._cell(r, 0), "ra": float(self._cell(r, 1)), "dec": float(self._cell(r, 2))}
            try:
                if self._cell(r, 3) and self._cell(r, 4):
                    t |= {
                        "t0": float(self._cell(r, 3)),
                        "period": float(self._cell(r, 4)),
                        "t0_text": self._cell(r, 3),
                        "period_text": self._cell(r, 4),
                    }  # σ from the digits (PLN-4)
                    if self._cell(r, 5):
                        t["duration"] = float(self._cell(r, 5))
                    t["secondary"] = self.table.cellWidget(r, 6).isChecked()
            except ValueError:
                msg = self.tr("Row {row}: T0, period and duration must be numbers").format(row=r + 1)
                raise ValueError(msg) from None
            out.append(t)
        return out

    def _plan(self):
        try:
            targets = self.targets()
        except ValueError as e:
            self.status.setText(translate(e))
            return
        profiles.update(self.settings, "site", **self.site())
        self.settings.set("plan.utc_offset", self.utc_offset.value())
        self.status.setText(self.tr("Computing…"))
        self._asked = targets  # becomes _planned when its night is shown: a schedule needs the result's targets
        site = self.site() | ({"horizon": self.horizon} if self.horizon else {})  # PLN-1: trees and roofs
        self.plan_requested.emit(
            site, self.date.date().toString("yyyy-MM-dd"), targets, {"min_alt": self.min_alt.value()}
        )

    def _schedule_summary(self, out):
        """Hours per target, the idle time, and the events the schedule had to leave out (PLN-7)."""
        t = out["totals"]
        hours = ", ".join(f"{k} {v:.1f} h" for k, v in t.items() if k not in ("idle", "overhead"))
        text = self.tr("On target: {hours}; overheads {over:.1f} h; idle {idle:.1f} h.").format(
            hours=hours, over=t.get("overhead", 0.0), idle=t.get("idle", 0.0)
        )
        lost = [c for c in out["conflicts"] if c["lost_to"] and c["lost_to"] != "overhead"]
        if lost:
            text += " " + self.tr("Left out: {events}.").format(
                events=", ".join(
                    self.tr("{name}'s event (held by {other})").format(name=c["name"], other=c["lost_to"]) for c in lost
                )  # fmt: skip
            )
        return text

    def import_targets(self, path=None):
        """Targets from a CSV file, its columns found by their names (PLN-2); a star already in the table is not
        added twice."""
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        from ..planning.target_lists import from_csv

        path = path or QFileDialog.getOpenFileName(self, self.tr("Import targets"), "", "CSV (*.csv *.txt)")[0]
        if not path:
            return []
        try:
            rows, skipped = from_csv(Path(path).read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError) as e:
            self.status.setText(translate(e))
            return []
        added = self._add_list(rows)
        note = self.tr("{n} targets imported.").format(n=len(added))
        if skipped:
            note += " " + self.tr("Rows without a name or position: {rows}.").format(rows=", ".join(map(str, skipped)))
        self.status.setText(note)
        return added

    def _add_list(self, rows):
        from ..planning.target_lists import merge

        try:
            have = self.targets()
        except ValueError:  # a row being typed: compare with the rest by position only
            have = []
        new = merge(have, rows)[len(have) :]  # only the stars not in the table yet
        for t in new:
            self._add_target(t | {"source": "list"})
        return new

    def save_list(self, name=None):
        from PySide6.QtWidgets import QInputDialog

        from ..planning.target_lists import save

        if name is None:
            name, ok = QInputDialog.getText(self, self.tr("Save the target list"), self.tr("Name of the list"))
            if not ok or not name.strip():
                return None
        return save(name.strip(), self.targets())

    def open_list(self, name=None):
        from PySide6.QtWidgets import QInputDialog

        from ..planning.target_lists import load, names

        if name is None:
            known = names()
            if not known:
                self.status.setText(self.tr("No saved target list yet: Targets → Save the list…"))
                return []
            name, ok = QInputDialog.getItem(self, self.tr("Open a target list"), self.tr("List"), known, 0, False)
            if not ok:
                return []
        added = self._add_list(load(name))
        self.status.setText(self.tr("{n} targets from the list {name}.").format(n=len(added), name=name))
        return added

    def _box(self, key):
        """A part of the left column (site, targets, night, schedule) that the Planning window shows as a stage
        (UI-16.8); its layout is returned."""
        box = self.stage_boxes[key] = QWidget(self)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        self._left.addWidget(box, 1 if key == "targets" else 0)  # the target table takes the height
        return lay

    def _site_extras(self, grid):
        """Below the site: the horizon profile button and the night's almanac line (UI-16.8 stage 1)."""
        self.date.setToolTip(self.tr("The evening on which the night begins (local date)"))
        self.height.setToolTip(self.tr("Height above sea level in metres"))
        self.lon.setToolTip(self.tr("Longitude of the site in degrees, east positive (west of Greenwich is negative)"))
        self.lat.setToolTip(self.tr("Latitude of the site in degrees, north positive"))
        grid.addWidget(self._horizon_button(), 7, 0, 1, 2)
        grid.addWidget(almanac_label(self), 8, 0, 1, 2)
        self.site_button = QPushButton(self.tr("Set the site…"), self)
        self.site_button.setToolTip(self.tr("Opens Settings → Profiles, where the site is saved for every window"))
        self.site_button.clicked.connect(self.profile_requested)
        grid.addWidget(self.site_button, 9, 0, 1, 2)

    def _horizon_button(self):
        """The site's horizon profile (PLN-1): a file of azimuth–altitude pairs, kept in the settings."""
        self.horizon = [tuple(p) for p in self.settings.get("plan.horizon", [])]
        self.horizon_button = QPushButton(self)
        self.horizon_button.setToolTip(
            self.tr(
                "A file of azimuth and altitude pairs (trees, roofs, hills): a target behind them counts as not "
                "observable. Cancel the file choice to keep the current one; an empty file clears it"
            )
        )
        self.horizon_button.clicked.connect(lambda: self.load_horizon())
        self._horizon_text()
        return self.horizon_button

    def _horizon_text(self):
        n = len(self.horizon)
        self.horizon_button.setText(
            self.tr("Horizon profile: {n} points…").format(n=n) if n else self.tr("Horizon profile: none…")
        )

    def load_horizon(self, path=None):
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog, QMessageBox

        from ..planning.night import parse_horizon

        kinds = self.tr("Horizon files (*.txt *.hrz *.csv);;All files (*)")
        path = path or QFileDialog.getOpenFileName(self, self.tr("Horizon profile"), "", kinds)[0]
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
            self.horizon = parse_horizon(text) if text.strip() else []
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, self.tr("Horizon profile"), translate(e))
            return
        self.settings.set("plan.horizon", [list(p) for p in self.horizon])
        self._horizon_text()

    def _known_site(self, name):
        """A known observatory's name fills its latitude, longitude and height."""
        from ..planning.sites import find

        where = find(name)
        if where:
            for box, value in zip((self.lat, self.lon, self.height), where, strict=True):
                box.setValue(value)
        return where

    def finder_dialog(self, fetch=None):
        """What can I observe tonight? (PLN-5): transits of known planets in tonight's dark hours; fetch: for tests."""
        from .plan_finder import FinderDialog

        dlg = FinderDialog(self, fetch)
        dlg.show()
        return dlg

    def alerts_dialog(self, fetch=None):
        """Gaia Science Alerts observable tonight (PLN-12); fetch: for tests."""
        from .plan_alerts import AlertsDialog

        dlg = AlertsDialog(self, fetch)
        dlg.show()
        return dlg

    def converter_dialog(self):
        from .converter_dialog import ConverterDialog

        dlg = ConverterDialog(self.settings, self)
        dlg.show()
        return dlg

    def exposure_dialog(self):
        from .exposure_dialog import ExposureDialog

        dlg = ExposureDialog(self.settings, self)
        self.guide.set_state(3, "done")
        dlg.show()
        return dlg

    def make_schedule(self):
        from astropy.time import Time

        from ..planning.schedule import plan

        # PLN-7: two minutes at each change of target (slew, settle, centring) until the equipment profile says
        out = plan(self.result, self._planned, min_alt=max(self.min_alt.value(), 0.0), overheads={"change": 120})
        self.blocks = [b for b in out["blocks"] if b["why"] != "overhead"]  # what Observing runs
        why = {"event": self.tr("eclipse / transit"), "best altitude": self.tr("highest target"),
               "overhead": self.tr("slew, settle, centring")}  # fmt: skip
        self.schedule_table.setRowCount(len(out["blocks"]))
        for r, b in enumerate(out["blocks"]):
            cells = (
                b["name"],
                Time(b["start"], format="jd").iso[:16],
                Time(b["end"], format="jd").iso[:16],
                why[b["why"]],
            )
            for c, text in enumerate(cells):
                self.schedule_table.setItem(r, c, QTableWidgetItem(text))
        self.send_button.setEnabled(bool(self.blocks))
        if not self.blocks:
            self.status.setText(self.tr("No target is high enough during the dark hours."))
        else:
            self.status.setText(self._schedule_summary(out))
        return self.blocks

    def _more_button(self):
        self.more_button = QPushButton(self.tr("More charts…"), self)
        self.more_button.setToolTip(
            self.tr("The Moon's distance from each target and the sky at any hour of the night")
        )
        self.more_button.clicked.connect(self.more_charts)
        return self.more_button

    def more_charts(self):
        from .plan_more import MoreCharts

        jd = np.asarray(self.result["jd"])
        hours = (jd - (np.floor(jd[0] + 0.5) - 0.5)) * 24
        self.more = MoreCharts(self.result, hours, self.local_offset(jd[len(jd) // 2]), self, self.min_alt.value())
        self.more.show()

    def local_offset(self, jd):
        """Hours from UTC to the local time: the typed offset, or this computer's on that date (Auto)."""
        if self.utc_offset.value() > AUTO:
            return self.utc_offset.value()
        zone = profiles.zone_offset(profiles.section(self.settings, "site")["time_zone"], jd)
        if zone is not None:
            return zone
        when = datetime.fromtimestamp((jd - 2440587.5) * 86400, UTC).astimezone()
        own = when.utcoffset().total_seconds() / 3600
        # this computer's zone only when it fits the site (within ~2 h of its solar time); else the site's own
        # nearest hour by longitude — summer time of a far site is then not known, type the offset there
        return own if abs(self.lon.value() / 15 - own) <= 2 else float(round(self.lon.value() / 15))

    def show_night(self, n):
        from astropy.time import Time

        self.result = n
        self._planned, self._asked = self._asked or self._planned, []  # used once: a later failed plan keeps this night
        self.schedule_button.setEnabled(True)
        self.more_button.setEnabled(True)
        self.guide.set_state(2, "done")
        jd = np.asarray(n["jd"])
        midnight = np.floor(jd[0] + 0.5) - 0.5  # 00:00 UTC of the first date (JD days start at noon)
        hours = (jd - midnight) * 24
        from .plan_figures import night_figure

        off = self.local_offset(jd[len(jd) // 2])
        self.plot.set_figure(night_figure(n, hours, off, self.min_alt.value()))

        rows = [(t["name"], e) for t in n["targets"] for e in t["events"]]
        self.events.setRowCount(len(rows))
        kinds = {"primary": self.tr("minimum I / transit"), "secondary": self.tr("minimum II")}

        def fmt(jd_value):
            return Time(jd_value, format="jd").iso[:16] if jd_value else "—"

        def local(jd_value):
            return Time(jd_value + off / 24, format="jd").iso[11:16] if jd_value else "—"

        for r, (name, e) in enumerate(rows):
            for c, v in enumerate(
                (
                    name,
                    kinds[e["kind"]],
                    fmt(e["start"]),
                    fmt(e["mid"]) + _uncertainty(e),
                    local(e["mid"]),
                    fmt(e["end"]),
                    self.tr("yes") if e["full"] else self.tr("partly") if e.get("seen", True) else self.tr("no"),
                )
            ):
                self.events.setItem(r, c, QTableWidgetItem(v))
        dusk = fmt(n["dusk"]) if n["dusk"] else self.tr("no astronomical night")
        self.status.setText(
            self.tr("Astronomical night: {dusk} – {dawn} UTC ({ldusk} – {ldawn} local, UTC{off}); {n} events.").format(
                dusk=dusk,
                dawn=fmt(n["dawn"]) if n["dawn"] else "—",
                ldusk=local(n["dusk"]),
                ldawn=local(n["dawn"]),
                off=f"{off:+g}",
                n=len(rows),
            )
        )


def _uncertainty(event):
    """ " ± 3 min" when the event's time is known that well (PLN-4); "≈" when estimated from the catalogue's digits."""
    s = event.get("sigma_min")
    if s is None:
        return ""
    return f" ±{'≈' if event.get('sigma_estimated') else ''}{s:.1f} min" if s < 10 else f" ±{s:.0f} min"
