"""The Calibrate stage's cosmic-ray options (plans/calibration.md CAL-12): a preset of L.A.Cosmic's limits (van Dokkum
2001's recipes), the limits themselves in an expert section, and a preview of the cleaning on one frame (original /
cleaned / mask), computed off the window's thread and never written to disk."""

import threading
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .kit.widgets import Collapsible
from .messages import translate as message

translate = QCoreApplication.translate

# (sigclip, sigfrac, objlim); imaging is the cleaning's own default (calibration/cosmics.detect_cosmics)
PRESETS = {"imaging": (4.5, 0.3, 5.0), "undersampled": (4.5, 0.3, 15.0), "spectra": (5.0, 0.3, 5.0)}


class _Relay(QObject):
    done = Signal(object)


def add_cosmic_options(page):
    """page.cosmic_box: the cosmic-ray check box, the preset and the preview button, the limits (expert section)."""
    page.cosmic_box = box = QWidget(page)
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(page.cosmics)
    row = QHBoxLayout()
    page.cosmic_preset = QComboBox(box)
    names = {
        "imaging": translate("CalibrateCosmics", "Imaging"),
        "undersampled": translate("CalibrateCosmics", "Under-sampled stars"),
        "spectra": translate("CalibrateCosmics", "Spectra"),
    }
    tips = {
        "imaging": translate("CalibrateCosmics", "sigclip 4.5, sigfrac 0.3, objlim 5: well-sampled stars"),
        "undersampled": translate(
            "CalibrateCosmics",
            "objlim 15 for stars only 1–2 px wide, which look like hits. Warning: star cores may be touched; "
            "check with the preview.",
        ),
        "spectra": translate("CalibrateCosmics", "sigclip 5, sigfrac 0.3: long-slit and echelle frames"),
    }
    for i, key in enumerate(PRESETS):
        page.cosmic_preset.addItem(names[key], key)
        page.cosmic_preset.setItemData(i, tips[key], Qt.ToolTipRole)
    page.cosmic_preset.setToolTip(
        translate("CalibrateCosmics", "Limits of the cosmic-ray search for this kind of frame; fills the limits below")
    )
    page.cosmic_preview = QPushButton(translate("CalibrateCosmics", "Preview on one frame"), box)
    page.cosmic_preview.setToolTip(
        translate(
            "CalibrateCosmics",
            "Cleans the selected frame (else the first light) with these limits and shows the original, the "
            "cleaned frame and the mask in turn; nothing is written",
        )
    )
    page.cosmic_preview.clicked.connect(lambda: preview(page))
    row.addWidget(QLabel(translate("CalibrateCosmics", "Preset:"), box))
    row.addWidget(page.cosmic_preset)
    row.addWidget(page.cosmic_preview)
    row.addStretch(1)
    lay.addLayout(row)
    more = Collapsible(translate("CalibrateCosmics", "Cosmic-ray limits"), box)
    form = QFormLayout()
    page.cosmic_fields = {}
    for key, label, tip, low, high in (
        ("sigclip", translate("CalibrateCosmics", "Detection limit (sigclip):"),
         translate("CalibrateCosmics", "A hit stands this many noise units above its surroundings"), 0.5, 50.0),
        ("sigfrac", translate("CalibrateCosmics", "Neighbour limit (sigfrac):"),
         translate("CalibrateCosmics", "A hit's neighbours are taken down to this fraction of the limit"), 0.01, 1.0),
        ("objlim", translate("CalibrateCosmics", "Contrast to stars (objlim):"),
         translate("CalibrateCosmics", "Higher keeps sharp star cores, but misses faint hits"), 0.5, 100.0),
    ):  # fmt: skip
        field = QDoubleSpinBox(box)
        field.setRange(low, high)
        field.setDecimals(2)
        field.setSingleStep(0.5 if key != "sigfrac" else 0.05)
        field.setToolTip(tip)
        form.addRow(label, field)
        page.cosmic_fields[key] = field
    more.body.addLayout(form)
    lay.addWidget(more)
    page.cosmic_note = QLabel(box)  # the preview's count, or why there is none
    page.cosmic_note.setWordWrap(True)
    lay.addWidget(page.cosmic_note)
    page.cosmic_dialog = None
    page.cosmic_preset.currentIndexChanged.connect(lambda _i: _fill(page))
    _fill(page)


