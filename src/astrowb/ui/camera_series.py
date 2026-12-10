"""Measure the camera… — the flat series (plans/calibration.md CAL-9): flat pairs at increasing exposure and the two
biases give the photon-transfer curve and the linearity (calibration/detector.py), drawn as two house plots."""

from pathlib import Path

import numpy as np
from PySide6.QtCore import QCoreApplication

from ..calibration.masters import EXPTIME_RTOL
from ..core.errors import AppError
from .plot.spec import AxisSpec, FigureSpec, PanelSpec, SeriesSpec

translate = QCoreApplication.translate


def series_paths(text):
    """The flats a series field names: a folder (its FITS files) or files separated by ';'."""
    text = text.strip()
    if text and Path(text).is_dir():
        from .image_follow import fits_in

        return fits_in(text)
    return [p.strip() for p in text.split(";") if p.strip()]


def pairs_by_exposure(paths):
    """[(exptime, path_a, path_b)] in increasing exposure: the flats grouped by EXPTIME, two at each exposure."""
    from ..calibration.frames import read_frame

    timed = []
    for p in paths:
        t = read_frame(Path(p)).exptime
        if t is None:
            raise AppError("{name}: no EXPTIME", name=Path(p).name)
        timed.append((t, p))
    groups = []
    for t, p in sorted(timed):
        if groups and abs(t - groups[-1][0]) <= EXPTIME_RTOL * max(t, groups[-1][0]):
            groups[-1][1].append(p)
        else:
            groups.append((t, [p]))
    for t, ps in groups:
        if len(ps) != 2:
            raise AppError("{n} flats at {t} s: the series needs two flats at each exposure", n=len(ps), t=f"{t:g}")
    return [(t, *ps) for t, ps in groups]


def measure_series(text, bias1, bias2):
    """(photon_transfer's result, linearity's result, the exposure times) of the series named by `text`."""
    from ..calibration.detector import linearity, photon_transfer
    from ..calibration.masters import load

    groups = pairs_by_exposure(series_paths(text))
    pairs = ((load(Path(a))[0], load(Path(b))[0]) for _, a, b in groups)  # one pair in memory at a time
    ptc = photon_transfer(pairs, load(Path(bias1))[0], load(Path(bias2))[0])
    times = [t for t, _, _ in groups]
    return ptc, linearity(times, ptc["mean"]), times


def ptc_figure(ptc):
    """Variance against mean signal (log–log), the line of slope 1 / gain, the full-well point."""
    m, v, g = np.asarray(ptc["mean"]), np.asarray(ptc["variance"]), ptc["gain"]
    ends = np.array([m[m > 0].min(), m.max()])
    series = [
        SeriesSpec(translate("CameraDialog", "Flat pairs"), m, v),
        SeriesSpec(translate("CameraDialog", "Straight part: gain {g:.3f} e⁻/ADU").format(g=g), ends, ends / g,
                   kind="line"),
    ]  # fmt: skip
    if ptc["full_well"] is not None:
        name = translate("CameraDialog", "Full well {fw:.0f} ADU").format(fw=ptc["full_well"])
        series.append(SeriesSpec(name, [ptc["full_well"]], [v[int(np.argmax(v))]], symbol="s", size=10.0))
    axes = (AxisSpec(translate("CameraDialog", "Mean signal"), "ADU", scale="log"),
            AxisSpec(translate("CameraDialog", "Variance"), "ADU²", scale="log"))  # fmt: skip
    return FigureSpec([PanelSpec(*axes, series)], title=translate("CameraDialog", "Photon-transfer curve"))


def linearity_figure(times, lin, means):
    """The deviation from the straight line of the low levels in percent against exposure time, the ±1 % band and
    the exposure where the signal leaves it (linearity's limit_1pct, read off between the same two pairs)."""
    t, dev = np.asarray(times, float), np.asarray(lin["deviation"])
    series = [
        SeriesSpec(translate("CameraDialog", "Flat pairs"), t, 100 * dev),
        SeriesSpec(translate("CameraDialog", "±1 %"), np.array([-1.0, 1.0]), kind="hline", dash="dash"),
    ]
    if lin["limit_1pct"] is not None:
        j = int(np.flatnonzero(np.abs(dev) > 0.01)[0])
        reach = float(np.interp(lin["limit_1pct"], np.asarray(means)[: j + 1], t[: j + 1]))
        series.append(SeriesSpec(translate("CameraDialog", "1 % limit"), [reach], kind="vline", dash="dot"))
    axes = (AxisSpec(translate("CameraDialog", "Exposure time"), "s"),
            AxisSpec(translate("CameraDialog", "Deviation from the line"), "%"))  # fmt: skip
    return FigureSpec([PanelSpec(*axes, series)], title=translate("CameraDialog", "Linearity"))
