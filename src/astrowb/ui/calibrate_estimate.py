"""Calibrate stage: what the run writes and the free space, shown before Run (CAL-14)."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QCheckBox, QLabel

from ..calibration.output import check_space, count_files, estimate, free_bytes
from .calibrate_edits import used
from .messages import translate as message

translate = QCoreApplication.translate


def add_estimate_label(page, layout):
    page.estimate = QLabel(page)
    page.estimate.setWordWrap(True)
    layout.addWidget(page.estimate)
    page.output.textChanged.connect(lambda: refresh(page))
    page.split_colour.toggled.connect(lambda: refresh(page))


def _need(page):
    split, params = page.split_colour.isChecked(), page._camera_params()
    return estimate(used(page), split, params["write_planes"], params["data_type"]), split


def refresh(page):
    """The line under the output folder; empty until there are lights and a folder."""
    folder = page.output.text().strip()
    if not folder or not any(f["kind"] in ("light", "arc") for f in used(page)):
        page.estimate.setText("")
        return
    need, split = _need(page)
    text = (
        translate(
            "CalibrateEstimate", "This run writes {n} files, at most {size} GB, to {folder}; free space {free} GB"
        )
        if page._camera_params()["data_type"] == "float32_rice"  # compressed: the float32 size is the upper bound
        else translate(
            "CalibrateEstimate", "This run writes about {n} files, {size} GB, to {folder}; free space {free} GB"
        )
    )
    page.estimate.setText(
        text.format(
            n=count_files(used(page), split),
            size=f"{need / 1e9:.1f}",
            folder=folder,
            free=f"{free_bytes(folder) / 1e9:.1f}",
        )  # fmt: skip
    )


def refused(page):
    """True (with the reason on the result line) when the disk cannot hold the run; nothing is written then."""
    try:
        check_space(page.output.text(), _need(page)[0])
    except ValueError as e:
        page.result.setText(message(e))
        return True
    return False


def add_resume(page):
    """page.resume in the run options: an interrupted run goes on, the frames it wrote are kept (CAL-14)."""
    page.resume = QCheckBox(
        translate("CalibrateEstimate", "Resume: keep the frames an earlier run already wrote"), page
    )
    page.resume.setToolTip(
        translate(
            "CalibrateEstimate",
            "A calibrated file in the output folder made from the same frames, masters and settings is kept; "
            "the others are written",
        )
    )
    page.more_options.body.addWidget(page.resume)


def kept_line(out):
    """The result line's note of the frames a resumed run kept, or ""."""
    n = len(out.get("kept") or [])
    return translate("CalibrateEstimate", "{n} frames already done, kept.").format(n=n) if n else ""
