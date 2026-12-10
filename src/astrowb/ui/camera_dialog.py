"""Measure the camera… (plans/calibration.md CAL-9): two flats and two biases give the gain and the read noise
(calibration/detector.py), which go into the camera profile that cosmic-ray cleaning and photometry read."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from ..core import profiles
from .kit.dialogs import Dialog

translate = QCoreApplication.translate


class CameraDialog(Dialog):
    def __init__(self, settings, parent=None):
        super().__init__(self.tr("Measure the camera"), parent, settings, "camera_measure")
        self.settings = settings
        self.result = None
        form = QFormLayout()
        self.paths = {}
        for key, label in (("flat1", self.tr("Flat 1")), ("flat2", self.tr("Flat 2")), ("bias1", self.tr("Bias 1")),
                           ("bias2", self.tr("Bias 2"))):  # fmt: skip
            row = QWidget(self)
            lay = QHBoxLayout(row)
            lay.setContentsMargins(0, 0, 0, 0)
            edit = QLineEdit(row)
            browse = QPushButton(self.tr("Browse…"), row)
            browse.clicked.connect(lambda _on=False, e=edit: self._browse(e))
            lay.addWidget(edit, 1)
            lay.addWidget(browse)
            self.paths[key] = edit
            form.addRow(label, row)
        text = self.tr(
            "Two flats of the same level (a third to two thirds of full well) and two biases, all of the same "
            "binning; the frames as the camera gave them, not calibrated."
        )
        note = QLabel(text, self)
        note.setWordWrap(True)
        self.body.addWidget(note)
        self.body.addLayout(form)
        self.measure_button = QPushButton(self.tr("Measure"), self)
        self.measure_button.clicked.connect(self.measure)
        self.answer = QLabel(self)
        self.answer.setWordWrap(True)
        self.save_button = QPushButton(self.tr("Save to the camera profile"), self)
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save)
        for w in (self.measure_button, self.answer, self.save_button):
            self.body.addWidget(w)
        self._add_series()

    def _add_series(self):
        """The optional flat series (CAL-9): the photon-transfer curve and the linearity, as two plots."""
        from .plot.toolbar import plot_box

        row = QWidget(self)
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 0, 0, 0)
        self.series = QLineEdit(row)
        self.series.setToolTip(translate("CameraDialog", "A folder of flats, or flat files separated by ';': two "
                                         "flats at each exposure, from short to near saturation"))  # fmt: skip
        browse = QPushButton(translate("CameraDialog", "Flat series…"), row)
        browse.setToolTip(translate("CameraDialog", "Choose the flats of the series (two at each exposure)"))
        browse.clicked.connect(self._browse_series)
        self.series_button = QPushButton(translate("CameraDialog", "Measure the series"), row)
        self.series_button.setToolTip(translate("CameraDialog", "The photon-transfer curve and the linearity from "
                                                "the flat series and the two biases above"))  # fmt: skip
        self.series_button.clicked.connect(self.measure_series)
        for w in (self.series, browse, self.series_button):
            lay.addWidget(w, int(w is self.series))
        self.series_answer = QLabel(self)
        self.series_answer.setWordWrap(True)
        self.plots = QWidget(self)
        plots = QHBoxLayout(self.plots)
        plots.setContentsMargins(0, 0, 0, 0)
        (ptc_box, self.ptc_plot), (lin_box, self.lin_plot) = plot_box(self.plots), plot_box(self.plots)
        plots.addWidget(ptc_box)
        plots.addWidget(lin_box)
        self.plots.setMinimumHeight(280)
        self.plots.setVisible(False)
        for w in (row, self.series_answer):
            self.body.addWidget(w)
        self.body.addWidget(self.plots, 1)

    def _browse_series(self):
        paths = QFileDialog.getOpenFileNames(self, translate("CameraDialog", "Choose the flat series"), "",
                                             "FITS (*.fits *.fit *.fts *.fz)")[0]  # fmt: skip
        if paths:
            self.series.setText("; ".join(paths))

    def measure_series(self):
        """Direct call, as measure(): ten pairs of 1k × 1k flats take about half a second."""
        from .camera_series import linearity_figure, measure_series, ptc_figure
        from .messages import translate as message

        try:
            ptc, lin, times = measure_series(self.series.text(), self.paths["bias1"].text().strip(),
                                             self.paths["bias2"].text().strip())  # fmt: skip
        except (OSError, ValueError) as e:
            self.series_answer.setText(message(e))
            self.plots.setVisible(False)
            return None
        self.ptc_plot.set_figure(ptc_figure(ptc))
        self.lin_plot.set_figure(linearity_figure(times, lin, ptc["mean"]))
        self.plots.setVisible(True)
        fw, lim = ptc["full_well"], lin["limit_1pct"]
        parts = [translate("CameraDialog", "Gain from the photon-transfer curve {g:.3f} e⁻/ADU.").format(g=ptc["gain"])]
        parts.append(
            translate("CameraDialog", "Full well {fw:.0f} ADU").format(fw=fw) + "."
            if fw is not None
            else translate("CameraDialog", "Full well not reached: the variance still rises at the last pair.")
        )
        if lim is not None:
            parts.append(
                translate("CameraDialog", "Within 1 % of a straight line up to {lim:.0f} ADU.").format(lim=lim)
            )
        self.series_answer.setText(" ".join(parts))
        return ptc, lin, times

    def _browse(self, edit):
        path = QFileDialog.getOpenFileName(self, self.tr("Choose a frame"), "", "FITS (*.fits *.fit *.fts *.fz)")[0]
        if path:
            edit.setText(path)

    def measure(self):
        from ..calibration.detector import gain_read_noise
        from ..calibration.masters import load
        from .messages import translate

        try:
            frames = [load(Path(self.paths[k].text().strip()))[0] for k in ("flat1", "flat2", "bias1", "bias2")]
            self.result = gain_read_noise(*frames)
        except (OSError, ValueError) as e:
            self.answer.setText(translate(e))
            self.save_button.setEnabled(False)
            return None
        r = self.result
        self.answer.setText(
            self.tr("Gain {g:.3f} ± {ge:.3f} e⁻/ADU, read noise {rn:.2f} ± {rne:.2f} e⁻ (from {n} boxes).").format(
                g=r["gain"], ge=r["gain_err"], rn=r["read_noise"], rne=r["read_noise_err"], n=r["boxes"]
            )
        )
        self.save_button.setEnabled(True)
        return r

    def save(self):
        if self.result:
            profiles.update(self.settings, "camera", gain=round(self.result["gain"], 4),
                            read_noise=round(self.result["read_noise"], 3))  # fmt: skip
            self.answer.setText(self.answer.text() + " " + self.tr("Saved to the camera profile."))
