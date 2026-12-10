"""The Period search page: light curve, cleaning, periodograms and the folded curve."""

from pathlib import Path

import numpy as np
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from .fold_controls import colourbar_label, fold_key, folded_series
from .kit import tokens
from .kit.widgets import StepGuide
from .messages import save_failed, translate
from .period_window import window_checkbox, window_series
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec
from .undo import Undoable


class PeriodPage(Undoable, QWidget):
    _selection = []  # indices a lasso enclosed; replaced (never changed in place) by _lassoed and delete_points
    _back = []  # indices into left_out a lasso enclosed: what Delete brings back
    left_out = []  # [(time, flux, err or None)] the user left out: hollow markers on the plot (UI-10)
    upper = ([], [])  # a survey's upper limits (time, relative flux): drawn, never searched (PER-1 item 3)
    """Period search on a light curve (from the Photometry window or a CSV file) and phase folding."""

    search_requested = Signal(list, list, dict)  # time, flux, params
    archive_requested = Signal(str, str)  # target, mission
    products_requested = Signal(str, str)  # target, mission: the table of MAST's light curves first (PER-7)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_undo()
        self.time, self.flux, self.best, self.periodogram = None, None, None, None
        self.err = None  # the points' errors when the light curve has them (error bars, weights of the search)
        split = QSplitter(Qt.Horizontal, self)
        left = QWidget(self)
        lay = QVBoxLayout(left)
        self.guide = StepGuide(
            [
                (
                    self.tr("Get a light curve: from the Photometry window, a CSV file or an archive"),
                    self.tr(
                        "Load a CSV file, or type the star's name, choose the archive (TESS, Kepler, K2, ZTF, AAVSO) "
                        "and press Download. A light curve measured in the Photometry window arrives here by itself."
                    ),
                ),
                (
                    self.tr("Clean it if needed: outliers, bad points, binning"),
                    self.tr(
                        "Remove outliers (σ) or Delete points by clicking; Bin in time for dense data. Skip this "
                        "when the curve looks clean."
                    ),
                ),
                (
                    self.tr("Search for the period"),
                    self.tr(
                        "Choose the method (Lomb–Scargle for pulsating stars, BLS for transits and Algol-type "
                        "eclipses, PDM or ANOVA for any shape) and the period range, then press Search."
                    ),
                ),
                (
                    self.tr("Check the periodogram and the folded light curve"),
                    self.tr(
                        "A right period gives a clean fold. For an eclipsing binary the true period is often twice "
                        "the strongest Lomb–Scargle peak; check the aliases too. Then go on to Frequency analysis or "
                        "the O-C diagram."
                    ),
                ),
            ],
            self,
        )
        lay.addWidget(self.guide)
        self.source = QLabel(
            self.tr("No light curve yet: measure one in the Photometry window or load a CSV file."), self
        )
        self.source.setWordWrap(True)
        lay.addWidget(self.source)
        load = self.load_button = QPushButton(self.tr("Load CSV / AAVSO / ZTF / ASAS-SN…"), self)
        load.setToolTip(
            self.tr(
                "Any table with a time column and a brightness column; files downloaded from AAVSO, ZTF and"
                " ASAS-SN are recognised"
            )
        )
        load.clicked.connect(self._load)
        save = self.save_button = QPushButton(self.tr("Save light curve (CSV)…"), self)
        save.setToolTip(
            self.tr(
                "The light curve as shown (downloaded, edited) in a CSV file: open it in the Models window "
                "or in another program"
            )
        )
        save.clicked.connect(self._save)
        lay.addWidget(load)  # one under the other: side by side they kept the column wider than a small window
        lay.addWidget(save)
        row = QHBoxLayout()
        self.archive_target = QLineEdit(self)
        self.archive_target.setPlaceholderText(self.tr("star name, e.g. AI Dra or TIC 12345678"))
        self.archive_target.setToolTip(
            self.tr("The star's name or catalogue number as the archive knows it; Enter starts the download")
        )
        self.mission = QComboBox(self)
        self.mission.addItems(("TESS", "Kepler", "K2", "ZTF", "AAVSO"))
        self.mission.setToolTip(self.tr("The archive to download the light curve from"))
        fetch = self.fetch_button = QPushButton(self.tr("Download"), self)
        fetch.setToolTip(
            self.tr("TESS / Kepler / K2 from MAST, ZTF from IRSA, AAVSO observations (needs the internet)")
        )
        fetch.clicked.connect(self._fetch)
        self.archive_target.returnPressed.connect(self._fetch)
        for w in (self.archive_target, self.mission, fetch):
            row.addWidget(w)
        self._archive_rows(lay, row)
        grid = QGridLayout()
        self.method = QComboBox(self)
        self.method.addItem(self.tr("Lomb–Scargle (pulsating stars)"), "lomb-scargle")
        self.method.addItem(self.tr("BLS (transits, Algol-type eclipses)"), "bls")
        self.method.addItem(self.tr("PDM (any shape)"), "pdm")
        self.method.addItem(self.tr("ANOVA (multi-harmonic, any smooth shape)"), "anova")
        for i, about in enumerate(
            (
                self.tr("Fits a sine wave at every trial period; the power is the share of the variance the sine "
                        "explains (Lomb 1976, Scargle 1982)."),
                self.tr("Fits a box-shaped dip (depth, duration, phase) at every trial period (Kovács, Zucker & "
                        "Mazeh 2002)."),
                self.tr("Folds the data on every trial period and compares the scatter inside phase bins with the "
                        "total scatter (Stellingwerf 1978)."),
                self.tr("Fits a Fourier series of two harmonics at every trial period; the F statistic of that fit "
                        "(Schwarzenberg-Czerny 1996)."),
            )
        ):  # fmt: skip
            self.method.setItemData(i, about, Qt.ToolTipRole)
        self.method.setToolTip(
            self.tr(
                "Lomb–Scargle: sine-like curves (pulsations, spots); BLS: short, box-shaped dips; PDM and "
                "ANOVA: curves of any shape, e.g. eclipsing binaries with two minima. The formulas: Guide, "
                "Mathematics of the methods"
            )
        )
        self.p_min, self.p_max = QDoubleSpinBox(self), QDoubleSpinBox(self)
        for w, v in ((self.p_min, 0.05), (self.p_max, 10.0)):
            w.setDecimals(4)
            w.setRange(0.001, 10000)
            w.setValue(v)
        grid.addWidget(QLabel(self.tr("Method"), self), 0, 0)
        grid.addWidget(self.method, 0, 1)
        grid.addWidget(QLabel(self.tr("Shortest period (d)"), self), 1, 0)
        grid.addWidget(self.p_min, 1, 1)
        self.p_min.setToolTip(
            self.tr("Shortest period searched; shorter than twice the time between points cannot be found")
        )
        grid.addWidget(QLabel(self.tr("Longest period (d)"), self), 2, 0)
        grid.addWidget(self.p_max, 2, 1)
        self.p_max.setToolTip(self.tr("Longest period searched; the data should cover at least two cycles of it"))
        from PySide6.QtWidgets import QSpinBox

        self.phase_bins = QSpinBox(self)
        self.phase_bins.setRange(0, 1000)
        self.phase_bins.setValue(0)
        self.phase_bins.setSpecialValueText(self.tr("off"))
        self.phase_bins.setToolTip(self.tr("Mean curve in this many phase bins on the folded plot"))
        self.phase_bins.valueChanged.connect(lambda _: self.best and self._plot_phase())
        grid.addWidget(QLabel(self.tr("Phase bins"), self), 3, 0)
        grid.addWidget(self.phase_bins, 3, 1)
        lay.addLayout(grid)
        edit = QGridLayout()
        self.clip_sigma = QDoubleSpinBox(self)
        self.clip_sigma.setRange(1.0, 20.0)
        self.clip_sigma.setValue(4.0)
        self.clip_sigma.setToolTip(self.tr("Limit in standard deviations for Remove outliers"))
        clip = self.clip_button = QPushButton(self.tr("Remove outliers (σ)"), self)
        clip.clicked.connect(lambda: self.edit(self.tr("remove outliers"), self._clip))
        clip.setToolTip(
            self.tr(
                "Removes points further than this many standard deviations from the median of their "
                "neighbours in time (cosmic rays, bad frames); Ctrl+Z brings them back"
            )
        )
        self.bin_minutes = QDoubleSpinBox(self)
        self.bin_minutes.setRange(0.1, 10000)
        self.bin_minutes.setValue(5.0)
        self.bin_minutes.setToolTip(self.tr("Length of a time bin in minutes for Bin in time"))
        binb = self.bin_button = QPushButton(self.tr("Bin in time (min)"), self)
        binb.clicked.connect(lambda: self.edit(self.tr("bin in time"), self._bin))
        binb.setToolTip(
            self.tr(
                "Averages the points in time bins of this length: less noise, fewer points; keep the bins "
                "much shorter than an eclipse"
            )
        )
        self.delete_mode = QPushButton(self.tr("Delete points by clicking"), self)
        self.delete_mode.setCheckable(True)
        self.delete_mode.setToolTip(
            self.tr("Click a point on the light-curve plot to leave it out; click a hollow point to bring it back")
        )
        units = self.units_button = QPushButton(self.tr("Flux ↔ magnitude"), self)
        units.clicked.connect(lambda: self.edit(self.tr("flux / magnitude"), self._convert))
        units.setToolTip(self.tr("Converts relative flux to magnitudes (−2.5 log) or back"))
        undo = self.undo_button = QPushButton(self.tr("Undo edits"), self)
        undo.clicked.connect(lambda: self.edit(self.tr("undo edits"), self._undo))
        undo.setToolTip(self.tr("Back to the light curve as it was loaded (Ctrl+Z takes back one step at a time)"))
        edit.addWidget(clip, 0, 0)
        edit.addWidget(self.clip_sigma, 0, 1)
        edit.addWidget(binb, 1, 0)
        edit.addWidget(self.bin_minutes, 1, 1)
        edit.addWidget(self.delete_mode, 2, 0)
        edit.addWidget(units, 2, 1)
        edit.addWidget(undo, 3, 0)
        lay.addLayout(edit)
        self.search_button = QPushButton(self.tr("Search"), self)
        self.search_button.setEnabled(False)
        self.search_button.clicked.connect(self._search)
        self.search_button.setToolTip(
            self.tr(
                "Computes the periodogram between the shortest and longest period and folds the curve on "
                "the best period; check the folded plot by eye"
            )
        )
        lay.addWidget(self.search_button)
        self.result = QLabel(self)
        self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.result)
        lay.addStretch(1)
        split.addWidget(left)
        split.addWidget(self._plot_box())
        split.setSizes([380, 800])
        QVBoxLayout(self).addWidget(split)
        self.original, self.magnitudes = None, False

    def _fetch(self):
        if self.archive_target.text().strip():
            source = {"ZTF": "IRSA", "AAVSO": "AAVSO"}.get(self.mission.currentText(), "MAST")
            self.source.setText(self.tr("Downloading from {source}…").format(source=source))
            self.archive_requested.emit(self.archive_target.text().strip(), self.mission.currentText())

    def _archive_rows(self, lay, row):
        """The archive row and, under it (beside it the column grew too wide), the Choose button."""
        lay.addLayout(row)
        choose = self.choose_button = QPushButton(self.tr("Choose…"), self)
        choose.setToolTip(
            self.tr("TESS / Kepler / K2: the light curves MAST has, to choose one per sector, the flux and the flags")
        )
        choose.clicked.connect(self._choose)
        self.mission.currentTextChanged.connect(lambda m: choose.setEnabled(m in ("TESS", "Kepler", "K2")))
        lay.addWidget(choose)

    def _choose(self):
        if self.archive_target.text().strip() and self.choose_button.isEnabled():
            self.products_requested.emit(self.archive_target.text().strip(), self.mission.currentText())

    def undo_state(self):
        return {
            "time": self.time,
            "flux": self.flux,
            "err": self.err,
            "mag": self.magnitudes,
            "source": self.source.text(),
            "left_out": list(self.left_out),
        }

    def set_undo_state(self, st):
        self.time, self.flux, self.magnitudes = st["time"], st["flux"], st["mag"]
        self.err = st.get("err")
        self.left_out = list(st.get("left_out", []))
        self.source.setText(st["source"])
        self.search_button.setEnabled(bool(self.time) and len(self.time) > 10)
        self._plot_light_curve()

    def set_light_curve(self, time, flux, label, keep_original=False, err=None):
        """err: the points' errors (same units as flux), drawn as error bars and used as weights by Lomb–Scargle and
        BLS; None when the source has none."""
        self.time, self.flux = list(time), list(flux)
        ok = err is not None and len(err) == len(self.time) and np.all(np.isfinite(np.asarray(err, float)))
        self.err = [float(e) for e in err] if ok and np.all(np.asarray(err, float) > 0) else None
        if not keep_original:
            self.undo_stack.clear()  # another star: the edits of the last one do not apply
            self.left_out, self.upper = [], ([], [])
            self.original, self.magnitudes, self.label = (self.time, self.flux, self.err), False, label
            self.best = None  # a new star: the old period does not apply
            self.guide.reset()
        self.guide.set_state(0, "done")
        if keep_original:
            self.guide.set_state(1, "done")
        self.source.setText(self.tr("{n} points from {source}").format(n=len(self.time), source=label))
        self.search_button.setEnabled(len(self.time) > 10)
        self._plot_light_curve()

    def set_survey_curve(self, lc, label, notes=()):
        """A survey light curve (surveys.to_light_curve); its upper limits are drawn beside the points, not searched."""
        self.set_light_curve(lc["time"], lc["rel_flux"], label, err=lc.get("rel_flux_err"))
        limits = lc.get("upper_limits")
        self.upper = (list(limits["time"]), list(limits["rel_flux"])) if limits else ([], [])
        self._plot_light_curve()
        self.say_time_notes(lc.get("warnings", []) + list(notes))

    def _upper_series(self, to_x):
        """The upper limits as downward triangles, in the current unit; not part of the data, so not searched."""
        if not self.upper[0]:
            return []
        from ..core.units import flux_to_mag

        y = flux_to_mag(self.upper[1]) if self.magnitudes else np.asarray(self.upper[1], float)
        name = self.tr("upper limits")
        return [
            SeriesSpec(
                name, to_x(np.asarray(self.upper[0], float)), y, symbol="v", size=6, colour=tokens.role("rejected")
            )
        ]

    def say_time_notes(self, notes):
        """Engine notes on the times (kept in their standard, HJD taken as UTC) under the source line."""
        for note in notes:
            note = translate(note)
            self.source.setText(self.source.text() + "\n⚠ " + note[:1].upper() + note[1:])

    def _edited(self, t, y, what, err=None):
        e = None if err is None else np.asarray(err).tolist()
        self.set_light_curve(np.asarray(t).tolist(), np.asarray(y).tolist(), f"{self.label}, {what}", True, e)

    def _errs(self, idx=None):
        """The errors (of the points idx), or None."""
        if self.err is None:
            return None
        e = np.asarray(self.err, float)
        return e if idx is None else e[idx]

    def _clip(self):
        if self.time:
            keep = fourier_edit().sigma_clip(self.flux, self.clip_sigma.value(), self.time, self.best)
            t, y = np.asarray(self.time)[keep], np.asarray(self.flux)[keep]
            self._edited(t, y, self.tr("outliers removed"), self._errs(keep))

    def _bin(self):
        if self.time:
            self.left_out = []  # single points do not belong in a binned curve (one undo step with the binning)
            binned = fourier_edit().bin_time(self.time, self.flux, self.bin_minutes.value() / 1440, self._errs())
            self._edited(*binned[:2], self.tr("binned"), binned[2] if len(binned) > 2 else None)

    def _convert(self):
        if self.time:
            from ..core.units import flux_to_mag, mag_to_flux

            y = np.asarray(self.flux, float)
            out = np.asarray([p[1] for p in self.left_out], float)
            if not self.magnitudes and (np.any(y <= 0) or np.any(out <= 0)):
                self.source.setText(self.tr("Fluxes must be positive to convert to magnitudes."))
                return
            e = self._errs()
            self.magnitudes = not self.magnitudes
            convert = flux_to_mag if self.magnitudes else mag_to_flux  # σm = 1.0857 σF / F, and back
            y, e = convert(y, e) if e is not None else (convert(y), None)
            self.left_out = [  # the left-out points change units with the rest
                (t, float(convert(f)), None if pe is None else float(convert(f, pe)[1])) for t, f, pe in self.left_out
            ]
            self._edited(self.time, y, self.tr("magnitudes") if self.magnitudes else self.tr("flux"), e)

    def _undo(self):
        if self.original:
            self.magnitudes, self.left_out = False, []
            t, y, e = self.original
            self.set_light_curve(t, y, self.label, True, e)

    def _plot_box(self):
        from .plot.toolbar import plot_box  # pyqtgraph is imported when a plot is first needed

        box, self.plot = plot_box(self, "period")
        window_checkbox(self, box.layout().itemAt(0).widget().layout())  # PER-4: on the plot's toolbar row
        self.plot.point_clicked.connect(self._picked)
        self.plot.points_selected.connect(self._lassoed)
        self.plot.key_pressed.connect(self._plot_key)
        self.plot.installEventFilter(self)  # ← → step to the neighbouring peaks
        return box

    def _picked(self, name, i):
        """A click on a point: on the periodogram it folds at that peak (UI-16.4); in delete mode on the data it
        removes the point."""
        if name == self.tr("Power"):
            if not self.delete_mode.isChecked():
                self.fold_at(self.periodogram["periods"][i])
        elif name == self._out_name() and self.delete_mode.isChecked():
            self.bring_back([i])
        elif self.delete_mode.isChecked() and self.time:
            self.delete_points([i])

    def _lassoed(self, name, ids):
        """The points of the data a lasso (L + drag) enclosed: what Delete then leaves out."""
        if name == self._out_name():
            self._back = list(ids)
        elif name == self._data_name():
            self._selection = list(ids)

    def _data_name(self):
        return self.tr("Magnitude") if self.magnitudes else self.tr("Relative flux")

    def _plot_key(self, key, _x):
        """Delete over the plot leaves out the lassoed points, else the data point under the cursor (undoable)."""
        hit = self.plot.hit
        ids = self._selection or ([hit[1]] if hit and hit[0] == self._data_name() else [])
        back = self._back or ([hit[1]] if hit and hit[0] == self._out_name() else [])
        if key == "delete" and self.time and ids:
            self.delete_points(ids)
        elif key == "delete" and back:
            self.bring_back(back)

    def _out_name(self):
        return self.tr("Left out")

    def delete_points(self, ids):
        """Leave out the data points with these indices: one undo step, the page's own edit path; they stay on the
        plot as hollow markers (when "Show left-out points" is on) and bring_back puts them back."""
        self._selection = []
        t, y = np.asarray(self.time), np.asarray(self.flux)
        e = None if self.err is None else np.asarray(self.err)
        gone = [(float(t[i]), float(y[i]), None if e is None else float(e[i])) for i in ids]
        e = None if e is None else np.delete(e, ids)
        what = self.tr("points deleted")
        self.edit(self.tr("delete a point"), self._leave, self.left_out + gone, np.delete(t, ids), np.delete(y, ids),
                  what, e)  # fmt: skip

    def _leave(self, left_out, *edited):
        self.left_out = left_out
        self._edited(*edited)

    def bring_back(self, ids):
        """Put the left-out points with these indices (into left_out) back into the data, in time order (undoable)."""
        self._back, ids = [], set(ids)
        back = [p for i, p in enumerate(self.left_out) if i in ids]
        rest = [p for i, p in enumerate(self.left_out) if i not in ids]
        t = np.concatenate([self.time, [p[0] for p in back]])
        order = np.argsort(t, kind="stable")
        y = np.concatenate([self.flux, [p[1] for p in back]])[order]
        e = None if self.err is None else np.concatenate([self.err, [p[2] for p in back]])[order]
        self.edit(self.tr("bring back points"), self._leave, rest, t[order], y, self.tr("points brought back"), e)

    def _left_out_series(self, to_x):
        """The left-out points, hollow and pickable (a click in delete mode, or Delete, brings them back)."""
        if not self.left_out:
            return []
        t, y = np.array([p[0] for p in self.left_out]), [p[1] for p in self.left_out]
        colour = tokens.role("rejected")
        return [SeriesSpec(self._out_name(), to_x(t), y, colour=colour, size=5, pickable=True, left_out=True)]

    def fold_at(self, period):
        """Fold at the highest peak within 3 % of the period clicked on."""
        p, power = np.asarray(self.periodogram["periods"], float), np.asarray(self.periodogram["power"], float)
        near = np.abs(np.log(p / period)) < 0.03
        if not near.any():
            return None
        self.best = float(p[near][np.argmax(power[near])])
        self.result.setText(self.tr("Folded at {p:.6f} d (clicked peak).").format(p=self.best))
        self._plot_phase()
        return self.best

    def eventFilter(self, obj, event):
        if obj is self.plot and event.type() == QEvent.KeyPress and self.best:
            if fold_key(self, event.key(), event.modifiers()):  # ← → 2 H 3 (PER-5)
                return True
        return super().eventFilter(obj, event)

    def fold_times(self, factor):
        """Fold at factor × the current period (twice or half: the commonest alias of an eclipsing binary)."""
        self.best *= factor
        self.result.setText(self.tr("Folded at {p:.6f} d.").format(p=self.best))
        self._plot_phase()
        return self.best

    def step_peak(self, direction):
        """Fold at the next peak of the periodogram towards longer (+1) or shorter (−1) periods."""
        p, power = np.asarray(self.periodogram["periods"], float), np.asarray(self.periodogram["power"], float)
        if len(p) < 3:
            return None
        order = np.argsort(p)
        p, power = p[order], power[order]
        peaks = np.flatnonzero((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:])) + 1
        side = peaks[p[peaks] > self.best * 1.0001] if direction > 0 else peaks[p[peaks] < self.best / 1.0001][::-1]
        if not len(side):
            return None
        self.best = float(p[side[0]])
        self.result.setText(self.tr("Folded at {p:.6f} d (clicked peak).").format(p=self.best))
        self._plot_phase()
        return self.best

    def _t0(self):
        if getattr(self, "fold_t0", None) and self.fold_t0[0] is self.original:  # the Fold stage's T0 choice
            return self.fold_t0[1]
        t, f = np.asarray(self.time), np.asarray(self.flux)
        return t[np.argmax(f) if self.magnitudes else np.argmin(f)]

    def _data_series(self, x, alpha, size):
        """The light curve's points against x, with error bars when there are errors; clickable (delete mode)."""
        return SeriesSpec(
            self._data_name(),
            x,
            self.flux,
            yerr=self.err,
            alpha=alpha,
            size=size,
            pickable=True,
        )

    def _draw(self, panels):
        """panels: [(x axis, series, y axis or None for the flux axis)]; magnitudes run upwards-down."""
        flux_axis = AxisSpec(
            self.tr("Magnitude") if self.magnitudes else self.tr("Relative flux"), invert=self.magnitudes
        )
        panels = [PanelSpec(x, y or flux_axis, series, colourbar=colourbar_label(series)) for x, series, y in panels]
        figure = FigureSpec(panels, shared_x=False)
        self.plot.set_figure(figure)

    def _plot_light_curve(self):
        if self.best:
            return self._plot_phase()
        t = np.asarray(self.time)
        ref = float(np.floor(t.min())) if t.size and t.min() > 1000 else 0.0  # JD: "+2.46e6" says nothing
        label = self.tr("Time − {t:.0f} (d)").format(t=ref) if ref else self.tr("Time (d)")
        lc = [self._data_series(t - ref, 0.8, 4), *self._left_out_series(lambda x: x - ref)]
        lc += self._upper_series(lambda x: x - ref)
        self._draw([(AxisSpec(label), lc, None)])

    def _load(self, path=None):
        """path: a file opened from the window's File menu or dropped on it; otherwise (a button click) asked."""
        if not isinstance(path, str):
            path, _ = QFileDialog.getOpenFileName(
                self, self.tr("Load light curve"), "", "CSV (*.csv *.txt *.dat);;Light-curve file (*.lc.ecsv *.ecsv)"
            )
        if not path:
            return
        from ..photometry import lcfile
        from ..timeseries import surveys

        if lcfile.is_lcfile(path):
            try:
                t, flux, err, whole = lcfile.series(path)
            except (OSError, ValueError, KeyError) as e:
                self.source.setText(
                    self.tr("Cannot read {file}: {error}").format(file=Path(path).name, error=translate(e))
                )
                return
            self.set_light_curve(t, flux, Path(path).name, err=err)
            standard = whole.get("time_scale")  # photometry: BJD_TDB whenever the star's place was known
            return self.say_time_notes(
                [surveys.KEPT.format(standard=standard)] if standard not in (None, "BJD_TDB") else []
            )

        try:
            rows = surveys.parse(Path(path).read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError, UnicodeError):
            rows = []
        if len(rows) >= 3:  # a survey or database export: one band, magnitudes as relative flux
            try:
                lc = surveys.to_light_curve(rows)
                text = Path(path).read_text(encoding="utf-8", errors="replace")
                return self.set_survey_curve(
                    lc, f"{Path(path).name} ({lc['band']})", surveys.hjd_notes(text, lc["time"])
                )
            except ValueError:
                pass  # not enough points in one band: read it as a plain table
        try:
            data = np.genfromtxt(
                path,
                delimiter="," if path.endswith(".csv") else None,
                names=None,
                skip_header=1 if not Path(path).read_text().lstrip()[:1].isdigit() else 0,
            )
            err = data[:, 2] if data.ndim == 2 and data.shape[1] >= 3 else None  # a third column: the errors
            self.set_light_curve(data[:, 0], data[:, 1], Path(path).name, err=err)
        except (OSError, ValueError, IndexError) as e:
            self.source.setText(self.tr("Cannot read {file}: {error}").format(file=Path(path).name, error=translate(e)))

    def save_csv(self, path):
        """Time and flux (or magnitude) columns that the Orbits & models page reads back."""
        column = "mag" if self.magnitudes else "rel_flux"
        if self.err is not None:
            rows = "\n".join(f"{t:.7f},{y:.7g},{e:.3g}" for t, y, e in zip(self.time, self.flux, self.err, strict=True))
            Path(path).write_text(f"time,{column},{column}_err\n{rows}\n", encoding="utf-8")
            return
        rows = "\n".join(f"{t:.7f},{y:.7g}" for t, y in zip(self.time, self.flux, strict=True))
        Path(path).write_text(f"time,{column}\n{rows}\n", encoding="utf-8")

    def _save(self):
        if not self.time:
            self.source.setText(self.tr("No light curve to save yet."))
            return
        name = "".join(c if c.isalnum() or c in "-_" else "_" for c in self.label.split(" (")[0])[:60]
        path, _ = QFileDialog.getSaveFileName(self, self.tr("Save light curve"), f"{name}.csv", "CSV (*.csv)")
        if path:
            try:
                self.save_csv(path)
            except OSError as e:
                return save_failed(self, e)
            self.source.setText(self.tr("Saved {n} points to {file}").format(n=len(self.time), file=Path(path).name))

    def _search(self):
        self.result.setText(self.tr("Searching…"))
        params = {"method": self.method.currentData(), "p_min": self.p_min.value(), "p_max": self.p_max.value()}
        if self.err is not None:
            params["err"] = self.err  # an input of the step (main window), not a parameter
        self.search_requested.emit(self.time, self.flux, params)

    def show_result(self, out):
        self.best, self.periodogram = out["best"], out
        self._searched_n = len(self.time)  # the points this periodogram was computed from
        self._searched_method = self.method.currentData()  # what the report names, whatever the box says later
        if self.guide.states[1] is None:
            self.guide.set_state(1, "skipped")
        self.guide.set_state(2, "done")
        text = self.tr("Best period: {p:.6f} d").format(p=self.best)
        from .lightcurve_fold import peak_verdict  # PER-4: its FAP and alias note

        text += "\n" + peak_verdict(out) if out.get("peaks") else ""
        t = np.sort(self.time)
        cuts = np.flatnonzero(np.diff(t) > 20 * self.best) + 1  # stretches (seasons, sectors) apart
        if len(cuts):  # the cycle count across the widest gap is not certain: centre to centre of its sides
            i = int(np.argmax(t[cuts] - t[cuts - 1]))
            before = t[(cuts[i - 1] if i else 0) : cuts[i]]
            after = t[cuts[i] : (cuts[i + 1] if i + 1 < len(cuts) else len(t))]
            gap = float(np.mean(after) - np.mean(before))
            f, df = 1 / self.best, 1 / gap
            text += "\n" + self.tr(
                "The data come in stretches {g:.0f} d apart: one cycle more or less across the gap ({p1:.6f} or "
                "{p2:.6f} d) fits almost as well. Check with the times of minimum (O−C)."
            ).format(g=gap, p1=1 / (f + df), p2=1 / (f - df) if f > df else float("inf"))
        for warning in out.get("warnings") or []:  # the data may not hold this period (R5)
            warning = translate(warning)
            text += "\n⚠ " + warning[:1].upper() + warning[1:]
        self.result.setText(text)
        self._plot_phase()

    def _period_label(self):
        """The periodogram is not recomputed when points are left out: say so on its axis."""
        label = self.tr("Period (d)")
        if len(self.time) != getattr(self, "_searched_n", len(self.time)):
            label += " " + self.tr("(out of date: points were left out)")
        return label

    def _plot_phase(self, stride=1):
        """stride: fold every stride-th point only (while the Fold stage's period slider is dragged)."""
        out = self.periodogram
        t, f = np.asarray(self.time)[::stride], np.asarray(self.flux)[::stride]
        ph = fold_phase(t, self.best, self._t0())
        power, red = self.tr("Power"), tokens.role("saturated")
        periods = np.asarray(out["periods"], float)
        curve = [  # the line, and the same points invisible but clickable: a click folds at that peak
            SeriesSpec(power, periods, out["power"], kind="line", width=0.7),
            SeriesSpec(power, periods, out["power"], size=8, alpha=0, pickable=True),
            SeriesSpec(self.tr("best period"), [self.best], kind="vline", colour=red),
            # the aliases an eclipsing binary or a pulsator is most often mistaken for
            SeriesSpec(self.tr("aliases"), [self.best * 0.5, self.best * 2.0], kind="vline", colour=red, alpha=0.6),
        ]
        curve += window_series(self, periods, out["power"])
        folded = [folded_series(self, ph, stride)]
        folded += self._left_out_series(lambda x: fold_phase(x, self.best, self._t0()))
        folded += self._upper_series(lambda x: fold_phase(x, self.best, self._t0()))
        if self.phase_bins.value():
            c, mean, err, _ = fourier_edit().bin_phase(ph, f, self.phase_bins.value())
            folded.append(
                SeriesSpec(self.tr("binned mean"), c, mean, yerr=err, size=6, colour=tokens.role("comparison"))
            )
        self._draw(
            [
                (AxisSpec(self._period_label(), scale="log"), curve, AxisSpec(power)),
                (AxisSpec(self.tr("Phase")), folded, None),
            ]
        )


def fold_phase(t, period, t0):
    from ..timeseries.period import fold

    return fold(t, period, t0)


def fourier_edit():
    from ..timeseries import fourier

    return fourier