def _fill(page):
    for key, value in zip(("sigclip", "sigfrac", "objlim"), PRESETS[page.cosmic_preset.currentData()], strict=True):
        page.cosmic_fields[key].setValue(value)


def cosmic_params(page):
    """The run's cosmic-ray limits (calibration.run's cosmic_sigclip, cosmic_sigfrac, cosmic_objlim)."""
    return {f"cosmic_{k}": f.value() for k, f in page.cosmic_fields.items()}


def _chosen(page):
    rows = sorted({i.row() for i in page.table.selectedIndexes()})
    if rows and rows[0] < len(page.frames):
        return page.frames[rows[0]]
    return next((f for f in page.frames if f["kind"] == "light"), None)


def clean_one(path, params):
    """(original, cleaned, mask) of one frame as the run would clean it; nothing written."""
    import numpy as np

    from ..calibration.cosmics import detect_cosmics
    from ..calibration.steps import cosmic_limits, cosmic_noise
    from ..io.fits import read_image

    data, header, _ = read_image(path)
    gain, rn = cosmic_noise(header, params)
    mask, clean = detect_cosmics(np.nan_to_num(data), gain=gain, readnoise=rn, **cosmic_limits(params))
    return data, clean, mask


def preview(page):
    frame = _chosen(page)
    if frame is None:
        page.cosmic_note.setText(translate("CalibrateCosmics", "Add the lights first: the preview cleans one of them."))
        return
    params = page._camera_params() | cosmic_params(page)
    page.cosmic_preview.setEnabled(False)
    page.cosmic_note.setText(translate("CalibrateCosmics", "Cleaning {name}…").format(name=Path(frame["path"]).name))
    page.cosmic_relay = relay = _Relay(page)
    relay.done.connect(lambda answer: _show(page, frame["path"], answer))

    def work():
        try:
            answer = clean_one(frame["path"], params)
        except Exception as e:  # noqa: BLE001 - an unreadable frame or no gain: said on the page
            answer = e
        try:
            relay.done.emit(answer)
        except RuntimeError:  # the page was closed meanwhile
            pass

    threading.Thread(target=work, daemon=True).start()


def _show(page, path, answer):
    page.cosmic_preview.setEnabled(True)
    if isinstance(answer, Exception):
        page.cosmic_note.setText(message(answer))
        return
    n = int(answer[2].sum())
    page.cosmic_note.setText(
        translate("CalibrateCosmics", "{name}: {n} pixels flagged as cosmic rays.").format(name=Path(path).name, n=n)
    )
    if page.cosmic_dialog is not None:
        page.cosmic_dialog.close()
    page.cosmic_dialog = _blink_dialog(page, Path(path).name, answer, n)
    page.cosmic_dialog.show()


def _blink_dialog(page, name, images, n):
    from ..display import display_limits
    from .kit.fields import Segmented
    from .viewer import ImageViewer

    original, clean, mask = images
    d = QDialog(page)
    d.setWindowTitle(translate("CalibrateCosmics", "Cosmic rays in {name}").format(name=name))
    lay = QVBoxLayout(d)
    d.view = Segmented(
        [
            ("original", translate("CalibrateCosmics", "Original")),
            ("cleaned", translate("CalibrateCosmics", "Cleaned")),
            ("mask", translate("CalibrateCosmics", "Mask")),
        ],
        "original",
        d,
    )
    d.view.setToolTip(translate("CalibrateCosmics", "Shows the frame before and after cleaning, or the pixels flagged"))
    viewer = ImageViewer(d)
    viewer.setMinimumSize(320, 240)
    levels = display_limits(original)
    shown = {"original": (original, levels), "cleaned": (clean, levels), "mask": (mask.astype("float32"), (0.0, 1.0))}

    def show(key):
        data, limits = shown[key]
        viewer.set_image(data, keep_view=True)
        viewer.set_levels(limits)

    d.view.changed.connect(show)
    count = QLabel(translate("CalibrateCosmics", "{n} pixels flagged").format(n=n), d)
    for w in (d.view, viewer, count):
        lay.addWidget(w)
    show("original")
    d.resize(560, 480)
    return d
