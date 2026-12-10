"""The Clean stage's history of the Period search page (plans/period.md PER-2): non-destructive cleaning.

The page keeps the loaded curve (page.original: time, flux, err) and page.history, the clean operations applied in
order, each {"kind", "name", "params", "on"}. The curve shown is the operations switched on applied in order to the
loaded curve, so switching one off and on again gives back exactly the curve it gave. An operation whose result
depends on earlier ones (a sigma clip after a high-pass, a bin) simply re-runs on the sequence switched on. Points
left out by hand are an entry holding their times, matched by exact time value. Entries are never changed in place
(the undo stack keeps the lists): every change makes a new list, one undo step each.
"""

import numpy as np
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem

from . import messages

translate = QCoreApplication.translate


def _at(e, keep):
    return None if e is None else e[keep]


def _clip(t, y, e, extra, p):
    from ..timeseries import fourier

    keep = fourier.sigma_clip(y, p["sigma"], t, p["best"])
    return t[keep], y[keep], _at(e, keep), extra


def _bin(t, y, e, extra, p):
    from ..timeseries import fourier

    binned = fourier.bin_time(t, y, p["minutes"] / 1440, e)
    e = np.asarray(binned[2], float) if len(binned) > 2 else None
    extra = {**extra, "left_out": []}  # single points do not belong in a binned curve
    return np.asarray(binned[0], float), np.asarray(binned[1], float), e, extra


def _units(t, y, e, extra, p):
    """To magnitudes (or back to flux) unless already there; the left-out points change units with the rest."""
    if extra["mag"] == p["to_mag"]:
        return t, y, e, extra
    from ..core.units import flux_to_mag, mag_to_flux

    out = np.asarray([q[1] for q in extra["left_out"]], float)
    if p["to_mag"] and (np.any(y <= 0) or np.any(out <= 0)):
        raise ValueError("fluxes must be positive to convert to magnitudes")
    convert = flux_to_mag if p["to_mag"] else mag_to_flux  # σm = 1.0857 σF / F, and back
    y, e = convert(y, e) if e is not None else (convert(y), None)
    left = [(q, float(convert(f)), None if qe is None else float(convert(f, qe)[1])) for q, f, qe in extra["left_out"]]
    e = None if e is None else np.asarray(e, float)
    return t, np.asarray(y, float), e, {**extra, "mag": p["to_mag"], "left_out": left}


def _high_pass(t, y, e, extra, p):
    from ..timeseries import clean

    return t, np.asarray(clean.high_pass(t, y, p["cutoff"]), float), e, extra


def _flagged(t, y, e, extra, p):
    from ..timeseries import archive

    if not extra["quality"]:
        return t, y, e, extra
    bits = [extra["quality"].get(x, 0) for x in t.tolist()]  # binned points have no flags
    keep = ~archive.flagged(bits, extra["quality_flags"], p["preset"])
    return t[keep], y[keep], _at(e, keep), extra


def _leave(t, y, e, extra, p):
    gone = np.isin(t, p["times"])
    errs = [None] * int(gone.sum()) if e is None else e[gone].tolist()
    out = list(zip(t[gone].tolist(), y[gone].tolist(), errs, strict=True))
    return t[~gone], y[~gone], _at(e, ~gone), {**extra, "left_out": extra["left_out"] + out}


OPS = {"clip": _clip, "bin": _bin, "units": _units, "high_pass": _high_pass, "flagged": _flagged, "leave": _leave}


def replay(page, history):
    """The loaded curve with the entries switched on applied in order: (t, y, err, extra) with extra the left-out
    points and whether the values are magnitudes. Raises ValueError as the operations do."""
    t, y, e = page.original
    t, y = np.asarray(t, float), np.asarray(y, float)
    e = None if e is None else np.asarray(e, float)
    extra = {"left_out": [], "mag": False, "quality": page.quality, "quality_flags": page.quality_flags}
    for h in history:
        if h["on"]:
            t, y, e, extra = OPS[h["kind"]](t, y, e, extra, h["params"])
    return t, y, e, extra


def set_history(page, history):
    """Show the curve of this history (no change, and the message shown, when an operation refuses it)."""
    try:
        t, y, e, extra = replay(page, history)
    except ValueError as err:
        page.source.setText(messages.translate(err))
        show(page)
        return
    page.history, page.left_out, page.magnitudes = history, extra["left_out"], extra["mag"]
    last = [h["name"] for h in history if h["on"]][-1:]
    label = ", ".join([page.label, *last])
    page.set_light_curve(t.tolist(), y.tolist(), label, True, None if e is None else e.tolist())
    show(page)


def add(page, kind, name, params):
    """A new entry at the end of the history (one undo step)."""
    if page.time:
        page.edit(name, set_history, page, [*page.history, {"kind": kind, "name": name, "params": params, "on": True}])


def _left_name(n):
    return translate("PeriodPage", "{n} points left out").format(n=n)


def leave_out(page, times):
    """Leave out the points at these times; clicks one after another add to the last entry if it is a leave-out."""
    history = list(page.history)
    if history and history[-1]["kind"] == "leave" and history[-1]["on"]:
        times = history.pop()["params"]["times"] + list(times)
    history.append({"kind": "leave", "name": _left_name(len(times)), "params": {"times": list(times)}, "on": True})
    page.edit(translate("PeriodPage", "delete a point"), set_history, page, history)


def bring_back(page, times):
    """Put the left-out points at these times back: their times leave the leave-out entries (empty ones go)."""
    history = []
    for h in page.history:
        if h["kind"] == "leave" and h["on"]:
            rest = [x for x in h["params"]["times"] if x not in times]
            if not rest:
                continue
            h = {**h, "name": _left_name(len(rest)), "params": {"times": rest}}
        history.append(h)
    page.edit(translate("PeriodPage", "bring back points"), set_history, page, history)


def history_list(page, grid):
    """The list under the Clean stage's rows: an entry per operation, its check box switches it on or off."""
    page.history = []
    box = page.history_list = QListWidget(page)
    box.setToolTip(
        translate(
            "PeriodPage",
            "Every cleaning step in order; untick one to see the curve without it (the steps after it run again), "
            "tick it to bring it back. Nothing is lost",
        )
    )
    box.setMaximumHeight(120)
    box.itemChanged.connect(lambda item: _toggled(page, item))
    grid.addWidget(box, grid.rowCount(), 0, 1, 2)


def show(page):
    """Fill the list from page.history."""
    box = page.history_list
    box.blockSignals(True)
    box.clear()
    for h in page.history:
        item = QListWidgetItem(h["name"], box)
        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked if h["on"] else Qt.Unchecked)
    box.blockSignals(False)


def _toggled(page, item):
    i = page.history_list.row(item)
    history = list(page.history)
    history[i] = {**history[i], "on": item.checkState() == Qt.Checked}
    page.edit(translate("PeriodPage", "switch a cleaning step"), set_history, page, history)
