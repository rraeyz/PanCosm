"""The nearby-eclipsing-binary check in the Photometry window (plans/photometry.md PHO-23): the Gaia neighbours that
could make the TESS depth measured on every frame (step photometry.neb_check), their dispositions in a table; a row
shows its star on the image, where every star is marked with its number (cleared ones apart from the others)."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QInputDialog, QPushButton

from .kit.dialogs import Dialog
from .kit.table_view import DataTable
from .kit.tokens import role

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("PhotometryNeb", "…") calls


def add(main, page, layout):
    page.neb_button = QPushButton(translate("PhotometryNeb", "Nearby-eclipsing-binary check…"), page)
    page.neb_button.setToolTip(
        translate(
            "PhotometryNeb",
            "TFOP: every Gaia star within 2.5′ that could make the TESS depth, measured on every frame and cleared "
            "or not (needs the identified field)",
        )
    )
    page.neb_button.clicked.connect(lambda: run(main, page))
    layout.addWidget(page.neb_button)


def _depth(page):
    fit = getattr(page, "transit_fit", None)
    start = fit[1]["derived"].get("depth_ppt", 5.0) if fit else 5.0
    depth, ok = QInputDialog.getDouble(page, translate("PhotometryNeb", "Nearby-eclipsing-binary check"),
                                       translate("PhotometryNeb", "The depth TESS saw on the target (ppt):"),
                                       round(float(start), 2), 0.01, 1000.0, 2)  # fmt: skip
    return depth if ok else None


def _window(page):
    """The fitted transit's mid-time (in JD UTC, as the neighbours' curves are timed) and T14: a box is then fitted
    there on every neighbour."""
    import numpy as np

    fit, lc = getattr(page, "transit_fit", None), page.light_curve
    if not fit or not lc or not lc.get("jd_utc"):
        return {}
    tc, t = fit[1]["values"]["tc"], np.asarray(lc["time"], float)
    k = int(np.argmin(np.abs(t - tc)))
    return {"tc": float(tc - (t[k] - float(lc["jd_utc"][k]))), "duration_h": float(fit[1]["derived"]["t14_h"])}


def _apertures(page):
    """The radii of a light curve measured with several apertures (item 10), with the sky ring chosen; else none."""
    by = (page.light_curve or {}).get("by_aperture")
    if not by or len(by["radii"]) < 2:
        return []
    return [[float(r), page.r_in.value(), page.r_out.value()] for r in by["radii"]]


def run(main, page, depth=None):
    if not (page.images and page.target is not None and page.comps):
        page.transit_result.setText(translate("PhotometryNeb", "Mark the target and the comparison stars first."))
        return
    if not page.field or page.ref not in (None, 0):
        page.transit_result.setText(
            translate("PhotometryNeb", "Identify the field first, with the stars marked on the first frame.")
        )
        return
    depth = depth or _depth(page)
    if not depth:
        return
    inputs = {"images": page._series(), "target_xy": list(page.target), "comps_xy": [list(c) for c in page.comps],
              "field": page.field}  # fmt: skip
    params = {"depth_ppt": depth, "r_ap": page.r_ap.value(), "r_in": page.r_in.value(), "r_out": page.r_out.value()}
    params |= _window(page)
    if _apertures(page):
        params["apertures"] = _apertures(page)
    page.transit_result.setText(translate("PhotometryNeb", "Measuring the neighbours on every frame…"))
    from .messages import translate as message

    main.run_step_for("photometry", "photometry.neb_check", inputs, params,
                      on_done=lambda out: show(page, out["neb"], depth),
                      on_fail=lambda msg: page.transit_result.setText(message(msg)))  # fmt: skip


def _box(row):
    d, e = row.get("box_ppt"), row.get("box_err_ppt")
    return "—" if d is None or d != d else f"{d:.1f} ± {e:.1f}"


def _cleared(row):
    return row["disposition"].startswith("Cleared") or row["disposition"] == "Likely cleared"


def mark(page, rows):
    """The checked stars on the image, numbered as in the table and the NEB folder's plots: the cleared ones in the
    check colour, the others in the warning red."""
    for name, colour, cleared in (("neb_cleared", role("check"), True), ("neb_open", role("saturated"), False)):
        circles = [(r["x"], r["y"], r.get("r_ap") or page.r_ap.value(), str(k))
                   for k, r in enumerate(rows, 1) if _cleared(r) == cleared]  # fmt: skip
        page.viewer.set_overlay(name, colour, circles=circles)


def show(page, rows, depth):
    page.neb_rows = rows  # Save all writes them (NEB_check.csv)
    mark(page, rows)
    if not rows:
        page.transit_result.setText(
            translate("PhotometryNeb", "No star near enough and bright enough to make a {d:g} ppt dip.").format(d=depth)
        )
        return None
    words = {"Cleared": translate("PhotometryNeb", "Cleared"),
             "Likely cleared": translate("PhotometryNeb", "Likely cleared"),
             "Cleared - too faint": translate("PhotometryNeb", "Cleared - too faint"),
             "Not cleared": translate("PhotometryNeb", "Not cleared"),
             "Not cleared - flux too low": translate("PhotometryNeb", "Not cleared - flux too low")}  # fmt: skip
    cleared = sum(map(_cleared, rows))
    page.transit_result.setText(
        translate("PhotometryNeb", "{c} of {n} neighbours cleared for a {d:g} ppt dip.").format(
            c=cleared, n=len(rows), d=depth
        )
    )
    several = any("apertures" in r for r in rows)
    d = page.neb_dialog = Dialog(translate("PhotometryNeb", "Nearby-eclipsing-binary check"), page, None, "neb")
    view = DataTable(d)
    header = ["#", translate("PhotometryNeb", "Disposition"), "G", translate("PhotometryNeb", "Distance (″)"),
              "Δmag", translate("PhotometryNeb", "Depth needed (ppt)"), translate("PhotometryNeb", "RMS (ppt)"),
              translate("PhotometryNeb", "Depth / RMS"), translate("PhotometryNeb", "Box at the transit (ppt)"),
              "x", "y"] + ([translate("PhotometryNeb", "Aperture (px)")] if several else [])  # fmt: skip
    data = [[k, words.get(r["disposition"], r["disposition"]), round(r["gmag"], 2), round(r["separation"]),
             round(r["dmag"], 2), round(r["required_ppt"], 1), round(r["rms_ppt"], 1), round(r["ratio"], 1),
             _box(r), round(r["x"], 1), round(r["y"], 1), *([round(r["r_ap"], 2)] if several else [])]
            for k, r in enumerate(rows, 1)]  # fmt: skip
    view.set_data(header, data, keys=[(r["x"], r["y"]) for r in rows])
    view.row_chosen.connect(lambda key: key is not None and page.viewer.centerOn(*key))
    d.body.addWidget(view)
    d.add_buttons(translate("PhotometryNeb", "Close")).setDefault(True)
    d.resize(max(d.width(), 820), max(d.height(), 420))
    d.open()
    return d
