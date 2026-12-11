import time
from pathlib import Path

import numpy as np
import pytest
from astropy.io import fits
from PySide6.QtCore import Qt
from qt_cleanup import delete_window

from astrowb.display import INTERVALS, STRETCHES, to_display
from astrowb.settings import Settings


@pytest.mark.parametrize("interval", INTERVALS)
@pytest.mark.parametrize("stretch", STRETCHES)
def test_to_display_range(interval, stretch):
    data = np.linspace(-5, 1e4, 2000, dtype=np.float32).reshape(40, 50)
    data[0, 0] = np.nan
    out = to_display(data, interval, stretch)
    assert out.dtype == np.uint8 and out.shape == data.shape
    assert out[0, 0] == 0 and out.max() == 255


def test_to_display_constant_and_all_nan():
    assert to_display(np.full((4, 4), 7.0)).max() == 0
    assert to_display(np.full((4, 4), np.nan)).max() == 0


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()
    delete_window(win)


def test_open_and_save(window, fits_file, tmp_path):
    window.open_project(tmp_path / "p.astroproj")
    assert window.open_fits(fits_file)
    assert window.header_table.rowCount() > 0
    assert window.viewer.data.shape == (64, 80)
    window.save_as(tmp_path / "copy.fits").result(60)
    assert fits.getheader(tmp_path / "copy.fits")["OBJECT"] == "TEST"
    assert window.files_list.count() == 1
    assert "frame.fits" in window.windowTitle()


def test_open_bad_file_keeps_window_usable(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    bad = tmp_path / "bad.fits"
    bad.write_text("not fits")
    assert not window.open_fits(bad)
    assert window.viewer.data is None


def test_pixel_readout_uses_fits_convention(window, fits_file):
    window.open_fits(fits_file)
    window._show_pixel(41, 31, 6000.0)
    assert "x=41" in window.pixel_label.text()


@pytest.mark.parametrize("lang,file_menu", [("tr", "&Dosya"), ("de", "&Datei"), ("es", "&Archivo")])
def test_translation_complete_and_loads(qapp, lang, file_menu):
    import subprocess
    import sys
    from pathlib import Path

    from PySide6.QtCore import QCoreApplication

    from astrowb.ui import i18n

    ts = (i18n.I18N_DIR / f"app_{lang}.ts").read_text(encoding="utf-8")
    if lang in i18n.COMPLETE:  # German and Spanish wait for the translation pass before 1.0 (PLAN.md R0)
        assert 'type="unfinished"' not in ts
    assert "<translation></translation>" not in ts  # an empty translation shows nothing at all
    # a context named after a variable (win.tr(...) in a function) is never looked up: Qt uses the object's class
    import re

    assert not [c for c in re.findall(r"<name>([^<]+)</name>", ts) if c.lstrip("_")[:1].islower()]
    if not (i18n.I18N_DIR / f"app_{lang}.qm").exists():
        subprocess.run([sys.executable, str(Path(__file__).parents[1] / "tools" / "i18n.py")], check=True)
    translators = i18n.install(qapp, lang)
    try:
        assert QCoreApplication.translate("MainWindow", "&File") == file_menu
    finally:
        for t in translators:
            qapp.removeTranslator(t)


def test_sidebar_has_every_stage_and_start_buttons_navigate(window, qtbot):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QAbstractButton

    assert list(window.workspaces)[:2] == ["start", "plan"] and "spectroscopy" in window.workspaces
    assert window.current_workspace() == "start"
    qtbot.mouseClick(window.start_page.findChild(QAbstractButton, "start_calibrate"), Qt.LeftButton)
    assert window.current_workspace() == "calibrate"


def test_main_window_is_a_menu_of_area_blocks(window, qtbot, tmp_path, monkeypatch):
    """plans/interface.md I3: one block per area (icon, name, what it does) opens the area; an area already in
    its own window is raised, not opened twice; Continue where you left off; Window and Report a problem; 800 px."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QToolButton

    from astrowb.ui.kit.window import AreaWindow
    from astrowb.ui.start_page import areas

    page = window.start_page
    keys = [k for k, *_ in areas()]
    for key in keys:
        block = page.findChild(QToolButton, f"start_{key}")
        assert block is not None and not block.icon().isNull() and "\n" in block.text() and block.toolTip()
        qtbot.mouseClick(block, Qt.LeftButton)
        assert window.current_workspace() == key
    opened = []
    area = AreaWindow("photometry", "Photometry", window.settings, QLabel("v"), open_files=opened.extend,
                      parent=window)  # fmt: skip
    window.area_windows["photometry"] = area
    qtbot.mouseClick(page.findChild(QToolButton, "start_photometry"), Qt.LeftButton)
    assert area.isVisible() and window.area_windows["photometry"] is area  # raised, not a second window
    window._fill_window_menu()
    assert "Photometry" in [a.text() for a in window.window_menu.actions()]
    f = tmp_path / "frame.fits"
    f.write_text("x")
    window.settings.set("area.photometry.recent", [str(f)])
    page.set_recent(window.recent_work())
    assert page.continue_list.count() == 1 and not page.continue_list.isHidden()
    window._resume(*page.continue_list.item(0).data(Qt.UserRole))
    assert opened == [str(f)]
    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.information", lambda *a: None)
    assert window.report_problem(tmp_path / "r.zip") and (tmp_path / "r.zip").exists()
    area.close()
    window.show_workspace("start")
    window.show()
    window.resize(800, 600)
    from PySide6.QtWidgets import QApplication

    QApplication.processEvents()
    assert page.minimumSizeHint().width() <= window._frames[page].viewport().width()


def test_opening_fits_switches_to_images_and_project_history(window, fits_file, tmp_path):
    window.open_project(tmp_path / "p.astroproj")
    window.open_fits(fits_file)
    assert window.current_workspace() == "image"
    window.save_as(tmp_path / "c.fits").result(60)
    time.sleep(0.2)  # the run is recorded on the task monitor thread
    window._refresh_files()
    assert window.project_page.runs_table.model.rowCount() == 1
    assert window.project_page.runs_table.model.index(0, 0).data() == "fits.save_as"


def test_compute_setting_saved(window):
    window.set_compute("cpu")
    from astrowb import compute

    assert window.settings.get("compute.device") == "cpu" and compute.mode() == "cpu"
    compute.set_mode("auto")


def test_calibrate_page_scan_and_run(window, qtbot, tmp_path):
    NY, NX = 30, 40
    rng = np.random.default_rng(0)
    raw = tmp_path / "raw"
    raw.mkdir()
    for i in range(3):
        fits.PrimaryHDU(rng.normal(500, 5, (NY, NX)).astype(np.float32), fits.Header({"IMAGETYP": "BIAS"})).writeto(
            raw / f"b{i}.fits"
        )
        fits.PrimaryHDU(
            rng.normal(1500, 5, (NY, NX)).astype(np.float32), fits.Header({"IMAGETYP": "LIGHT", "EXPTIME": 10.0})
        ).writeto(raw / f"l{i}.fits")
    window.open_project(tmp_path / "p.astroproj")
    page = window.calibrate_page
    sent = []
    page.scan_requested.connect(lambda folder, lights: sent.append((folder, lights)))
    (tmp_path / "data").mkdir()  # an empty light folder: the lights are in the mixed folder this time
    page.lights.setText(str(tmp_path / "data"))
    page.folder.setText(str(raw))
    page.scan_button.click()
    assert sent[-1] == (str(raw), str(tmp_path / "data"))  # the BDF folder and the light folder, each for its role
    qtbot.waitUntil(lambda: page.table.rowCount() == 6, timeout=60000)
    assert page.output.text() == str(tmp_path / "data" / "calibrated")  # the output goes beside the lights
    page.lights.clear()
    page.output.clear()
    window.scan_raw(str(raw)).result(60)
    qtbot.waitUntil(lambda: page.table.rowCount() == 6 and bool(page.output.text()), timeout=5000)
    assert page.run_button.isEnabled() and "dark" in page.warnings.toPlainText()  # no darks/flats: reported
    assert "no dark frames" in page.warnings.toPlainText() and "scaled" not in page.warnings.toPlainText()
    assert page.output.text().endswith("calibrated")
    page.linearity.setText("0 one")
    page.run_button.click()
    assert "Linearity" in page.result.text()  # not understood: nothing runs
    page.linearity.setText("0, 1")  # identity: the result must not change
    page.run_button.click()
    qtbot.waitUntil(lambda: "3" in page.result.text(), timeout=60000)
    kinds = sorted(f["kind"] for f in window.engine.project.files())
    assert kinds == ["calibrated"] * 3 + ["master"]
    assert abs(np.median(fits.getdata(raw / "calibrated" / "l0.fits")) - 1000) < 5
    # step 4: the calibrated lights go to the Photometry page, which opens
    assert page.photometry_button.isEnabled()
    page.photometry_button.click()
    assert window.current_workspace() == "photometry" and len(window.photometry_page.images) == 3
    # a frame's type can be changed on the page: a light taken for a bias is not calibrated as a light
    from astrowb.ui.calibrate_edits import edit_kind

    edit_kind(page, 3, 1)
    box = page.table.cellWidget(3, 1)
    box.activated.emit(box.findData("unknown"))
    assert page.frames[3]["kind"] == "unknown" and "unknown" in page.table.item(3, 1).text()
    assert "ignored" in page.warnings.toPlainText()


def test_photometry_page_click_measure_minimum(window, qtbot, tmp_path):
    """Synthetic transit: three stars drift across frames, the target dims by 3 % mid-series."""
    rng = np.random.default_rng(2)
    y, x = np.mgrid[:60, :80]
    stars = [(30, 20, 20000.0), (55, 40, 15000.0), (15, 45, 12000.0)]  # x, y, flux
    paths = []
    for i in range(30):
        dx, dy = 0.3 * i, -0.2 * i
        img = rng.normal(100, 3, (60, 80))
        for k, (sx, sy, f) in enumerate(stars):
            f = f * (0.97 if (k == 0 and 10 <= i < 20) else 1.0)
            img += f / (2 * np.pi * 1.5**2) * np.exp(-((x - sx - dx) ** 2 + (y - sy - dy) ** 2) / (2 * 1.5**2))
        h = fits.Header({"DATE-OBS": f"2026-10-01T20:{i:02d}:00", "EXPTIME": 30.0, "GAIN": 2.0})
        p = tmp_path / f"f{i:02d}.fits"
        fits.PrimaryHDU(img.astype(np.float32), h).writeto(p)
        paths.append(p)
    page = window.photometry_page
    page.set_images(paths)
    for sx, sy, _ in stars:
        page._clicked(sx, sy)
    # a click snaps onto its star's centre
    assert np.allclose(page.target, (30, 20), atol=0.05) and len(page.comps) == 2 and page.measure_button.isEnabled()
    page.coord.setText("02:04:10 +46:41:16")
    page.measure_button.click()
    qtbot.waitUntil(lambda: page.light_curve is not None, timeout=60000)
    rel = np.array(page.light_curve["rel_flux"])
    assert abs(rel[12] / rel[2] - 0.97) < 0.01 and page.light_curve["time_scale"] == "BJD_TDB"
    # the Checks tab (PHO-33) saw a clear night; flagged points leave through the undoable exclusion
    assert "No frame flagged" in page.checks.verdict.text() and not page.checks.leave_out.isEnabled()
    page.checks.flags = {"cloud": [3, 4]}
    page.checks.leave_out_flagged()
    assert len(page.light_curve["rel_flux"]) == 28
    page.undo_stack.undo()
    assert len(page.light_curve["rel_flux"]) == 30
    # the exact transit (PHO-26): without a period it asks for one, with one the fit's sentence comes back
    page.transit_button.click()
    assert "period" in page.transit_result.text()
    page.period.setText("0.5")
    page.transit_button.click()
    qtbot.waitUntil(lambda: page.transit_result.text().startswith("Mid-transit"), timeout=60000)
    assert page.transit_details.isEnabled()  # the parameter table and the model over the curve
    assert "this work (transit fit)" in window.oc_page.text.toPlainText()  # the mid-time is ready for O−C
    window.oc_page.text.clear()  # by hand too: the button adds the times however Automatic steps is set
    page.to_oc_button.click()
    assert "this work (transit fit)" in window.oc_page.text.toPlainText()
    from astrowb.ui.area_windows import _save_all

    saved = _save_all(window.area_windows["photometry"], page, str(tmp_path / "all"))  # File → Export → Save all
    assert page.save_all_button.parentWidget() is page.export_button.parentWidget()  # in the Report stage
    assert "No AAVSO exoplanet file: it needs your AAVSO observer code" in page.result.text()  # what is missing
    from astrowb.engine import automation
    from astrowb.ui.area_windows import _save_recipe

    recipe = automation.load(_save_recipe(window.area_windows["photometry"], page, str(tmp_path / "r.json")))
    assert recipe["steps"][0]["step"] == "photometry.light_curve" and len(recipe["inputs"]["images"]["value"]) == 30
    assert {p.name for p in saved} >= {"light_curve.lc.ecsv", "measurements.csv", "stars.json", "transit_fit.json"}
    from astrowb.ui.kit.table_view import DataTable
    from astrowb.ui.photometry_transit import details_dialog
    from astrowb.ui.plot.view import PlotView

    dlg = details_dialog(page, *page.transit_fit)
    assert len(dlg.findChild(PlotView).figure.panels) == 2 and dlg.findChild(PlotView).failed is None
    view = dlg.findChild(DataTable).table
    names = [view.item(r, 0).text() for r in range(view.rowCount())]
    assert {"tc", "k", "a_rs", "b", "depth_ppt", "t14_h", "chi2r", "beta"} <= set(names)
    dlg.close()
    # File → Export → Light-curve file (PHO-48): the measured dict comes back whole
    from unittest.mock import patch

    from PySide6.QtWidgets import QFileDialog

    from astrowb.photometry import lcfile

    win = window.area_windows["photometry"]
    act = next(a for m in win.file_menu.actions() if m.menu() for a in m.menu().actions() if ".lc.ecsv" in a.text())
    target = tmp_path / "n.lc.ecsv"
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
        act.trigger()
    assert lcfile.read(target)["rel_flux"] == page.light_curve["rel_flux"]
    out = tmp_path / "lc.csv"
    from astrowb.ui.photometry_page import export_csv

    export_csv(page.light_curve, out)
    assert out.read_text().splitlines()[0].startswith("BJD_TDB,rel_flux")
    # the measurements table (plans/photometry.md item 6): every frame, AstroImageJ's names, filter, export, click
    t = page.meas_table
    heads = [t.horizontalHeaderItem(j).text() for j in range(t.columnCount())]
    assert t.rowCount() == 30 and {"Label", "BJD_TDB", "Source-Sky_T1", "Sky/Pixel_C2", "rel_flux_T1"} <= set(heads)
    page.meas_filter.setText("slice <= 5")
    page._fill_measurements()
    assert t.rowCount() == 5
    page.meas_filter.setText("bogus > 1")
    page._fill_measurements()
    assert page.meas_note.text().startswith("no column bogus")
    page.meas_filter.setText("")
    page._fill_measurements()
    page._toggle_measurement_column("JD_UTC", False)
    qtbot.waitUntil(lambda: "JD_UTC" not in page._meas_shown)
    table = page.export_measurements(tmp_path / "m.csv")
    assert open(table).readline().startswith("Label,slice,J.D.-2400000,HJD_UTC,BJD_TDB")
    page._measurement_row(7, 0)
    assert page.shown == 7


def test_oc_page_fit_and_errors(window):
    page = window.oc_page
    t0, p = 2455867.402743, 2.1500082
    rng = np.random.default_rng(4)
    lines = [f"{t0 + e * p + rng.normal(0, 0.0003):.6f} 0.0003 I" for e in (-500, -120, 0, 300, 700, 1050)]
    lines.append(f"{t0 + 400.5 * p:.6f} 0.0004 II")
    page.text.setPlainText("\n".join(lines))
    page.t0.setText(str(t0))
    page.period.setText(str(p))
    f = page.run_fit()
    assert f is not None and abs(f.period - p) < 3 * f.period_err
    assert "P = 2.150008" in page.result.text() and len(page.plot.figure.panels) == 2
    page.period.setText("abc")
    assert page.run_fit() is None and page.result.text().startswith("Give the period in days")


def test_stack_from_calibrate_page(window, qtbot, tmp_path):
    rng = np.random.default_rng(0)
    paths = []
    for i in range(4):
        img = rng.normal(100, 5, (40, 50))
        img[20 + i // 2, 25 + i] += 3000
        p = tmp_path / f"c{i}.fits"
        fits.PrimaryHDU(img.astype(np.float32)).writeto(p)
        paths.append(str(p))
    page = window.calibrate_page
    page.output.setText(str(tmp_path))
    page.show_result({"calibrated": paths, "masters": []})
    assert page.stack_button.isEnabled()
    page.stack_button.click()
    qtbot.waitUntil(lambda: (tmp_path / "stack.fits").exists() and window.current_workspace() == "image", timeout=60000)
    assert fits.getheader(tmp_path / "stack.fits")["NCOMBINE"] == 4


def test_aavso_dialog_values(qtbot):
    from astrowb.ui.aavso_dialog import AavsoDialog

    d = AavsoDialog(2)
    qtbot.addWidget(d)
    d.star.setText("HAT-P-32")
    d.obscode.setText("xyz")
    d.mags.setText("11.2; 11.85")
    d.notes.setText("clear, calm")
    v = d.values()
    assert v["comp_mags"] == [11.2, 11.85] and v["obscode"] == "XYZ" and v["notes"] == "clear; calm"


def test_period_search_tab(window, qtbot):
    page = window.period_page
    t = np.linspace(0, 10, 400)
    page.set_light_curve(t, 1 + 0.05 * np.sin(2 * np.pi * t / 0.731), "test")
    page.p_min.setValue(0.2)
    page.p_max.setValue(3.0)
    page.search_button.click()
    qtbot.waitUntil(lambda: page.best is not None, timeout=60000)
    assert abs(page.best - 0.731) < 0.002
    assert window.lightcurve_page.count() == 7  # O−C: own window (I6d (4)); OC-3; Many stars; PER-9
    page.phase_bins.setValue(20)  # binned mean curve drawn over the folded points
    assert [x.name for x in window.period_page.plot.figure.panels[1].series][-1] == "binned mean"

    rng = np.random.default_rng(3)  # an eclipsing binary: with the period known, outliers are judged in phase
    t = np.sort(np.concatenate([n * 1.7 + rng.uniform(0, 0.3, 120) for n in range(25)]))
    ph = (t / 0.8137 + 0.5) % 1 - 0.5
    y = 1 - 0.4 * np.exp(-0.5 * (ph / 0.025) ** 2) + rng.normal(0, 0.005, t.size)
    y[17] = 1.3
    page.set_light_curve(t, y, "binary")
    page.best, page.periodogram = 0.8137, {"periods": [0.8137], "power": [1.0]}
    page._clip()
    assert 1.3 not in page.flux and len(page.time) >= t.size - 10  # the eclipses stay

    # errors travel with the points: error bars, every edit, and the weights of the search
    e = np.full(t.size, 0.005)
    page.set_light_curve(t, y, "binary with errors", err=e)
    page.best = None
    page._plot_light_curve()
    assert page.plot.figure.panels[0].series[0].yerr is not None  # error bars drawn
    page._clip()
    assert len(page.err) == len(page.time)
    flux_before, err_before = np.asarray(page.flux), np.asarray(page.err)
    page._convert()  # to magnitudes: σm = 1.0857 σF / F
    assert np.allclose(page.err, 2.5 / np.log(10) * err_before / flux_before)
    page.bin_minutes.setValue(30)
    page._bin()
    assert page.err is not None and len(page.err) == len(page.time)
    sent = []
    page.search_requested.connect(lambda tt, ff, params: sent.append(params))
    page._search()
    assert len(sent[-1]["err"]) == len(page.time)


def test_oc_asks_for_the_ephemeris(window):
    oc = window.oc_page
    oc.text.setPlainText("2460500.31 0.001 I\n2460510.08 0.001 I\n2460520.66 0.001 I")
    oc.fit_button.click()
    assert oc.result.text() == "Give the period in days, or the star's name and Look up." and oc.fit_result is None
    oc.t0.setText("2460500.31")
    oc.period.setText("0.8137")
    oc.fit_button.click()
    assert oc.fit_result is not None


def test_frequency_analysis_and_light_curve_editing(window, qtbot):
    page, freq = window.period_page, window.lightcurve_page.frequency_page
    rng = np.random.default_rng(2)
    t = np.concatenate([n + np.linspace(0, 0.3, 120) for n in range(6)])
    y = 1 + 0.05 * np.sin(2 * np.pi * 5.3 * t) + 0.02 * np.sin(2 * np.pi * 8.1 * t) + rng.normal(0, 0.002, t.size)
    y[10] = 3.0
    page.set_light_curve(t, y, "test")
    page.clip_sigma.setValue(5)
    page._clip()
    assert len(page.time) == t.size - 1
    page._bin()  # 5-minute bins
    assert len(page.time) < t.size - 1
    page._convert()
    assert page.magnitudes and max(page.flux) < 0.1
    page._undo()
    assert len(page.time) == t.size and not page.magnitudes
    page._clip()
    freq.f_max.setValue(15)
    freq.clean.setChecked(True)
    freq.button.click()
    qtbot.waitUntil(lambda: freq.result is not None, timeout=60000)
    found = sorted(float(v) for v in freq.table.model.table.columns[0])
    assert len(found) == 2 and abs(found[0] - 5.3) < 0.01 and abs(found[1] - 8.1) < 0.01
    assert len(freq.result["clean_spectrum"]) == len(freq.result["grid"])
    assert freq.maxima.model.rowCount() >= 4
    freq.to_oc.click()
    assert window.oc_page.text.toPlainText().count("maximum") == freq.maxima.model.rowCount()
    assert window.area_windows["oc"].isVisible()  # sent to the O−C window, opened to show them


def test_suggest_comparisons():
    from astrowb.photometry.aperture import suggest_comparisons

    rng = np.random.default_rng(1)
    y, x = np.mgrid[:120, :160]
    img = rng.normal(100, 3, (120, 160))
    stars = {
        "target": (80, 60, 5000),
        "good": (40, 30, 6000),
        "close_pair": (120, 90, 5000),
        "neighbour": (126, 92, 5000),
        "faint": (40, 90, 800),
        "saturated": (130, 30, 90000),
        "edge": (3, 60, 5000),
    }
    for sx, sy, f in stars.values():
        img += f / (2 * np.pi * 1.5**2) * np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2 * 1.5**2))
    img = np.minimum(img, 4000)  # saturation
    picks = suggest_comparisons(img, (80, 60), r_out=16)
    assert len(picks) == 1 and abs(picks[0][0] - 40) < 1 and abs(picks[0][1] - 30) < 1
    assert suggest_comparisons(img, (80, 60), r_out=16, offsets=[(0, 0), (-30, 0)]) == []  # drifts off the edge
    from astrowb.photometry.aperture import judge_pixels

    rows = judge_pixels(img, (80, 60), r_out=16)  # PHO-17 without a solution: every star with its reason
    verdict = {name: next((r["verdict"] for r in rows if np.hypot(r["x"] - sx, r["y"] - sy) < 4), None)
               for name, (sx, sy, _f) in stars.items() if name != "target"}  # fmt: skip
    assert verdict["good"] == "chosen" and verdict["faint"] == "too_faint" and verdict["edge"] == "edge"
    assert "neighbour" in (verdict["close_pair"], verdict["neighbour"])  # the pair is found as one star at least
    assert verdict["saturated"] in ("saturated", "too_bright")  # clipped at the limit: brighter than 2× too


def test_plan_page_resolve_and_plan(window, qtbot):
    from PySide6.QtCore import QDate

    page = window.plan_page
    page.lat.setValue(36.82)
    page.lon.setValue(30.34)
    page.date.setDate(QDate(2026, 11, 15))
    page.target_input.setText("02:04:10.3 +46:41:16")  # coordinates: no network needed
    page._add()
    qtbot.waitUntil(lambda: page.table.rowCount() == 1, timeout=60000)
    page.table.item(0, 3).setText("2455867.402743")
    page.table.item(0, 4).setText("2.1500082")
    page.table.item(0, 5).setText("0.13")
    page.utc_offset.setValue(3.0)  # Turkey; Auto takes this computer's time zone
    page.plan_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=120000)
    assert page.result["dusk"] and len(page.result["targets"][0]["alt"]) > 200
    assert window.settings.get("site")["lat"] == 36.82 and window.settings.get("plan.utc_offset") == 3.0
    # the chart is in English (for papers) with the local time under the UTC axis
    panel = page.plot.figure.panels[0]
    assert (
        panel.x.label == "UTC (hours)"
        and panel.top.label.startswith("Local time (UTC+3)")
        and panel.y.label == "Altitude (°)"
    )
    assert panel.y.limits == (0, 90)  # the whole sky above the horizon, not from the lowest altitude
    from astrowb.ui.plot.toolbar import PlotToolbar

    dlg = page.findChild(PlotToolbar).pop_out()
    assert dlg is not None and dlg.isVisible()
    dlg.close()
    assert page.minimumSizeHint().height() < 300  # the fields scroll; the chart is never cut on a short window
    if page.events.rowCount():
        utc, local = page.events.item(0, 3).text()[11:16], page.events.item(0, 4).text()
        assert (int(local[:2]) - int(utc[:2])) % 24 == 3 and local[3:] == utc[3:]
    page.utc_offset.setValue(page.utc_offset.minimum())
    assert page.utc_offset.text() == "Auto" and -12 <= page.local_offset(2461360.0) <= 14
    page.table.item(0, 4).setText("x")
    page._plan()
    assert page.status.text().startswith("Row 1")
    page.table.item(0, 4).setText("2.1500082")
    page.table.item(0, 0).setText("Other")
    page._plan()  # asked again, the new night not back yet: the schedule is of the night shown, with its own targets
    page.make_schedule()


def test_echelle_tab_identifies_lines_with_order_numbers(window):
    tab = window.spectro_page.echelle_tab
    arc = np.zeros((3, 200))
    arc[:, 50] = arc[:, 120] = 100
    tab.first_order.setValue(40)
    tab.direction.setCurrentIndex(1)  # numbers decrease upwards
    tab.show_result(
        {"n_orders": 3, "flux": arc.tolist(), "arc": arc.tolist(), "arc_peaks": [[50.0, 120.0]] * 3, "solution": None}
    )
    tab.order_view.setValue(2)
    tab._plot_clicked(tab._arc_panel, 118.0, 0.0)  # a click on the arc plot
    assert tab.guesses.item(0, 0).text() == "38" and tab.guesses.item(0, 1).text() == "120.00"
    tab.guesses.item(0, 2).setText("5000.5")
    assert tab._guesses() == [[38.0, 120.0, 5000.5]]
    tab._run(True)  # no science frame yet: refused with a message, nothing emitted
    assert tab.status.text()


def test_models_page_fits_a_light_curve(window, qtbot, tmp_path):
    from astrowb.models import fit
    from astrowb.ui.kit.widgets import PlotCanvas

    truth = {
        "period": 1.7,
        "t0": 2459500.25,
        "r_sum": 0.3,
        "k": 0.6,
        "incl": 86.0,
        "j": 0.5,
        "ecosw": 0.0,
        "esinw": 0.0,
        "l3": 0.0,
    }
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(2459500, 2459510, 800))
    f = fit.model(t, truth, (0.4, 0.2), (0.4, 0.2)) + rng.normal(0, 0.003, len(t))
    path = tmp_path / "lc.csv"
    path.write_text("BJD_TDB,rel_flux,rel_flux_err\n" + "\n".join(f"{a},{b},0.003" for a, b in zip(t, f, strict=True)))
    page = window.models_page
    assert window.workspaces["orbits"][1] is page
    page.file.edit.setText(str(path))
    for r, name in enumerate(("period", "t0")):
        page.table.item(r, 1).setText(str(truth[name]))
    page.table.item(4, 1).setText("84")  # inclination start
    page.fit_button.click()
    qtbot.waitUntil(lambda: page.result is not None, timeout=60000)
    assert abs(page.result["params"]["incl"] - 86) < 4 * page.result["errors"]["incl"]
    assert "i = " in page.status.text()
    page.set_orbit({"k2": 100.0, "m1_sin3i": 1.0})
    assert page.use_orbit.isEnabled()
    model = tmp_path / "phoebe_model.txt"
    model.write_text(
        "\n".join(f"{p} {v}" for p, v in zip(page.result["model_phase"], page.result["model_flux"], strict=True))
    )
    page.load_overlay(model)
    assert page.overlay is not None and np.all(np.isfinite(page.overlay[1]))  # a curve to draw, not NaN
    samples = np.random.default_rng(1).normal([86.0, 0.3], [0.2, 0.01], (500, 2)).tolist()
    mcmc = {"params": {"incl": (86.0, 0.2, 0.2), "r_sum": (0.3, 0.01, 0.01)}, "names": ["incl", "r_sum"]}
    mcmc["params"]["t0"] = (2459500.251234, 3e-5, 3e-5)
    page.show_fit(page.result | {"mcmc": mcmc | {"samples": samples, "acceptance": 0.4}})
    assert "MCMC (acceptance 0.40)" in page.status.text() and not page.posterior_button.isHidden()
    assert "t0 = 2459500.251234" in page.status.text()
    rows, caption = page.fit_table()  # MCMC values where sampled, the covariance elsewhere, fixed ones marked
    names = {r[0]: r for r in rows}
    assert names["incl"][1:3] == (86.0, 0.2) and names["t0"][1] == 2459500.251234 and "MCMC" in caption
    assert names["l3 (fixed)"][2] is None and "800 points" in caption and "r1" in names
    t = page.parameters_view.table  # the Parameters results tab: names in words, fixed ones marked
    shown = {t.item(i, 0).text(): [t.item(i, c).text() for c in range(4)] for i in range(t.rowCount())}
    assert "Period (d) (fixed)" in shown and "Third light (fixed)" in shown and shown["r1"][1] != ""
    dlg = page.show_posterior()
    assert len(dlg.findChildren(PlotCanvas)[0].figure.axes) == 4
    dlg.close()
    path.write_text("not a light curve\n")  # a failed fit says why on the page, not "Fitting…" for ever
    page.fit_button.click()
    qtbot.waitUntil(lambda: page.status.text() != "Fitting…", timeout=60000)
    assert "i = " not in page.status.text()


def test_spectroscopy_instrument_profiles(window):
    page = window.spectro_page
    for mode in ("expert", "basic"):  # in the window the order of work is in the job buttons; the box stays folded
        window.set_ui_mode(mode)  # (interface I4c, plans/spectroscopy.md step 1.4) until the owner decides on it
        assert not page.steps.content.isVisibleTo(page) and page.steps.parent() is not None
    from PySide6.QtWidgets import QLabel

    assert "Telluric" in page.steps.content.findChild(QLabel).text()
    page.steps.set_expanded(False)
    page.echelle_tab.orientation.axis.setCurrentIndex(1)
    page.echelle_tab.orientation.reverse.setChecked(True)
    page.echelle_tab.fibre.setChecked(True)
    page.echelle_tab.first_order.setValue(88)
    page.reduce_tab.width.setValue(14)
    page.save_profile("coude test")
    assert page.profile.currentText() == "coude test"
    page.echelle_tab.restore({})
    page.reduce_tab.width.setValue(10)
    assert not page.echelle_tab.fibre.isChecked()
    page.apply_profile("coude test")
    assert page.echelle_tab.fibre.isChecked() and page.echelle_tab.first_order.value() == 88
    assert page.reduce_tab.width.value() == 14
    params = page.echelle_tab.orientation.params()
    assert params == {"orientation": "y", "reverse": True}
    assert "coude test" in window.settings.get("spectroscopy.profiles")


def test_photometry_live_mode(window, qtbot, tmp_path):
    import os

    from test_live import STARS, write_frames

    folder = tmp_path / "night"
    folder.mkdir()
    paths = write_frames(folder, 6)
    page = window.photometry_page
    assert page.start_live(str(folder)) is False  # no stars yet: the first frame is shown to click them
    assert page.images == [paths[0]]
    for sx, sy, _ in STARS:
        page._clicked(sx, sy)
    assert page.start_live(str(folder)) is True
    qtbot.waitUntil(lambda: page.light_curve is not None and len(page.light_curve["rel_flux"]) == 6, timeout=30000)
    # a new frame arrives during the night
    more = write_frames(tmp_path, 7)[-1]
    new = folder / "f06.fits"
    os.replace(more, new)
    os.utime(new, (1, 1))
    page.poll_live()
    qtbot.waitUntil(lambda: len(page.light_curve["rel_flux"]) == 7, timeout=30000)
    page.stop_live()


def test_remote_sensing_page(window, qtbot, tmp_path):
    from test_remotesensing import scene

    path, water, veg = scene(tmp_path)
    page = window.rs_page
    assert window.workspaces["remotesensing"][1] is page
    page.open(str(path))
    assert "EPSG:32635" in page.info.text() and page.roles["NIR"].currentText() == "B4"
    page.index.setCurrentIndex(page.index.findText("NDVI"))
    page._preset(page.index.findText("NDVI"))
    assert page.expression.text() == "(B4 - B3) / (B4 + B3)"
    page.compute_button.click()
    qtbot.waitUntil(lambda: "scene_ndvi" in page.products, timeout=60000)
    assert (tmp_path / "scene_ndvi.tif").exists() and page.show_combo.currentText() == "scene_ndvi"
    # the viewer shows north up: the top-left image pixel is at the top of the view
    page._hover(1, page.raster.shape[0], 0.0)  # viewer pixel (1, ny) in FITS convention = image (0, 0)
    assert "pixel 0, 0" in page.readout.text() and "X 500015.00" in page.readout.text()
    page._clicked(70.0, page.raster.shape[0] - 1 - 10.0)
    assert len(page.plot.figure.panels) == 1
    page.expression.setText("os.system('x')")
    page._compute()
    assert "not allowed" in page.status.text()


def test_image_process_menu(window, qtbot, fits_file):
    window.open_fits(fits_file)
    assert window.process_menu.isEnabled()
    window.process_image("bin", {"factor": 2})
    qtbot.waitUntil(lambda: window.current_path.name.endswith("_bin.fits"), timeout=60000)
    assert window.viewer.data.shape[0] > 0
    window.process_dialog(("flip", {"axis": "x"}))
    qtbot.waitUntil(lambda: "_bin_flip" in window.current_path.name, timeout=60000)
    window.process_dialog(("ddp", {}))
    qtbot.waitUntil(lambda: "_ddp" in window.current_path.name, timeout=60000)
    window.process_image("deconvolve", {"fwhm": 2.5, "iterations": 3})
    qtbot.waitUntil(lambda: "_deconvolve" in window.current_path.name, timeout=60000)


def test_automation_page_template_sequence_build_save_run(window, qtbot, fits_file, tmp_path):
    window.settings.set("dialog.automation_run_plan_skip", True)  # no modal plan in the test
    page = window.automation_page
    names = [page.list.item(i).text() for i in range(page.list.count())]
    page.list.setCurrentRow(next(i for i, n in enumerate(names) if n.startswith("Eclipsing binary night")))
    assert [e["step"] for e in page.auto["steps"]][-1] == "timeseries.minimum"
    assert page.input_names() == ["folder", "output_dir", "target_xy"]
    page.sequence_button.click()  # the observing part fills the Observe page
    assert window.current_workspace() == "observe"
    obs = window.observe_page
    assert obs.seq_start.text() == "dusk" and obs.seq_end.text() == "dawn"
    assert obs.exposures.rowCount() == 1 and obs.exposures.item(0, 1).text() == "V"
    assert obs.sequence_spec()["targets"][0]["exposures"][0]["exptime"] == 60

    page.new()  # build one from scratch: copy a FITS file twice
    page.add_step("fits.save_as")
    page.add_step("fits.save_as")
    t = page.settings_table
    rows = {t.item(r, 0).data(0x0100)[1]: r for r in range(t.rowCount())}  # Qt.UserRole
    t.item(rows["source"], 1).setText("destination")
    t.item(rows["destination"], 1).setText("{second}")
    assert "overwrite" not in rows  # a described setting is in the form made from the step (AUT-1 item 5)
    page.step_form.rows["overwrite"].control.setChecked(True)
    assert page.auto["steps"][1] == {
        "step": "fits.save_as",
        "inputs": {"source": "destination", "destination": "{second}"},
        "params": {"overwrite": True},
    }
    assert page.input_names() == ["source", "destination", "second"]
    page._run()
    assert page.status.text().startswith("Cannot run")  # nothing filled in yet
    for name, value in (("source", fits_file), ("destination", tmp_path / "a.fits"), ("second", tmp_path / "b.fits")):
        page.edits[name].setText(str(value))
    page.save_as("Copy twice")
    assert page.list.currentItem().text() == "Copy twice" and page.edits["second"].text().endswith("b.fits")
    page._run()
    qtbot.waitUntil(lambda: page.status.text() == "Finished.", timeout=60000)
    assert (tmp_path / "b.fits").exists() and "b.fits" in page.result.toPlainText()


def test_guide_categories_translations_and_search(window, qtbot):
    import re

    from astrowb.ui import guide_page, i18n
    from astrowb.ui.i18n import LANGUAGES

    en, tr = guide_page.load("en"), guide_page.load("tr")
    assert len(en) >= 12
    for lang in LANGUAGES:  # every interface language has its own complete guide, bundled (no online translation)
        assert sorted(p.name for p in (guide_page.GUIDE / lang).glob("*.md")) == [
            p.name for p in sorted((guide_page.GUIDE / "en").glob("*.md"))
        ]
        own = guide_page.load(lang)
        if lang in i18n.COMPLETE:  # German and Spanish chapters are brought up to date before 1.0 (PLAN.md R0)
            assert [len(t) for _, _, t in own] == [len(t) for _, _, t in en]  # translated topic by topic
        assert all(intro and topics for _, intro, topics in own)
        for _, _, topics in own:
            for _, text in topics:
                for image in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
                    assert image.startswith(f"images/{lang}/") and (guide_page.GUIDE / image).exists(), image
    assert tr[0][0] == "Başlarken" and guide_page.load("xx")[0][0] == en[0][0]  # no translation: English
    page = window.workspaces["guide"][1]
    window.show_workspace("guide")
    assert page.tree.topLevelItemCount() == len(en)
    assert "Getting started" in page.text.toPlainText()
    hits = page.filter("dither PHD2")
    assert 0 < hits < 10 and "dither" in page.text.toPlainText().lower()
    assert page.filter("no-such-word-anywhere") == 0
    page.filter("")
    assert not any(page.tree.topLevelItem(i).isHidden() for i in range(page.tree.topLevelItemCount()))
    # UI-7 item 1: every topic has a stable anchor, the same in every language; the heading shows no anchor
    english = guide_page.anchors("en")
    assert len(english) == sum(len(t) for _, _, t in en)
    for lang in LANGUAGES:
        assert set(guide_page.anchors(lang)) == set(english)
    assert "{#" not in page.text.toPlainText()
    assert page.show_anchor("photometry-apertures") and page.tree.currentItem().text(0) == "Apertures"
    assert not page.show_anchor("no-such-anchor")


def test_automation_processes_the_night_when_the_sequence_ends(window, qtbot, fits_file):
    page = window.automation_page
    auto = {"name": "scan after the night", "steps": [{"step": "calibration.scan"}], "sequence": {"name": "t"}}
    page.set_automation(auto)
    assert page.after_night.isVisibleTo(page)
    page.after_night.setChecked(True)
    page.sequence_button.click()
    assert window.current_workspace() == "observe" and window.observe_page.seq_name.text() == "t"
    window.observe_page.sequence_finished.emit(str(fits_file.parent))
    assert page.edits["folder"].text() == str(fits_file.parent)
    qtbot.waitUntil(lambda: page.status.text() == "Finished.", timeout=60000)
    assert "frame.fits" in page.result.toPlainText()
    window.observe_page.sequence_finished.emit(str(fits_file.parent))  # not armed any more: nothing runs
    assert page.status.text() == "Finished."


def test_start_up_does_not_load_heavy_libraries(tmp_path):
    """Pages are built when first shown: opening the window must not import the science stack."""
    import subprocess
    import sys

    code = (
        "import sys; from PySide6.QtWidgets import QApplication; app = QApplication([]);"
        "from astrowb.settings import Settings; from astrowb.ui.main_window import MainWindow;"
        f"w = MainWindow(Settings(__import__('pathlib').Path({str(tmp_path)!r}))); w.show(); app.processEvents();"
        "heavy = [m for m in ('matplotlib', 'scipy.optimize', 'scipy.signal', 'astropy.coordinates')"
        " if m in sys.modules];"
        "w.engine.shutdown(); print(heavy)"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert out.stdout.strip().splitlines()[-1] == "[]", out.stdout + out.stderr


def test_update_check(window, qtbot):
    from astrowb import updates

    assert updates.version_tuple("v1.10.2") > updates.version_tuple("1.9.9")
    assert updates.check(lambda: {"version": "0.0.1", "url": "u"}, current="0.0.1") == (None, None)
    newer, err = updates.check(lambda: {"version": "2.0.0", "url": "https://x/r"}, current="0.0.1")
    assert newer["version"] == "2.0.0" and err is None

    def offline():
        raise OSError("no network")

    assert updates.check(offline) == (None, "no network")
    window.check_updates(fetch=lambda: {"version": "99.0", "url": "https://x/r", "notes": "- Faster photometry"})
    qtbot.waitUntil(lambda: hasattr(window, "update_box") and window.update_box.isVisible(), timeout=10000)
    assert "99.0" in window.update_box.text() and "https://x/r" in window.update_box.text()
    assert window.update_box.detailedText() == "- Faster photometry"  # what changed (ARC-20 item 4)
    window.update_box.close()


def test_night_schedule_goes_to_the_observe_page(window):
    from test_schedule import JD, TARGETS, night, target

    page = window.plan_page
    page.result, page._planned = night(target("A", JD[30]), target("B", JD[100])), TARGETS[:2]
    blocks = page.make_schedule()
    assert [b["name"] for b in blocks] == ["A", "B"]  # what Observing runs: no overhead rows (PLN-7)
    rows = [page.schedule_table.item(r, 3).text() for r in range(page.schedule_table.rowCount())]
    assert rows.count("slew, settle, centring") == 1 and len(rows) == 3  # the table shows the change of target
    page.send_button.click()
    obs = window.observe_page
    assert window.current_workspace() == "observe" and obs.plan_list.count() == 2
    spec = obs.sequence_spec()
    assert [t["name"] for t in spec["targets"]] == ["A", "B"]
    assert spec["targets"][0]["start"][10] == "T"  # ISO UTC, read by the observatory
    assert spec["targets"][1]["exposures"] == spec["targets"][0]["exposures"] and "end" in spec["targets"][1]
    obs.load_schedule([])
    assert len(obs.sequence_spec()["targets"]) == 1


def test_project_history_details_and_run_again(window, qtbot, fits_file, tmp_path):
    window.open_project(tmp_path / "p.astroproj")
    window.run_step(
        "fits.save_as", {"source": str(fits_file), "destination": str(tmp_path / "copy.fits")}, {"overwrite": True}
    )
    page = window.project_page
    qtbot.waitUntil(
        lambda: page.runs_table.model.rowCount() == 1 and page.runs_table.model.index(0, 1).data() == "done",
        timeout=60000,
    )
    assert not page.reproduce_button.isEnabled()
    page.runs_table.view.selectRow(0)
    text = page.details.toPlainText()
    assert "fits.save_as — done" in text and "copy.fits" in text and "astropy" in text  # inputs, outputs, versions
    (tmp_path / "copy.fits").unlink()
    assert page.reproduce_button.isEnabled() and page.reproduce_button.toolTip()
    page.rerun_button.click()
    qtbot.waitUntil(
        lambda: page.runs_table.model.rowCount() == 2 and page.runs_table.model.index(1, 1).data() == "done",
        timeout=60000,
    )
    assert (tmp_path / "copy.fits").exists() and window.engine.project.runs(full=False)[1]["params"] == {
        "overwrite": True
    }


def test_project_reproduce(window, qtbot, fits_file, tmp_path):
    window.open_project(tmp_path / "p.astroproj")
    window.run_step(
        "fits.save_as", {"source": str(fits_file), "destination": str(tmp_path / "copy.fits")}, {"overwrite": True}
    )
    page = window.project_page
    qtbot.waitUntil(
        lambda: page.runs_table.model.rowCount() == 1 and page.runs_table.model.index(0, 1).data() == "done",
        timeout=60000,
    )
    page.runs_table.view.selectRow(0)
    page.reproduce_button.click()
    qtbot.waitUntil(lambda: "Copies of the old products" in page.details.toPlainText(), timeout=60000)
    (report,) = (tmp_path / "reproduce").glob("run-1-*/report.txt")
    assert "identical" in report.read_text() and (report.parent / "original" / "copy.fits").exists()


def test_plan_page_target_with_ephemeris(window):
    page = window.plan_page
    page.add_target(
        {
            "name": "AI Dra",
            "ra": 250.68,
            "dec": 52.69,
            "t0": 2443300.444,
            "period": 1.1988146,
            "duration": 0.1439,
            "secondary": True,
            "source": "VSX",
        }
    )
    t = page.targets()[-1]
    assert t["t0"] == 2443300.444 and t["period"] == 1.1988146 and t["duration"] == 0.1439 and t["secondary"]


@pytest.mark.parametrize("lang", ["en", "tr", "de", "es"])
def test_window_fits_a_small_laptop_screen_in_every_language(qapp, qtbot, tmp_path, lang):
    """Long translations or crowded pages must scroll inside the page, never make the window bigger than
    a 1280 x 720 screen."""
    from astrowb.ui import i18n
    from astrowb.ui.main_window import MainWindow

    translators = i18n.install(qapp, lang)
    s = Settings(tmp_path)
    s.set("ui.language", lang)
    win = MainWindow(s)
    qtbot.addWidget(win)
    try:
        for key in win.workspaces:  # every page built
            win.show_workspace(key)
        hint = win.minimumSizeHint()
        assert hint.width() <= 1280 and hint.height() <= 720, (lang, hint)
    finally:
        win.engine.shutdown()
        for t in translators:
            qapp.removeTranslator(t)


def test_multi_extension_file_opens_the_chosen_image(window, tmp_path, monkeypatch):
    from astropy.io import fits

    path = tmp_path / "mef.fits"
    prim = fits.PrimaryHDU(header=fits.Header({"TELESCOP": "T1", "DATE-OBS": "2026-11-03T20:00:00"}))
    sci = fits.ImageHDU(np.ones((20, 30), np.float32), name="SCI")
    err = fits.ImageHDU(np.full((20, 30), 7.0, np.float32), name="ERR")
    fits.HDUList([prim, sci, err]).writeto(path)
    labels = []

    def choose(parent, title, text, items, *a):
        labels.extend(items)
        return items[1], True

    monkeypatch.setattr("PySide6.QtWidgets.QInputDialog.getItem", choose)
    assert window.open_fits(path, ask=True)
    assert labels == ["1: SCI (30 x 20)", "2: ERR (30 x 20)"]
    assert window.current_path.name == "mef_ERR_2.fits" and float(window.viewer.data.max()) == 7.0
    h = fits.getheader(window.current_path)
    assert h["TELESCOP"] == "T1" and "XTENSION" not in h  # the primary header's keywords travel with it
    assert fits.getdata(path, 2).max() == 7.0  # the original is untouched


def test_no_sidebar_and_collapsible_options(window, qtbot):
    """The owner had the sidebar removed (interface I6d (3)): the area blocks and the Window menu are the ways in;
    the main window's own pages (Start, Project, Guide) are in its Window menu."""
    from PySide6.QtWidgets import QListWidget

    assert not window.findChildren(QListWidget, "sidebar") and window.centralWidget() is window.pages
    window._fill_window_menu()
    pages = [a for a in window.window_menu.actions() if a.text() == window._titles["guide"]]
    pages[0].trigger()
    assert window.current_workspace() == "guide"
    window.show_workspace("photometry")
    assert window.current_workspace() == "photometry"
    page = window.calibrate_page
    assert page.more_options.content.isHidden() and page.stack_options.content.isHidden()  # closed at first
    page.more_options.button.click()
    assert not page.more_options.content.isHidden() and page.split_colour.isChecked()


def test_image_panel_in_its_own_window_and_photometry_other_tools(window, fits_file):
    page = window.image_page
    window.show()
    window.open_fits(fits_file)
    assert (
        page.floating and page.tabs.count() == 4
    )  # results go to small tool windows; Header, Levels, Layers, History stay
    page.measure_star(41.5, 31.5)  # the "star" of the test frame: as clicking it with the Star tool
    info, graph = page.tool_windows["info"], page.tool_windows["graph"]
    assert info.isVisible() and graph.isVisible() and page.info.model.rowCount() > 5
    assert info.windowFlags() & Qt.Tool and info.width() < 600  # small, over the main window, as in MaxIm DL
    info.close()  # closing only hides it: the next measurement brings it back
    page.measure_line(5, 5, 60, 40)
    assert info.isVisible()
    page.float_button.setChecked(False)  # back to the tabs beside the image
    assert page.tabs.count() == 6 and not page.tool_windows and page.info.parent() is not None
    page.measure_star(41.5, 31.5)
    assert page.tabs.currentWidget() is page.info
    page.float_button.setChecked(True)
    phot = window.photometry_page
    # live and polarimetry wait behind "Other tools" (a stage of the Photometry window, UI-16.1)
    assert not phot.live_button.isVisible() and phot.live_button.parent() is phot.pol_button.parent()
    win = window.area_windows["photometry"]
    assert win.stage_panels["tools"].isAncestorOf(phot.live_button)


def test_convert_many_images_from_the_file_menu(window, qtbot, fits_file, tmp_path):
    window.convert_dialog([str(fits_file)], str(tmp_path / "pictures"), "jpg")
    qtbot.waitUntil(lambda: (tmp_path / "pictures" / "frame.jpg").exists(), timeout=60000)


def test_many_open_images(window, qtbot, tmp_path):
    """Hundreds of files open at once as in MaxIm DL: a list with thumbnails, only the shown image is read; a
    process can run on all of them, the processed copies take their places and the originals stay unchanged."""
    from astrowb.io.fits import thumbnail

    paths = []
    for i in range(4):
        p = tmp_path / f"f{i}.fits"
        fits.PrimaryHDU(np.arange(1200, dtype=np.float32).reshape(30, 40) + 1000 * i).writeto(p)
        paths.append(str(p))
    assert thumbnail(paths[0], 8).shape == (6, 8)  # at most 8 pixels across, every 5th pixel
    page = window.image_page
    assert window.open_many(paths)
    assert page.open_paths() == paths and window.current_path.name == "f0.fits" and window.viewer.data[0, 0] == 0
    qtbot.waitUntil(lambda: not page.open_list.item(3).icon().isNull(), timeout=10000)
    window.next_action.trigger()
    assert window.current_path.name == "f1.fits" and window.viewer.data[0, 0] == 1000
    window.close_image()
    assert window.current_path.name == "f2.fits" and len(page.open_paths()) == 3
    window.apply_all_action.setChecked(True)
    window.process_image("flip", {"axis": "x"})
    qtbot.waitUntil(lambda: all("_flip" in p for p in page.open_paths()), timeout=60000)
    qtbot.waitUntil(lambda: window.current_path.name == "f2_flip.fits", timeout=10000)
    assert window.viewer.data[0, 0] == 2039 and fits.getdata(paths[2])[0, 0] == 2000
    window.apply_all_action.setChecked(False)
    window.close_image(everything=True)
    assert window.current_path is None and window.viewer.data is None and not page.open_paths()
    assert not window.process_menu.isEnabled()


def test_image_right_click_menu(window, tmp_path):
    """Right click on the image: measure the star, start photometry with it as the target, add comparisons,
    copy the position."""
    from PySide6.QtWidgets import QApplication

    yy, xx = np.mgrid[:60, :80]
    img = (
        100
        + 5000 * np.exp(-((xx - 30) ** 2 + (yy - 20) ** 2) / 4.0)
        + 3000 * np.exp(-((xx - 60) ** 2 + (yy - 40) ** 2) / 4.0)
    )
    paths = []
    for i in range(2):
        p = tmp_path / f"s{i}.fits"
        fits.PrimaryHDU(img.astype(np.float32), fits.Header({"DATE-OBS": f"2026-01-01T00:0{i}:00"})).writeto(p)
        paths.append(str(p))
    window.open_many(paths)
    menu = window.image_menu(30.0, 20.0)
    texts = [a.text() for a in menu.actions()]
    assert "Measure this star" in texts and "Zoom to &fit" in texts
    assert texts[0] == "Send the open images to Photometry"  # the plain way first, no star to choose
    menu.actions()[0].trigger()
    assert window.photometry_page.images == paths and window.current_workspace() == "photometry"
    window.photometry_page._clear()
    comp = next(a for a in menu.actions() if a.text() == "Photometry: add as a comparison star")
    assert not comp.isEnabled()  # no target yet
    next(a for a in menu.actions() if a.text() == "Measure this star").trigger()
    assert window.image_page.info.model.rowCount() > 3
    assert window.photometry_from_image(30.0, 20.0)
    phot = window.photometry_page
    assert phot.images == paths and phot.target == (30.0, 20.0) and window.current_workspace() == "photometry"
    comp = next(a for a in window.image_menu(60.0, 40.0).actions() if a.text() == comp.text())
    assert comp.isEnabled()
    comp.trigger()
    assert phot.comps == [(60.0, 40.0)]
    assert window._copy_position(29.0, 19.0) == "x=30.0 y=20.0" == QApplication.clipboard().text()


@pytest.mark.slow
def test_every_button_and_menu_survives_empty_input(window, qtbot, monkeypatch):
    """A user clicking anything in any order with nothing chosen: no unhandled error (dialogs answer Cancel)."""
    import subprocess

    from PySide6.QtGui import QDesktopServices
    from PySide6.QtWidgets import QAbstractButton, QDialog, QFileDialog, QInputDialog, QMenu, QMessageBox

    for name, value in (
        ("getOpenFileName", ("", "")),
        ("getOpenFileNames", ([], "")),
        ("getSaveFileName", ("", "")),
        ("getExistingDirectory", ""),
    ):
        monkeypatch.setattr(QFileDialog, name, staticmethod(lambda *a, v=value, **k: v))
    for name in ("information", "warning", "critical", "about"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(lambda *a, **k: QMessageBox.Ok))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.No))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.Cancel)
    for name in ("getText", "getItem", "getMultiLineText"):
        monkeypatch.setattr(QInputDialog, name, staticmethod(lambda *a, **k: ("", False)))
    monkeypatch.setattr(QInputDialog, "getDouble", staticmethod(lambda *a, **k: (0.0, False)))
    monkeypatch.setattr(QInputDialog, "getInt", staticmethod(lambda *a, **k: (0, False)))
    monkeypatch.setattr(QDialog, "exec", lambda self: 0)
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda *a, **k: True))
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no processes")))
    skip = ("Quit", "Exit", "Restart", "Tour", "tour", "Check for updates", "installation")
    clicked = 0
    for key, (_, page) in window.workspaces.items():
        window.show_workspace(key)
        root = window.area_windows.get(key) or page  # an area's window holds its panels too (Photometry, I5)
        for b in root.findChildren(QAbstractButton):
            if b.isEnabled() and b.isVisibleTo(root) and not any(s in b.text() for s in skip):
                b.click()
                clicked += 1
    for menu in window.menuBar().findChildren(QMenu):
        for a in menu.actions():
            if a.isEnabled() and not (a.menu() or a.isSeparator() or any(s in a.text() for s in skip)):
                a.trigger()
                clicked += 1
    assert clicked > 150  # pytest-qt fails the test on any exception raised in a slot


def test_settings_naming_old_side_panels_still_open(window, qtbot):
    """Pages used to be shown as panels beside the image; the owner had that removed once every area got a window of
    its own (interface I6d (1)). Settings saved by an older version that name such panels still open."""
    from PySide6.QtWidgets import QDockWidget

    from astrowb.ui.main_window import MainWindow

    window.settings.set("ui.panels", ["spectroscopy", "timeseries", "photometry"])  # saved by an older version
    again = MainWindow(window.settings)
    qtbot.addWidget(again)
    again.show()
    docks = [d.objectName() for d in again.findChildren(QDockWidget)]  # the background-tasks dock stays
    anatomy = (
        "panel_stages",
        "panel_inspector",
        "panel_files",
        "panel_result_plan",
        "panel_result_problems",
        "panel_result_report",
        "panel_result_log",
        "panel_result_history",
        "panel_result_graphs",
    )
    old = [n for n in docks if n.startswith("panel_") and n not in anatomy]
    assert not hasattr(again, "dock_page") and not old
    assert "Panels beside the image" not in [a.text() for a in again.view_menu.actions()]
    again.engine.shutdown()


def test_borders_drag_and_the_image_follows_the_window(window, qtbot, fits_file):
    """The inspector beside the image can be hidden (F10): the image gets more room and stays fitted; it stays fitted
    when the window changes size."""
    window.show()
    window.open_fits(fits_file)
    area = window.area_windows["image"]  # Images has its own window (interface I4.6)
    area.resize(1366, 768)
    viewer = window.viewer
    qtbot.waitUntil(lambda: viewer.width() > 100)
    before = viewer.width()

    def fitted():  # the whole image shown, touching two sides of the view
        rect, vp = viewer.mapFromScene(viewer.sceneRect()).boundingRect(), viewer.viewport()
        inside = rect.width() <= vp.width() + 2 and rect.height() <= vp.height() + 2
        return inside and (rect.width() >= vp.width() - 3 or rect.height() >= vp.height() - 3)

    assert fitted()
    area.docks["inspector"].hide()  # the header tabs folded away
    qtbot.waitUntil(lambda: viewer.width() > before + 200)
    qtbot.waitUntil(fitted)  # more room, the image still fitted to it
    big = viewer.transform().m11()
    area.resize(900, 600)  # a smaller window: the image shrinks with it, still whole
    qtbot.waitUntil(lambda: viewer.transform().m11() < big)
    assert fitted()


def test_photometry_star_picking(window, tmp_path):
    """A cross cursor with the aperture rings under the mouse, and a click on a marked star takes it off."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    yy, xx = np.mgrid[:60, :80]
    img = (
        100
        + 5000 * np.exp(-((xx - 30) ** 2 + (yy - 20) ** 2) / 4.0)
        + 3000 * np.exp(-((xx - 60) ** 2 + (yy - 40) ** 2) / 4.0)
    )
    p = tmp_path / "f.fits"
    fits.PrimaryHDU(img.astype(np.float32)).writeto(p)
    page = window.photometry_page
    page.set_images([str(p)])
    viewer = page.viewer
    assert page.results_dock.isHidden()  # nothing to show below the image yet: it has the whole height
    assert viewer.viewport().cursor().shape() == Qt.CrossCursor and len(viewer._hover_rings) == 3
    window.show()
    viewer.resize(400, 300)
    pos = viewer.mapFromScene(QPointF(31, 40))
    viewer.mouseMoveEvent(QMouseEvent(QMouseEvent.MouseMove, QPointF(pos), Qt.NoButton, Qt.NoButton, Qt.NoModifier))
    # the rings sit under the mouse (to the pixel rounding of the view)
    assert len([m for m in viewer._hover_items if m.data(0) is None]) == 3 and viewer._hover_items[
        0
    ].pos().x() == pytest.approx(31, abs=3)
    page._clicked(30.0, 20.0)
    page._clicked(60.0, 40.0)
    assert page.target == (30.0, 20.0) and page.comps == [(60.0, 40.0)]
    page._clicked(61.0, 40.5)  # on the comparison again: taken off, not marked twice
    assert page.comps == [] and len(viewer.marker_list) == 3
    # the lower panel (star table, light curve) came with the first star; Shift + wheel resizes the three rings
    assert not page.results_dock.isHidden()
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QWheelEvent

    r = (page.r_ap.value(), page.r_in.value(), page.r_out.value())
    wheel = QWheelEvent(QPointF(pos), QPointF(pos), QPoint(), QPoint(0, 120), Qt.NoButton, Qt.ShiftModifier,
                        Qt.NoScrollPhase, False)  # fmt: skip
    zoom = viewer.transform().m11()
    viewer.wheelEvent(wheel)
    assert (page.r_ap.value(), page.r_in.value(), page.r_out.value()) == tuple(v + 0.5 for v in r)
    assert viewer.transform().m11() == zoom  # the image kept its zoom
    assert viewer.marker_list[0][2] == r[0] + 0.5  # redrawn at the new size
    assert not page.show_what.isEnabled() and page.show_what.placeholderText()


def test_a_failed_lookup_is_reported_on_the_gui_thread(window, qtbot, tmp_path):
    """Target look-ups wrote their error into the Plan page from the task's callback, which runs on a background
    thread (a Qt widget touched from another thread can crash the application). on_fail runs on the GUI thread."""
    import threading

    got = []
    window.run_step(
        "calibration.scan",
        {"folder": str(tmp_path / "not-there")},
        on_fail=lambda msg: got.append((msg, threading.current_thread() is threading.main_thread())),
    )
    qtbot.waitUntil(lambda: bool(got), timeout=60000)
    assert "not-there" in got[0][0] and got[0][1]


def test_minimum_method_is_a_visible_choice_with_kvw_first(window):
    """Both methods are offered; eclipsing binaries (Kwee–van Woerden) are the default, transits one click away."""
    page = window.photometry_page
    sent = []
    page.minimum_requested.connect(lambda lc, params: sent.append(params["method"]))
    page.light_curve = {"time": [0.0, 1.0], "rel_flux": [1.0, 1.0]}
    assert page.kvw.isChecked() and not page.trapezoid.isChecked()
    page._minimum()
    page.trapezoid.setChecked(True)
    assert not page.kvw.isChecked()
    page._minimum()
    assert sent == ["kvw", "trapezoid"]
    from astrowb.ui.plot.spec import FigureSpec

    page.plot.set_figure(FigureSpec([]))  # a result arriving when nothing is plotted (an intermittent CI failure)
    page.show_minimum({"time": 0.5, "error": 0.001, "time_scale": "BJD_TDB", "method": "kvw"})
    assert "Minimum: 0.500000" in page.result.text()


def test_light_curve_page_saves_for_the_models_page_and_warns_about_aliases(qtbot, tmp_path):
    from astrowb.models.data import read_light_curve
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t = np.concatenate([np.linspace(0, 27, 300), np.linspace(700, 727, 300)])
    page.set_light_curve(t, 1 + 0.01 * np.sin(2 * np.pi * t / 0.3336), "W UMa (TESS 21, TESS 47)")
    page.save_csv(tmp_path / "lc.csv")
    tt, ff, _, _ = read_light_curve(tmp_path / "lc.csv")
    assert np.allclose(tt, t) and np.allclose(ff * np.median(page.flux), page.flux)
    page.show_result({"best": 0.3336, "periods": [], "power": []})
    text = page.result.text()  # one cycle more or less across the gap
    assert "700 d apart" in text and "0.333441 or 0.333759" in text


def test_a_click_on_a_periodogram_peak_folds_at_once(qtbot):
    """UI-16.4: clicking near a peak folds at the highest peak there; ×2 and ÷2 aliases are marked."""
    from PySide6.QtTest import QTest

    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t = np.linspace(0, 20, 600)
    page.set_light_curve(t, 1 + 0.01 * np.sin(2 * np.pi * t / 0.7) + 0.005 * np.sin(2 * np.pi * t / 2.3), "test")
    periods = np.geomspace(0.2, 5, 4000)
    power = np.exp(-0.5 * (np.log(periods / 0.7) / 0.002) ** 2) + 0.6 * np.exp(
        -0.5 * (np.log(periods / 2.3) / 0.002) ** 2
    )
    page.show_result({"best": 0.7, "periods": periods.tolist(), "power": power.tolist()})
    top = page.plot.figure.panels[0]
    assert [x.kind for x in top.series] == ["line", "points", "vline", "vline"] and top.x.scale == "log"
    pick = next(e for e in page.plot.items if e["spec"].pickable and e["spec"].name == "Power")
    page._picked("Power", int(np.argmin(np.abs(periods - 2.33))))  # a little off the second peak
    assert abs(page.best - 2.3) < 0.01 and "clicked peak" in page.result.text() and pick
    QTest.keyClick(page.plot, Qt.Key_Left, Qt.ControlModifier)  # Ctrl+← folds at the next shorter peak
    assert abs(page.best - 0.7) < 0.01 and page.step_peak(-1) is None
    QTest.keyClick(page.plot, Qt.Key_2)  # 2 folds at twice the period, H at half
    assert abs(page.best - 1.4) < 0.02
    QTest.keyClick(page.plot, Qt.Key_H)
    assert abs(page.best - 0.7) < 0.01


def test_every_page_fits_a_short_window(window):
    """A 1100 x 600 window (a laptop at 125 % scaling): no page is taller than its area, so no button or plot is below
    the fold (the owner's Photometry and Plan pages were; Observe, Calibrate, Light curves, Spectroscopy too)."""
    from PySide6.QtWidgets import QApplication

    window.resize(1100, 600)
    window.show()
    too_tall = {}
    for key, (_, page) in window.workspaces.items():
        window.show_workspace(key)
        QApplication.processEvents()
        frame = window._frames.get(page)
        shown = frame is not None and not frame.isHidden()  # Images keeps an unseen stand-in frame (image_stages)
        if shown and page.minimumSizeHint().height() > frame.viewport().height():
            too_tall[key] = (page.minimumSizeHint().height(), frame.viewport().height())
    assert not too_tall, too_tall


def test_basic_and_expert_mode(window):
    """Basic folds the rarely changed options (nothing is removed), Expert opens them; chosen on the Start page or in
    the Settings menu, kept in the settings, applied to pages built later too."""
    window.set_ui_mode("basic")
    phot = window.photometry_page
    assert not phot.measure_options.content.isVisibleTo(phot.measure_options) and phot.psf.parent() is not None
    window.start_page.expert.setChecked(True)
    assert window.settings.get("ui.mode") == "expert" and window.expert_action.isChecked()
    assert phot.measure_options.content.isVisibleTo(phot.measure_options)  # inside the folded step 4
    assert window.calibrate_page.more_options.content.isVisibleTo(window.calibrate_page.more_options)
    window.expert_action.setChecked(False)
    assert window.settings.get("ui.mode") == "basic" and window.start_page.basic.isChecked()


def test_every_working_page_has_a_folded_workflow(window):
    """The owner: not knowing what to do and how was the confusion on every page; a folded "Workflow" line names
    the next step, opens to the usual order, and never locks a step (data can start half way)."""
    from astrowb.ui.kit.widgets import StepGuide

    def page_of(g):  # the nearest parent that is a page or a tab of the program, not a Qt container
        w = g.parent()
        while type(w).__module__.startswith("PySide6"):
            w = w.parent()
        return w

    for name in list(window.workspaces):
        window.show_workspace(name)  # pages are built when first shown
    guides = window.findChildren(StepGuide)
    owners = {type(page_of(g)).__name__ for g in guides}
    if window.photometry_page.guide in guides:  # its steps live in a panel of the Photometry window (I5)
        owners.add("PhotometryPage")
    sp = window.spectro_page  # the jobs' steps live in the Spectroscopy window's panel (plans/spectroscopy.md 1.1)
    for tab in (sp.reduce_tab, sp.echelle_tab, sp.telluric_tab, sp.velocity_tab, sp.tools_tab):
        if tab.guide in guides:
            owners.add(type(tab).__name__)
    for tab in (window.lightcurve_page.frequency_page, window.lightcurve_page.varfind_page):
        if tab.guide in guides:  # their columns are stages of the Light curves window (UI-16.4)
            owners.add(type(tab).__name__)
    for page in ("CalibratePage", "PhotometryPage", "PeriodPage", "FrequencyPage", "VarFindPage", "OCPage",
                 "PlanPage", "RemoteSensingPage", "ReduceTab", "EchelleTab", "TelluricTab", "VelocityTab",
                 "SpectrumToolsTab", "ModelsPage"):  # fmt: skip
        assert page in owners, page
    for g in guides:
        assert not g.box.button.isChecked() and g.box.button.text().startswith("Workflow")
    period = next(g for g in guides if type(page_of(g)).__name__ == "PeriodPage")
    page = page_of(period)
    page.set_light_curve(list(range(20)), [1.0] * 20, "test")
    assert period.states[0] == "done" and "next: 2." in period.box.button.text()


def test_plot_folded_to_no_height_still_draws(qtbot):
    """A plot folded to 0 px high (a splitter, a small window) when a result arrives: matplotlib cannot invert the
    transform of a 0-px axis, and the Photometry page's aperture plot raised 'Singular matrix' (owner's error log)."""
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QResizeEvent
    from PySide6.QtWidgets import QApplication

    from astrowb.ui.kit.widgets import PlotCanvas

    plot = PlotCanvas()
    qtbot.addWidget(plot)
    QApplication.sendEvent(plot.canvas, QResizeEvent(QSize(600, 0), QSize(600, 300)))
    ax = plot.figure.subplots()
    ax.axvspan(0, 3)  # raised numpy.linalg.LinAlgError
    plot.canvas.draw()


def test_header_table_copies_widens_and_edits(window, fits_file, monkeypatch):
    """The owner: header values could only be copied with Ctrl+C, the value column was too narrow to read and could
    not be seen to be draggable, and a keyword could not be changed by double-clicking it."""
    from astrowb.ui.plot.export import selected_text

    long_value = "a value long enough to be cut in a narrow column of the header table"
    with fits.open(fits_file, mode="update") as hdul:
        hdul[0].header["NOTES"] = long_value
    assert window.open_fits(fits_file)
    table = window.header_table
    rows = {table.item(r, 0).text(): r for r in range(table.rowCount())}
    r = rows["NOTES"]
    assert table.item(r, 1).toolTip() == long_value  # the whole value on hover
    assert 60 < table.columnWidth(1) <= 260  # wider than before, never pushing the comment out of sight
    assert table.horizontalHeader().sectionResizeMode(1) == table.horizontalHeader().ResizeMode.Interactive
    table.setCurrentCell(rows["OBJECT"], 0)
    table.selectRow(rows["OBJECT"])
    assert selected_text(table).startswith("OBJECT\tTEST")  # what the right-click "Copy" puts on the clipboard
    opened = []
    monkeypatch.setattr(window.image_page, "edit_keyword_dialog", lambda: opened.append(table.currentRow()))
    table.cellDoubleClicked.emit(rows["OBJECT"], 1)
    assert opened == [rows["OBJECT"]]


def test_photometry_lives_in_a_window_of_its_own(window, qtbot, fits_file):
    """plans/interface.md I4.1: the Photometry page, unchanged, in its own area window; the sidebar and the start
    block raise it (never a second one); calibrated frames sent to Photometry arrive there; Undo of its edits in
    its own Edit menu; its layout is remembered."""
    from astrowb.ui.kit.window import AreaWindow

    window.show()
    assert "photometry" not in window.area_windows  # built when first opened, like every page
    window.show_workspace("photometry")
    win = window.area_windows["photometry"]
    assert isinstance(win, AreaWindow) and win.isVisible() and window.current_workspace() == "photometry"
    assert win.centralWidget() is window.photometry_page.viewer  # the image in the middle (I5)
    stages = ["images", "field", "stars", "apertures", "measure", "lightcurve", "timing", "report", "tools"]
    assert list(win.stage_panels) == stages and "results" in win.docks
    page = window.photometry_page  # the Field stage: identify, the answer, the variables, what is drawn (UI-16.1)
    for w in (page.identify_button, page.sequence_button, page.field_label, page.variables, page.show_gaia):
        assert win.stage_panels["field"].isAncestorOf(w)
    page.field = {"stars": {"x": [10.0, 20.0], "y": [5.0, 6.0], "gmag": [12.0, 11.0]}, "variables": []}
    page.shown = 0
    page.show_gaia.setChecked(True)
    assert len(page.field_marks()) == 2 and page.field_marks()[0][:2] == (20.0, 6.0)  # brightest first
    page.show_gaia.setChecked(False)
    assert page.field_marks() == [] and page.variables_on()
    page.field = None
    assert win.stage_panels["timing"].isAncestorOf(window.photometry_page.minimum_button)
    assert win.stage_panels["images"].isAncestorOf(window.photometry_page.load_button)  # the steps as stages
    assert window.pages.currentWidget() is not window._frames[window.photometry_page]  # not in the main window
    before = [w for w in AreaWindow.shown() if w.key == "photometry"]  # an earlier test's window may linger (macOS)
    window._show_key("photometry")  # the sidebar
    window.open_area("photometry")  # a start block
    assert win in before and [w for w in AreaWindow.shown() if w.key == "photometry"] == before
    sent = window.send_to_photometry([str(fits_file)])
    assert sent and window.photometry_page.images == [str(fits_file)] and win.isVisible()
    assert win.undo_action.text().startswith("&Undo") or win.undo_stack is window.photometry_page.undo_stack
    window.photometry_page.quality_requested.emit([str(fits_file)])  # a step the page asks for (I4a)
    tracked = list(win._tasks.values())
    assert len(tracked) == 1 and tracked[0].name.startswith("photometry.quality")
    tracked[0].wait(120)
    qtbot.waitUntil(lambda: not win._tasks, timeout=10000)  # its end is said in the window, which then idles
    win.close()
    assert not win.isVisible() and window.settings.get("area.photometry.state")
    window.open_area("photometry")
    assert win.isVisible() and win in AreaWindow.shown()
    win.close()


def test_every_moved_area_opens_in_its_own_window(window):
    """plans/interface.md I4: each area already moved (MainWindow.WINDOWED) opens, unchanged, in its own window
    from the sidebar and from show_workspace, and its old place in the main window's stack stays empty."""
    from astrowb.ui.kit.window import AreaWindow

    window.show()
    for key in window.WINDOWED:
        window.show_workspace(key)
        win = window.area_windows[key]
        page = getattr(window, window.PAGES[key])
        if key == "spectroscopy":  # the chosen job's view in the middle (plans/spectroscopy.md step 1.1)
            views = win.centralWidget()
            shown = [views.widget(i) for i in range(views.count())]  # Reduce: the frame above its plots (1.2)
            assert page.reduce_tab.plot.parent().parent() in shown and page.reduce_tab.frame_view.parent() in shown
            assert page.isHidden()
            assert isinstance(win, AreaWindow) and win.isVisible()
            win.close()
            continue
        if key == "image":  # the viewer in the middle, the header tabs as the inspector (UI-16.10)
            assert not page.isVisible() and win.isVisible() and win.docks["inspector"].widget() is page.tabs
            assert win.centralWidget().currentWidget() is win._empty  # no image yet: what to do (UI-16.10)
            assert [b.text() for b in win._empty.buttons] == ["Open images…", "Open the practice night"]
            assert [page.tabs.tabText(i) for i in range(page.tabs.count())][-3:] == ["Levels", "Layers", "History"]
            window.viewer.set_image(np.zeros((8, 8)))
            page.add_open(["/x/a.fits", "/x/b.fits"], current="/x/a.fits")
            assert win.centralWidget().currentWidget().isAncestorOf(window.viewer)
            page.tabs.setCurrentWidget(page.layers_panel)
            page.tabs.setCurrentWidget(page.levels_panel)
            page.filter_line.setText("b.f")
            assert [page.open_list.item(i).isHidden() for i in range(2)] == [True, False]
            page.open_list.selectAll()
            assert len(page.selected_paths()) == 1  # the hidden row is not selected
            win.close()
            continue
        shown = win.centralWidget() if key == "photometry" else win.centralWidget().widget()
        expected = page.viewer if key == "photometry" else page  # Photometry: the image in the middle (I5)
        assert isinstance(win, AreaWindow) and win.isVisible() and shown is expected
        assert window.pages.indexOf(window._frames[page]) == -1 and window.current_workspace() == key
        win.close()


def test_settings_saved_by_0_2_7_still_open(qtbot, tmp_path):
    """plans/interface.md I4: settings written by v0.2.7 (pages as panels, the page shown last, a removed theme,
    the old text size) open the new window layout without an error."""
    import json

    from astrowb.settings import Settings
    from astrowb.ui import theme
    from astrowb.ui.main_window import MainWindow

    (tmp_path / "settings.json").write_text(
        json.dumps({"ui.panels": ["photometry", "timeseries"], "ui.page": "photometry", "ui.theme": "night",
                    "ui.mode": "expert", "ui.language": "tr", "recent_projects": [str(tmp_path / "gone.astroproj")]})
    )  # fmt: skip
    settings = Settings(tmp_path)
    win = MainWindow(settings)
    qtbot.addWidget(win)
    win.show()
    assert win.current_workspace() == "start" and win.ui_mode() == "expert"
    assert theme.colors(settings.get("ui.theme")) == theme.colors("dark")  # a theme that is gone falls back
    win.engine.shutdown()


def test_files_dropped_on_an_area_window_open_there(window, tmp_path):
    """interface I6b (8): each window that works on files takes them from File → Open…, Open recent and a drop;
    one Ctrl+O per window (the Images window had the main window's Open FITS… too)."""
    import numpy as np
    from astropy.io import fits
    from PySide6.QtCore import QMimeData, QPoint, QUrl
    from PySide6.QtGui import QDropEvent, QKeySequence

    frames = tmp_path / "night"
    frames.mkdir()
    images = []
    for i in range(3):
        images.append(frames / f"f{i}.fits")
        fits.PrimaryHDU(np.random.default_rng(i).normal(100, 5, (40, 50)).astype(np.float32)).writeto(images[-1])
    csv = tmp_path / "lc.csv"
    csv.write_text("".join(f"{2460000 + 0.01 * i},{1 + 0.01 * np.sin(i)}\n" for i in range(50)))

    def drop(key, paths):
        window.show_workspace(key)
        win = window.area_windows[key]
        assert win.acceptDrops(), key
        opens = [a for a in win.file_menu.actions() if a.shortcut() == QKeySequence(QKeySequence.Open)]
        assert len(opens) == 1, key
        data = QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(p)) for p in paths])
        win.dropEvent(QDropEvent(QPoint(5, 5), Qt.CopyAction, data, Qt.LeftButton, Qt.NoModifier))
        return win

    drop("image", images[:1])
    assert window.current_path == images[0] and window.viewer.data is not None
    drop("photometry", images)
    assert len(window.photometry_page.images) == 3
    drop("calibrate", images[:1])
    assert window.calibrate_page.lights.text() == str(frames)
    drop("timeseries", [csv])
    assert len(window.period_page.time) == 50
    drop("spectroscopy", images[:1])
    assert window.spectro_page.reduce_tab.science.edit.text() == str(images[0])
    assert drop("remotesensing", images[:1]).recent()[0] == str(images[0])


def test_every_area_window_has_the_common_menus(window, qtbot):
    """interface I6c.2: Edit → Copy and Settings, Help → tour, updates and About in every area window, acting as in
    the main window; Copy takes the selected cells of a table."""
    from PySide6.QtWidgets import QApplication, QTableWidget, QTableWidgetItem

    for key in window.WINDOWED:
        window.show_workspace(key)
        win = window.area_windows[key]
        edit = [a.text() for a in win.edit_menu.actions()]
        helps = [a.text() for a in win.help_menu.actions()]
        assert "&Copy" in edit and window.settings_menu.menuAction() in win.edit_menu.actions(), key
        assert window.update_action in win.help_menu.actions() and window.about_action in win.help_menu.actions()
        assert window.tour_action.text() in helps, key
        win.close()
    window.show_workspace("photometry")
    win = window.area_windows["photometry"]
    table = QTableWidget(win)  # a table of its own: the window's tables react to their rows
    table.setRowCount(1)
    table.setColumnCount(2)
    table.setItem(0, 0, QTableWidgetItem("a"))
    table.setItem(0, 1, QTableWidgetItem("b"))
    table.selectAll()
    win.show()
    table.show()
    win.activateWindow()
    table.setFocus()
    qtbot.waitUntil(lambda: QApplication.focusWidget() is table)
    next(a for a in win.edit_menu.actions() if a.text() == "&Copy").trigger()
    assert QApplication.clipboard().text() == "a\tb"


def test_photometry_window_menus_mirror_its_buttons(window):
    """interface I6c.3: Frames, Stars, Measure, Analyse and File → Export hold every action of the page's buttons,
    enabled as the buttons are; a check box and its menu item stay alike; Ctrl+K finds them."""
    window.show_workspace("photometry")
    win, page = window.area_windows["photometry"], window.photometry_page
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu()}
    for title in ("F&rames", "&Stars", "&Measure", "&Analyse"):
        assert title in menus, title
    texts = {a.text() for m in menus.values() for a in m.actions()}
    exports = next(a.menu() for a in win.file_menu.actions() if a.menu() and a.text() == "&Export")
    texts |= {a.text() for a in exports.actions()}
    for button in (page.load_button, page.live_button, page.quality_button, page.drop_bad, page.suggest_button,
                   page.apertures_button, page.measure_button, page.catalog_button, page.pol_button,
                   page.detrend_button, page.minimum_button, page.export_button, page.aavso_button):  # fmt: skip
        assert button.text() in texts, button.text()
    measure = next(a for a in menus["&Measure"].actions() if a.text() == page.measure_button.text())
    assert measure.isEnabled() == page.measure_button.isEnabled()
    psf = next(
        a for a in menus["&Measure"].actions() if a.text() == (page.psf.property("full_text") or page.psf.text())
    )
    psf.trigger()
    assert page.psf.isChecked() == psf.isChecked()
    page.psf.setChecked(not page.psf.isChecked())
    assert psf.isChecked() == page.psf.isChecked()
    page.psf.setChecked(True)
    box = page.remove_neighbours  # a wrapped box keeps its words in "full_text" (kit/fit.py; Windows' wider style)
    clean = next(a for a in menus["&Measure"].actions() if a.text() == (box.property("full_text") or box.text()))
    clean.trigger()  # the two methods exclude each other, in the menu too
    assert page.remove_neighbours.isChecked() and not page.psf.isChecked() and not psf.isChecked()
    assert any("Polarimetry" in text for text, _ in win.commands())


def test_calibration_window_menus_and_toolbar(window):
    """interface I6c.4: Frames, Masters, Process and Send hold the Calibration page's actions; the toolbar has an
    icon for each of its actions; a menu item runs what its button runs."""
    window.show_workspace("calibrate")
    win, page = window.area_windows["calibrate"], window.calibrate_page
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu()}
    assert {"F&rames", "&Masters", "&Process", "Se&nd"} <= set(menus)
    masters = [a for a in menus["&Masters"].actions() if not a.isSeparator()]
    cosmics = page.cosmics.property("full_text") or page.cosmics.text()  # wrapped on narrow screens (kit/fit.py)
    assert all(a.isCheckable() for a in masters) and cosmics in [a.text() for a in masters]
    tools = win.area_tools()
    assert len(tools) == 5 and all(not a.icon().isNull() and a.toolTip() for a in tools)
    seen = []
    page.scan_requested.connect(lambda *a: seen.append(a))
    page.lights.setText(str(Path(__file__).parent))  # a folder that exists: a missing one is said, not scanned
    next(a for a in menus["F&rames"].actions() if a.text() == page.scan_button.text()).trigger()
    assert seen  # the menu item did what the Scan button does


def test_spectroscopy_window_menus(window):
    """interface I6c.5: Reduce, Lines, Spectrum, Measure, Velocity and File → Export; an item shows its job and does
    what its button does."""
    window.show_workspace("spectroscopy")
    win, page = window.area_windows["spectroscopy"], window.spectro_page
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu()}
    assert {"&Reduce", "&Lines", "S&pectrum", "Mea&sure", "Velo&city"} <= set(menus)
    seen = []
    page.velocity_tab.rv_button.clicked.connect(lambda: seen.append("rv"))
    page.tabs.setCurrentWidget(page.reduce_tab)
    act = next(a for a in menus["Velo&city"].actions() if a.text() == page.velocity_tab.rv_button.text())
    page.velocity_tab.rv_button.setEnabled(True)
    act.trigger()
    assert seen == ["rv"] and page.tabs.currentWidget() is page.velocity_tab
    exports = next(a.menu() for a in win.file_menu.actions() if a.menu() and a.text() == "&Export")
    assert len(exports.actions()) == 2


def test_light_curves_and_oc_window_menus(window):
    """interface I6c.6: Light curves has Data, Search and Send; O−C has Ephemeris and Models, its four models one
    at a time as the radio buttons; both toolbars have icons."""
    window.show_workspace("timeseries")
    lc = window.area_windows["timeseries"]
    menus = {a.text(): a.menu() for a in lc.menuBar().actions() if a.menu()}
    assert {"&Data", "Se&arch", "Se&nd"} <= set(menus)
    window.show_workspace("oc")
    oc, page = window.area_windows["oc"], window.oc_page
    menus = {a.text(): a.menu() for a in oc.menuBar().actions() if a.menu()}
    models = [a for name in ("E&phemeris", "&Models") for a in menus[name].actions() if a.actionGroup()]
    assert len(models) == 4
    models[2].trigger()  # third body
    assert page.ltte.isChecked() and not page.linear.isChecked() and not models[0].isChecked()
    from PySide6.QtWidgets import QWidgetAction

    for win in (lc, oc):
        tools = [a for a in win.area_tools() if not isinstance(a, QWidgetAction)]  # the jobs switch
        assert tools and all(not a.icon().isNull() for a in tools)


def test_models_window_menus(window, tmp_path):
    """interface I6c.7: Fit and Visual orbit menus, File → Open… sets the light curve, Compare and Export are in
    File; the toolbar has icons; an item shows its tab."""
    window.show_workspace("orbits")
    win, page = window.area_windows["orbits"], window.models_page
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu()}
    assert {"F&it", "Visual &orbit"} <= set(menus)
    path = tmp_path / "lc.csv"
    path.write_text("0,1\n")
    win.open_files([path])
    assert page.file.text() == str(path)
    exports = next(a.menu() for a in win.file_menu.actions() if a.menu() and a.text() == "&Export")
    assert len(exports.actions()) == 4
    tools = win.area_tools()
    assert all(not a.icon().isNull() for a in tools)
    seen = []
    page.visual_tab.load_button.clicked.disconnect()
    page.visual_tab.load_button.clicked.connect(lambda: seen.append(1))
    next(a for a in menus["Visual &orbit"].actions() if a.text() == page.visual_tab.load_button.text()).trigger()
    assert seen and page.tabs.currentWidget() is page.visual_tab


def test_image_window_menus(window, qtbot, fits_file, tmp_path):
    """interface I6c.8: the Images window's menus as MaxIm DL / AstroImageJ group them; the tools are mirrored, a
    colour camera's raw image splits into R, G, B, and the open images stack into one."""
    from PySide6.QtWidgets import QToolButton

    win, page = window.area_windows["image"], window.image_page
    titles = [a.text() for a in win.menuBar().actions() if a.isVisible()]
    assert titles[:3] == ["&File", "&Edit", "&View"]
    assert titles[3:9] == ["P&rocess", "&Analyse", "&Overlays", "A&strometry", "&Colour", "S&tack"]
    assert "&Image" not in titles and window.overlay_menu.menuAction() not in window.view_menu.actions()
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu() and a.isVisible()}
    star = next(a for a in menus["&Analyse"].actions() if a.text() == page.tool_buttons["aperture"].text())
    star.trigger()
    assert page.tool_buttons["aperture"].isChecked() and star.isChecked()
    page.set_tool("pan")
    assert not star.isChecked()
    files = [a.text() for a in win.file_menu.actions()]
    assert {"&Close image", "Close &all images", "Export data (CSV)…"} <= set(files)
    window.open_fits(fits_file)
    # the menu bar holds the Process menu itself, enabled with an image (the toolbar button must not take it over)
    process = next(a for a in win.menuBar().actions() if a.menu() is window.process_menu)
    assert process.isEnabled() and process.icon().isNull()
    assert window.process_menu in [w.menu() for w in page.toolbar.findChildren(QToolButton) if w.menu()]
    assert not window.split_action.isEnabled()  # not a colour camera's image
    assert window.stack_open_images() is None  # one image: nothing to stack
    raw = tmp_path / "raw.fits"
    data = np.arange(64 * 80, dtype=np.float32).reshape(64, 80)
    fits.PrimaryHDU(data, fits.Header({"BAYERPAT": "RGGB", "EXPTIME": 10.0})).writeto(raw)
    window.open_fits(raw)
    assert window.split_action.isEnabled()
    paths = window.split_channels()
    assert [Path(p).name for p in paths] == ["raw_R.fits", "raw_G.fits", "raw_B.fits"]
    red, header = fits.getdata(paths[0], header=True)
    assert red.shape == (32, 40) and red[0, 0] == data[0, 0] and header["CFACHAN"] == "R"
    assert len(page.open_paths()) >= 3
    copy = tmp_path / "frame2.fits"
    copy.write_bytes(fits_file.read_bytes())
    window.close_image(everything=True)
    window.open_many([str(fits_file), str(copy)])
    qtbot.waitUntil(lambda: len(page.open_paths()) == 2, timeout=10000)
    window.stack_open_images(output=tmp_path / "stack.fits")
    qtbot.waitUntil(lambda: window.current_path is not None and window.current_path.name == "stack.fits", timeout=60000)


def test_planning_and_observing_window_menus(window):
    """interface I6c.9: Planning has Targets and Night, Observing has Devices, Telescope, Camera, Focus, Flats and
    Sequence; every item is a page button's mirror and the toolbars have icons."""
    for key, titles in (
        ("plan", ["&Targets", "&Night"]),
        ("observe", ["&Devices", "&Telescope", "&Camera", "F&ocus", "F&lats", "&Sequence"]),
    ):
        window.show_workspace(key)
        win = window.area_windows[key]
        shown = [a.text() for a in win.menuBar().actions() if a.isVisible()]
        assert shown[3:-3] == titles
        tools = win.area_tools()
        assert tools and all(not a.icon().isNull() for a in tools)
    page = window.observe_page
    menus = {a.text(): a.menu() for a in win.menuBar().actions() if a.menu()}
    assert len(page.buttons) == 21
    seen = []
    page.buttons["park"].clicked.disconnect()
    page.buttons["park"].clicked.connect(lambda: seen.append("park"))
    next(a for a in menus["&Telescope"].actions() if a.text() == "Park").trigger()
    assert seen == ["park"]
    plan = window.plan_page
    send = next(a for a in window.area_windows["plan"].area_tools() if a.iconText() == "Send")
    assert not send.isEnabled()  # as the page's button: nothing to send before a schedule
    plan.send_button.setEnabled(True)
    assert send.isEnabled()


def test_automation_and_remote_sensing_window_menus(window):
    """interface I6c.10: Automation's Steps and Run, File → New / Save as; Remote sensing's Analyse; icons."""
    for key, titles in (("automation", ["&Steps", "&Run"]), ("remotesensing", ["&Analyse"])):
        window.show_workspace(key)
        win = window.area_windows[key]
        assert [a.text() for a in win.menuBar().actions() if a.isVisible()][3:-3] == titles
        tools = win.area_tools()
        assert tools and all(not a.icon().isNull() for a in tools)
    page, win = window.automation_page, window.area_windows["automation"]
    assert "New automation" in [a.text() for a in win.file_menu.actions()]
    before = page.steps.count()
    page.step_choice.setCurrentIndex(0)
    steps = next(a.menu() for a in win.menuBar().actions() if a.text() == "&Steps")
    next(a for a in steps.actions() if a.text() == "Add step").trigger()
    assert page.steps.count() == before + 1


def test_every_window_menu_bar_fits_and_has_distinct_keys(window, qtbot):
    """interface I6c.11: in every area window (and the main window) each menu of the menu bar has its own Alt key,
    the menu bar and the toolbars fit at 1366 px, and Ctrl+K finds every menu action. The same is checked in the
    four languages by the user walk (scratchpad i6c11/walk.py)."""
    import re
    import sys

    from PySide6.QtWidgets import QApplication, QToolBar, QToolButton

    from astrowb.ui import theme

    theme.apply(QApplication.instance())  # measured in the font the program shows, not Qt's default one

    def keys(bar):
        found = [
            m.group(1).lower() for a in bar.actions() if a.isVisible() for m in [re.search(r"&(\w)", a.text())] if m
        ]
        return found

    assert len(set(keys(window.menuBar()))) == len(keys(window.menuBar()))
    for key in window.WINDOWED:
        window.show_workspace(key)
        win = window.area_windows[key]
        win.resize(1366, 768)
        win.show()
        qtbot.waitExposed(win)
        found = keys(win.menuBar())
        assert len(set(found)) == len(found), (key, found)
        last = [a for a in win.menuBar().actions() if a.isVisible()][-1]
        assert win.menuBar().actionGeometry(last).right() <= win.menuBar().width(), key
        for tb in win.findChildren(QToolBar):
            if "Navigation" in type(tb).__name__ or sys.platform == "win32":
                # a plot's own toolbar depends on the system's style, and Windows' offscreen platform in CI measures
                # text wider than any real screen here (the four-language walk was done at 1366 px on Linux)
                continue
            ext = tb.findChild(QToolButton, "qt_toolbar_ext_button")
            assert not (tb.isVisible() and ext is not None and ext.isVisible()), (key, tb)
        found = {id(a) for _, a in win.commands()} | {id(win.find_action)}
        for top in win.menuBar().actions():
            for act in top.menu().actions() if top.menu() else []:
                assert act.isSeparator() or act.menu() or not act.text() or id(act) in found, (key, act.text())
        win.hide()


def test_basic_expert_reaches_the_windows_with_panels(window):
    """interface I7.2: switching Basic / Expert later also folds or opens the sections of the Photometry window
    (its parts live in panels, not in a scrolled page); a section the mode does not govern stays as it is."""
    options, steps = window.photometry_page.measure_options, window.spectro_page.steps  # builds the windows
    window.set_ui_mode("expert")
    assert options.button.isChecked() and not steps.button.isChecked()
    window.set_ui_mode("basic")
    assert not options.button.isChecked() and not steps.button.isChecked()


def test_radii_rule_reaches_the_step(window, qtbot):
    """plans/photometry.md item 1: the radii rule chosen beside "Choose the radii" goes with the request."""
    page = window.photometry_page
    page.target, page.comps = (10.0, 10.0), [(20.0, 20.0)]
    page.radii_rule.setCurrentIndex(page.radii_rule.findData("aij"))
    page._series = lambda: ["a.fits"]
    page.apertures_requested.disconnect()  # only the request is checked, not the step
    sent = []
    page.apertures_requested.connect(lambda *args: sent.append(args))
    page._choose_radii()
    assert sent and sent[0][3] == "aij"


def test_star_list_saved_and_opened_on_another_night(window, tmp_path):
    """plans/photometry.md item 7: stars saved on a solved night 1 land on the same stars of a solved night 2, and the
    load is undoable."""
    from astropy.wcs import WCS

    def night(name, crpix, angle):
        w = WCS(naxis=2)
        w.wcs.ctype, w.wcs.crval, w.wcs.crpix = ["RA---TAN", "DEC--TAN"], [31.0, 46.7], crpix
        a = np.radians(angle)
        w.wcs.cd = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * 1.5 / 3600
        paths = []
        for i in range(2):
            p = tmp_path / f"{name}{i}.fits"
            fits.PrimaryHDU(np.random.default_rng(i).normal(100, 3, (120, 160)).astype(np.float32),
                            w.to_header()).writeto(p)  # fmt: skip
            paths.append(p)
        return paths, w

    page = window.photometry_page
    paths1, w1 = night("a", [80, 60], 0.0)
    page.set_images(paths1)
    page.field = {"header": w1.to_header().tostring(), "variables": []}
    page.target, page.comps, page.extras, page.ref = (70.0, 50.0), [(30.0, 40.0)], [((100.0, 90.0), "check")], 0
    saved = page.save_star_list(tmp_path / "s.stars.json")
    assert "RA / Dec" in page.result.text()
    paths2, w2 = night("b", [90, 50], 30.0)
    page.set_images(paths2)
    page.field = {"header": w2.to_header().tostring(), "variables": []}
    page._clear()
    got = page.load_star_list(saved)
    want = w2.world_to_pixel_values(*w1.pixel_to_world_values(70.0, 50.0))
    assert got["by"] == "sky" and np.allclose(page.target, want, atol=0.01) and len(page.comps) == 1
    assert len(page.extras) == 1 and page.extras[0][1] == "check"
    page.undo_stack.undo()
    assert page.target is None
    bad = tmp_path / "bad.json"
    bad.write_text("[]")
    assert page.load_star_list(bad) is None and page.result.text().startswith("not a star list")


def test_camera_noise_option_reads_the_header_and_goes_with_the_measurement(window, tmp_path):
    """plans/photometry.md item 2: read noise and dark current from the header; ticked, they go with the request."""
    paths = []
    for i in range(2):
        p = tmp_path / f"c{i}.fits"
        h = fits.Header({"RDNOISE": 7.5, "DARKCUR": 0.02, "EXPTIME": 30.0, "GAIN": 1.5})
        fits.PrimaryHDU(np.random.default_rng(i).normal(100, 3, (60, 80)).astype(np.float32), h).writeto(p)
        paths.append(p)
    page = window.photometry_page
    page.set_images(paths)
    assert page.read_noise.value() == 7.5 and page.dark_current.value() == 0.02
    assert not page.read_noise.isEnabled()
    page.camera_noise.setChecked(True)
    assert page.read_noise.isEnabled()
    page.target, page.comps, page.ref = (30.0, 20.0), [(50.0, 40.0)], 0
    page.measure_requested.disconnect()
    sent = []
    page.measure_requested.connect(lambda *a: sent.append(a))
    page._measure()
    assert sent[0][4]["camera"] == {"read_noise": 7.5, "dark": 0.02} and sent[0][4]["sky_method"] == "median"
    page.sky_method.setCurrentIndex(page.sky_method.findData("plane"))  # item 3
    page._measure()
    assert sent[1][4]["sky_method"] == "plane"


def test_saturated_and_non_linear_points_are_marked_and_left_out(window, qtbot, tmp_path):
    """plans/photometry.md item 4: the target saturates on exactly 5 frames and passes the linearity limit on 3 more:
    those frames are marked (and named in the table), and one click leaves them out (undoable)."""
    rng = np.random.default_rng(5)
    y, x = np.mgrid[:60, :80]
    stars = [(30, 20, 20000.0), (55, 40, 15000.0), (15, 45, 12000.0)]
    paths = []
    for i in range(20):
        img = rng.normal(100, 3, (60, 80))
        for k, (sx, sy, f) in enumerate(stars):
            if k == 0 and 5 <= i < 10:
                f *= 30  # saturated: the peak above SATURATE
            elif k == 0 and 10 <= i < 13:
                f *= 12  # above the linearity limit, below saturation
            img += f / (2 * np.pi * 1.5**2) * np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2 * 1.5**2))
        img = np.minimum(img, 40000.0)
        h = fits.Header({"DATE-OBS": f"2026-10-01T20:{i:02d}:00", "EXPTIME": 30.0, "GAIN": 2.0, "SATURATE": 40000.0,
                         "LINLIMIT": 15000.0})  # fmt: skip
        p = tmp_path / f"s{i:02d}.fits"
        fits.PrimaryHDU(img.astype(np.float32), h).writeto(p)
        paths.append(p)
    page = window.photometry_page
    page.set_images(paths)
    assert page.linearity.value() == 15000.0
    for sx, sy, _ in stars:
        page._clicked(sx, sy)
    page.r_ap.setValue(4)
    page.r_in.setValue(8)
    page.r_out.setValue(12)
    page.measure_button.click()
    qtbot.waitUntil(lambda: page.light_curve is not None, timeout=60000)
    lc = page.light_curve
    assert list(np.nonzero(page._saturated_frames(lc))[0]) == [5, 6, 7, 8, 9]
    assert list(np.nonzero(page._nonlinear_frames(lc))[0]) == [10, 11, 12]
    from astrowb.photometry.measurements import measurements

    _, flags = measurements(lc | {"linearity": page.linearity.value()})
    assert {r for r, c in flags if c == "Peak_T1"} == set(range(5, 13))
    page.leave_out_flagged()
    assert len(page.light_curve["time"]) == 12
    page.undo_stack.undo()
    assert len(page.light_curve["time"]) == 20


def test_start_window_tonight_line(qtbot, tmp_path):
    """UI-5 item 3: without a site the start window offers to set one up (a link to Settings → Profiles); with one
    it shows tonight's dark hours and the Moon."""
    from astrowb.core import profiles
    from astrowb.settings import Settings
    from astrowb.ui.start_page import StartPage

    settings = Settings(tmp_path)
    page = StartPage()
    qtbot.addWidget(page)
    chosen = []
    page.action.connect(chosen.append)
    page.show_tonight(settings)
    assert "profiles" in page.tonight.text() and page.tonight.isVisibleTo(page)
    page.tonight.linkActivated.emit("profiles")
    assert chosen == ["profiles"]
    profiles.update(settings, "site", name="Ankara", lat=39.9, lon=32.8, height=900.0)
    page.show_tonight(settings)
    qtbot.waitUntil(lambda: "Ankara" in page.tonight.text(), timeout=30000)
    assert "Moon" in page.tonight.text() and "–" in page.tonight.text()


def test_help_button_opens_the_guide_topic(window, qtbot):
    """UI-7: a section's or stage's help button (an anchor) opens that topic of the guide; an area key its area."""
    window._help_for("photometry-apertures")
    assert window.current_workspace() == "guide" and window.guide_page.tree.currentItem().text(0) == "Apertures"
    window._help_for("photometry")
    assert window.guide_page.search.text()


def test_f1_on_every_control_of_every_window_opens_a_paragraph(window, qtbot):
    """UI-7 accept (the F1 walk): in every area window, F1 on any control opens a guide paragraph: the Help panel's
    topic for a control inside a section or stage with help, else the window's part of the guide."""
    from PySide6.QtWidgets import QAbstractButton, QAbstractSpinBox, QComboBox, QLineEdit, QWidget

    from astrowb.ui import guide_page
    from astrowb.ui.kit.help import anchor_for

    known = guide_page.anchors("en")
    kinds = (QAbstractButton, QAbstractSpinBox, QComboBox, QLineEdit)
    for key in window.WINDOWED:
        win = window.open_area(key)
        controls = [w for w in win.findChildren(QWidget) if isinstance(w, kinds) and w.focusPolicy() != Qt.NoFocus]
        by_anchor = {}
        for control in controls:
            by_anchor.setdefault(anchor_for(control), control)
        assert controls and set(by_anchor) - {None} <= set(known), (key, set(by_anchor) - set(known))
        for anchor, control in by_anchor.items():  # what F1 does with the control in focus
            win.help_for_widget(control)
            if anchor is None:  # no section or stage around it: the guide, at the window's topics
                assert window.current_workspace() == "guide" and window.guide_page.tree.currentItem().parent(), key
            else:
                assert win.docks["help"].isVisible() and win.help_panel.anchor == anchor, (key, anchor)
        shown = next((c for c in controls if c.isVisible() and c.isEnabled() and anchor_for(c)), None)
        if shown is not None:  # and once with the real key's action on a focused control
            win.activateWindow()
            shown.setFocus()
            qtbot.waitUntil(shown.hasFocus, timeout=2000)
            win.docks["help"].hide()
            win.help_action.trigger()
            assert win.docks["help"].isVisible() and win.help_panel.anchor == anchor_for(shown), key
        win.close()


def test_settings_in_one_window(window, qtbot):
    """UI-13: Settings → All settings… shows every setting by category; search finds one by any word; a change
    applies at once and the menus agree."""
    from astrowb.core import profiles

    win = window.show_settings()
    qtbot.addWidget(win)
    names = [win.categories.item(i).text() for i in range(win.categories.count())]
    assert names == ["General", "Profiles", "Processing", "Files", "Automatic steps", "Time", "Online services",
                     "Shortcuts", "Data", "Plugins", "Advanced"]  # fmt: skip
    assert win.filter("offline") == 1
    assert [i for i in range(win.categories.count()) if not win.categories.item(i).isHidden()] == [
        6
    ]  # Online services, after Automatic steps
    win.filter("")
    toggle = next(row.control for c, row, _n, _w in win.rows if row.label.text() == "Work offline")
    toggle.setChecked(not window.offline_action.isChecked())
    assert toggle.isChecked() == window.offline_action.isChecked()
    window.offline_action.setChecked(False)
    assert not toggle.isChecked()
    lat = next(row.control for c, row, _n, _w in win.rows if row.label.text() == "Latitude")
    lat.setValue(41.0)
    assert profiles.section(window.settings, "site")["lat"] == 41.0
    clock = next(row.control for c, row, _n, _w in win.rows if row.label.text() == "Camera clock − UTC")
    clock.setValue(3.0)
    assert window.calibrate_page.clock_offset.value() == 3.0 and window.settings.get("camera.clock_utc_offset") == 3.0


def test_settings_lists_the_plugins_waiting_to_be_allowed(window, qtbot, monkeypatch, tmp_path):
    """UI-13: Plugins shows the new or changed plugins and asks about each, as at start-up (ARC-22)."""
    from astrowb.engine import plugins

    path = tmp_path / "mine.py"
    monkeypatch.setitem(plugins.WAITING, "mine.py", path)
    asked = []
    monkeypatch.setattr(window, "allow_plugin", lambda p: asked.append(p) or plugins.WAITING.pop(p.name))
    win = window.show_settings()
    qtbot.addWidget(win)
    assert win.waiting.isEnabled() and "mine.py" in win.waiting.text()
    win.waiting.click()
    assert asked == [path] and not win.waiting.isEnabled()


def test_every_settings_key_is_shown_or_internal():
    """UI-13: every key the program reads from the settings file is in the Settings window or listed as internal."""
    import re
    from pathlib import Path

    from astrowb.ui.settings_window import INTERNAL, SHOWN

    root = Path(__file__).resolve().parents[1] / "src" / "astrowb"
    keys = set()
    for path in root.rglob("*.py"):
        keys |= set(re.findall(r'settings\.get\(\s*"([a-z_.]+)"', path.read_text(encoding="utf-8")))
    unknown = [k for k in keys if k not in SHOWN and not any(k == i or k.startswith(i) for i in INTERNAL)]
    assert not unknown, unknown


@pytest.mark.parametrize("lang", ["en", "tr", "de", "es"])
def test_settings_search_finds_a_setting_by_any_word_in_every_language(qapp, qtbot, tmp_path, lang):
    """UI-13 Accept: search finds a setting by any word of its label, as shown in the interface language."""
    from PySide6.QtCore import QCoreApplication

    from astrowb.ui import i18n
    from astrowb.ui.main_window import MainWindow

    translators = i18n.install(qapp, lang)
    s = Settings(tmp_path)
    s.set("ui.language", lang)
    win = MainWindow(s)
    qtbot.addWidget(win)
    try:
        settings = win.show_settings()
        qtbot.addWidget(settings)
        label = QCoreApplication.translate("SettingsWindow", "Work offline")
        row = next(r for _c, r, _n, _w in settings.rows if r.label.text() == label)
        for word in label.split():
            assert settings.filter(word) >= 1 and not row.isHidden(), (lang, word)
        settings.filter("")
    finally:
        win.engine.shutdown()
        for t in translators:
            qapp.removeTranslator(t)


def test_live_cancelled_does_not_loop(window, monkeypatch):
    """Live, then Cancel in the folder dialog: the button unchecks itself while it is being checked; its menu
    mirror used to check it again for ever and the program crashed (a stack overflow)."""
    from PySide6.QtWidgets import QFileDialog

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", staticmethod(lambda *a, **k: ""))
    page = window.photometry_page
    window.show_workspace("photometry")
    page.live_button.click()
    assert not page.live_button.isChecked()
    mirrors = [a for w in [window.area_windows["photometry"]] for a in w.findChildren(type(window.expert_action))
               if a.isCheckable() and a.text() == page.live_button.text()]  # fmt: skip
    assert mirrors and not mirrors[0].isChecked()


def test_photometry_stages_follow_the_steps(window, fits_file):
    """UI-16.1: the Photometry window's rail shows the page's steps: a step done gets its tick, the next one opens
    by itself, and Basic / Expert still reaches the sections inside the stages."""
    page = window.photometry_page
    window.show_workspace("photometry")
    win = window.area_windows["photometry"]
    assert win.current_stage() == "images" and win.rail.buttons["images"].isChecked()
    page.set_images([str(fits_file)])
    assert win.rail.buttons["images"].text().endswith("✓") and win.current_stage() == "stars"
    win.show_stage("images")  # the user goes back: the rail does not pull them forward again
    page._step_titles()
    assert win.current_stage() == "images"
    window.set_ui_mode("expert")
    assert page.measure_options.button.isChecked()
    window.set_ui_mode("basic")
    assert not page.measure_options.button.isChecked()
    tabs = [page.res_tabs.tabText(i) for i in range(page.res_tabs.count())]
    assert "Frames" in tabs and page.res_tabs.widget(tabs.index("Frames")) is page.frame_table.parent()  # a results tab
    assert page.frame_table.rowCount() == 1


def test_photometry_inspector_shows_the_clicked_star(window):
    """UI-16.1: a click on a star opens the inspector with its role, peak, sky, counts and FWHM."""
    import numpy as np

    page = window.photometry_page
    window.show_workspace("photometry")
    win = window.area_windows["photometry"]
    yy, xx = np.mgrid[0:100, 0:120]
    data = 100 + 5000 * np.exp(-((xx - 50.3) ** 2 + (yy - 40.6) ** 2) / (2 * 1.7**2))
    page.viewer.set_image(data.astype(np.float32))
    page.images = ["x.fits"]
    assert not win.docks["inspector"].isVisible()
    page.viewer.clicked.emit(50.0, 41.0)
    rows = {name: value for name, value, *_ in win.docks["inspector"].widget().rows}
    assert win.docks["inspector"].isVisible() and rows["Role"].startswith("T1")
    assert rows["x, y (FITS pixels)"].startswith("51.3") and 3.5 < rows["FWHM"] < 4.5
    assert 4500 < int(rows["Peak"]) < 5100  # the brightest pixel (the centre falls between pixels)
    # PHO-34: where the noise comes from; gain 1, no read noise: star and sky only, the error near 1 / S/N
    assert rows["Noise from"].startswith("star ") and "sky" in rows["Noise from"] and "read" not in rows["Noise from"]
    assert rows["Predicted error"] > 0
    from PySide6.QtWidgets import QLabel

    segments = [w for w in win.docks["inspector"].widget().findChildren(QLabel) if w.toolTip().endswith(" %")]
    assert len(segments) == 2  # the drawn bar: one segment for the star, one for the sky


def test_settings_profile_filled_from_a_header(window, tmp_path):
    """ARC-16 item 2: Settings → Profiles → Fill from a FITS header puts the header's site and camera in."""
    import numpy as np
    from astropy.io import fits

    from astrowb.core import profiles

    path = tmp_path / "f.fits"
    fits.PrimaryHDU(np.zeros((4, 4), np.float32),
                    fits.Header({"SITELAT": 36.8247, "SITELONG": 30.3353, "EGAIN": 1.4})).writeto(path)  # fmt: skip
    win = window.show_settings()
    assert win.fill_from_header(str(path)) == 4  # lat, lon, height, gain
    assert profiles.section(window.settings, "camera")["gain"] == 1.4
    assert win.profile_controls[("site", "lat")].value() == 36.8247
    # ARC-16: a second profile, a copy; the fields follow the profile chosen; Remove forgets the one shown
    first = profiles.active(window.settings)
    win.chooser.new("Second site")
    win.profile_controls[("site", "lat")].setValue(28.76)
    win.chooser.switch(first)
    assert win.profile_controls[("site", "lat")].value() == 36.8247 and win.chooser.combo.currentText() == first
    win.profile_controls[("camera", "sensor")].setValue("CMOS")  # CAL-3: a choice, kept per profile
    assert profiles.section(window.settings, "camera")["sensor"] == "CMOS"
    win.chooser.switch("Second site")
    assert win.profile_controls[("site", "lat")].value() == 28.76 and win.chooser.remove_button.isEnabled()
    assert win.profile_controls[("camera", "sensor")].value() == "unknown"
    win.chooser.remove_shown()
    assert profiles.names(window.settings) == [first] and win.profile_controls[("site", "lat")].value() == 36.8247
    win.close()


def test_start_window_says_when_working_offline(window):
    """UI-5: while Settings → Work offline is on, the start window says so (a forgotten switch looks like
    "not found" in every catalogue)."""
    page = window.start_page
    window.offline_action.setChecked(True)
    try:
        assert page.offline_banner.isVisibleTo(page) and "offline" in page.offline_banner.text().lower()
    finally:
        window.offline_action.setChecked(False)
    assert not page.offline_banner.isVisibleTo(page)


def test_settings_reset_to_the_default(window):
    """UI-13: a setting changed from the program's default shows a dot; a click on it puts the default back."""
    win = window.show_settings()
    try:
        row = next(r for _c, r, _n, _w in win.rows if r.label.text() == "Processing device")
        row.control.setValue("auto")  # another test may have left the device on the CPU
        assert not row.is_changed()
        row.control.setValue("cpu")
        assert row.is_changed() and row.dot.isEnabled()
        row.dot.click()
        assert row.control.value() == "auto" and not row.is_changed()
    finally:
        win.close()


def test_closing_the_start_window_keeps_the_area_windows(window, qtbot):
    """UI-14: the user closes the start window while an area window is open: it hides, the area goes on, and the
    program ends with the last window (File → Quit, a close that is not the user's, still ends everything)."""
    from types import SimpleNamespace

    window.show()
    window.show_workspace("photometry")
    area = window.area_windows["photometry"]
    assert area.isVisible()
    ignored = []
    window.closeEvent(SimpleNamespace(spontaneous=lambda: True, ignore=lambda: ignored.append(1)))
    assert ignored and not window.isVisible() and area.isVisible() and window.engine is not None
    ended, real = [], window.engine.shutdown
    window.engine.shutdown = lambda *a, **k: ended.append(1)
    area.close()
    window.engine.shutdown = real  # the fixture ends the workers
    assert ended == [1]


def test_settings_show_the_pixel_scale(window, qtbot):
    """ARC-16: Settings → Profiles works the pixel scale out of the pixel size and the focal length."""
    win = window.show_settings()
    qtbot.addWidget(win)
    assert "both" in win.scale.text()
    win.profile_controls[("camera", "pixel_size")].setValue(3.76)
    win.profile_controls[("optics", "focal_length")].setValue(2000)
    assert win.scale.text().startswith("0.388")


def test_a_new_project_keeps_a_copy_of_the_profile(window, tmp_path):
    """ARC-16: the site, camera and observer go into the project the first time it is opened, and stay as they were
    when the profile changes later (a project is self-contained)."""
    import json

    from astrowb.core import profiles

    profiles.update(window.settings, "site", name="TUG")
    window.open_project(tmp_path / "p.astroproj")
    kept = json.loads(window.engine.project.meta("profile"))
    assert kept["site"]["name"] == "TUG" and "camera" in kept and "observer" in kept
    profiles.update(window.settings, "site", name="Home")
    window.open_project(tmp_path / "p.astroproj")
    assert json.loads(window.engine.project.meta("profile"))["site"]["name"] == "TUG"


def test_plate_solution_checked_against_the_profile(window, tmp_path):
    """ARC-16: a solution whose pixel scale differs from the profile's is pointed out in the status bar."""
    import numpy as np

    from astrowb.core import profiles

    path = tmp_path / "solved.fits"
    fits.PrimaryHDU(np.zeros((8, 8)), fits.Header({"CTYPE1": "RA---TAN", "CTYPE2": "DEC--TAN", "CDELT1": -0.62 / 3600,
                    "CDELT2": 0.62 / 3600})).writeto(path)  # fmt: skip
    profiles.update(window.settings, "camera", pixel_size=3.76)
    profiles.update(window.settings, "optics", focal_length=2000.0)
    assert window._check_scale(path)
    win = window.area_windows.get("image", window)
    assert "0.620" in win.statusBar().currentMessage() and "0.388" in win.statusBar().currentMessage()


def test_start_window_status_strip(window):
    """UI-5 item 5: the strip names the processing device and Online / Offline; a click switches working offline."""
    assert window.compute_chip.text().startswith("Processing:")
    was = window.offline_action.isChecked()
    assert window.online_chip.text() == ("● Offline" if was else "● Online")
    window.online_chip.click()
    assert window.offline_action.isChecked() != was and window.online_chip.text() == (
        "● Online" if was else "● Offline"
    )
    window.online_chip.click()
    window.set_compute("cpu")
    assert window.compute_chip.text() == "Processing: CPU"
    window.set_compute("auto")


def test_the_site_hint_opens_settings_at_profiles(window, qtbot):
    """UI-5 item 3: the start window's "Set up your site" link opens Settings at Profiles."""
    from astrowb.ui.settings_window import SettingsWindow

    window._start_action("profiles")
    win = window.findChildren(SettingsWindow)[-1]
    qtbot.addWidget(win)
    assert win.categories.currentItem().text() == "Profiles"


def test_a_run_copied_as_python_runs_again(window, tmp_path):
    """ARC-12 item 3: History → Copy as Python gives a script line that runs the step with the same values."""
    from astrowb.ui.project_page import python_for

    run = {"step": "image.process", "inputs": {"image": "a.fits", "output": "b.fits"},
           "params": {"operation": "median", "size": 3}}  # fmt: skip
    text = python_for(run)
    assert text.startswith("from astrowb import api") and "image='a.fits'," in text and "size=3," in text
    called = {}
    import astrowb.api as api

    real, api.run = api.run, lambda step, **kw: called.update(step=step, **kw)
    try:
        exec(compile(text, "copied", "exec"), {})
    finally:
        api.run = real
    assert called == {"step": "image.process", "image": "a.fits", "output": "b.fits", "operation": "median", "size": 3}
    window.project_page.show_run({**run, "status": "done", "started": "now"})
    assert window.project_page.copy_python() == text


def test_a_run_saved_as_a_recipe_loads_as_an_automation(window, tmp_path):
    """ARC-12 item 3: History → Save as recipe… writes an automation with the step and its settings; its inputs are
    asked for when it runs."""
    from astrowb.engine import automation

    run = {"step": "image.process", "status": "done", "started": "2026-11-11 21:00",
           "inputs": {"image": "a.fits"}, "params": {"operation": "median"}}  # fmt: skip
    window.project_page.show_run(run)
    auto = automation.load(window.project_page.save_recipe(tmp_path / "r.json"))
    assert auto["steps"] == [{"step": "image.process", "params": {"operation": "median"}}]
    assert "image" in automation.needed(auto)


def test_practice_velocities_open_and_fit_in_the_spectroscopy_window(window, tmp_path):
    """ARC-21: sb2.csv opens through Velocity → Open a velocity table… and its orbit is fitted from there."""
    from astrowb import sampledata
    from astrowb.ui import velocity_table

    path = sampledata.sb2(tmp_path)
    window.show_workspace("spectroscopy")
    vel = window.spectro_page.velocity_tab
    texts = [a.text() for m in window.area_windows["spectroscopy"].menuBar().actions() if m.menu()
             for a in m.menu().actions()]  # fmt: skip
    assert "Open a velocity table…" in texts
    rows = velocity_table.open_dialog(vel, str(path))
    assert len(rows) == 30 and vel._is_sb2() and vel.orbit_button.isEnabled()
    asked = []
    vel.orbit_requested.connect(lambda inputs, params: asked.append(inputs))
    vel.period.setValue(4.6)
    vel._orbit()
    assert len(asked[0]["rv2"]) == 30
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n")
    assert velocity_table.open_dialog(vel, str(bad)) is None and "time column" in vel.status.text()


def test_help_lists_the_libraries_and_their_licences(window, qtbot):
    """UI-17: Help → Licences of the libraries… shows every library in the program with its licence (Qt's LGPL)."""
    from astrowb.ui import help_checks, licences
    from astrowb.ui.kit.table import TableView

    found = {name.lower(): lic for name, _version, lic in licences.rows()}
    qt = next(lic for name, lic in found.items() if name.startswith("pyside6"))  # PySide6 or PySide6_Essentials
    assert "LGPL" in qt and "numpy" in found and "astrowb" not in found
    dialog = help_checks._licences(window)
    qtbot.addWidget(dialog)
    assert dialog.findChild(TableView).model.rowCount() == len(found)


def test_about_names_the_processing_setting_without_opening_the_gpu(window, monkeypatch):
    from astrowb import compute

    monkeypatch.setattr(compute, "device", lambda: (_ for _ in ()).throw(AssertionError("GPU opened")))
    shown = []
    monkeypatch.setattr("astrowb.ui.main_settings.QMessageBox.about", lambda *a: shown.append(a[2]))
    window.about()
    assert "Processing:" in shown[0]


def test_guided_task_drives_the_real_window(window, qtbot):
    """UI-8: Help → Guided tasks: every step's Show me marks a control of the real window; Next goes to the end."""
    from astrowb.ui import help_checks
    from astrowb.ui.kit import guided

    tasks = guided.available("en")
    assert tasks and all(t["steps"] for t in tasks)
    for task in tasks:
        bar = help_checks.start_guided(window, task)
        bar.window_.show()
        for i in range(len(task["steps"])):
            assert bar.show_me() and bar.mark.isVisible(), (task["title"], i)
            bar.next()
        assert bar.window_.findChild(guided.GuidedBar) is None or not bar.isVisible()
    assert guided.load(tasks[0]["path"], "tr")["title"] != tasks[0]["title"]  # the Turkish script


def test_shortcuts_are_changed_in_settings_and_kept(window, qtbot, tmp_path):
    """UI-12 / UI-13: Settings → Shortcuts changes an action's keys in every open window, keeps them for the next
    start, and the dot puts the program's keys back."""
    from PySide6.QtGui import QAction, QKeySequence

    from astrowb.ui.main_window import MainWindow

    window.show_workspace("photometry")
    win = window.show_settings()
    qtbot.addWidget(win)
    names = [w.categories.item(i).text() for w in (win,) for i in range(w.categories.count())]
    assert "Shortcuts" in names and "act_show_settings" in win.shortcut_fields
    row = next(row for _c, row, _n, _w in win.rows if row.label.text() == "All settings…")
    row.control.setKeySequence(QKeySequence("Ctrl+Alt+J"))
    acts = window.findChildren(QAction, "act_show_settings")
    assert acts and all(a.shortcut().toString() == "Ctrl+Alt+J" for a in acts)
    again = MainWindow(window.settings)  # the next start
    qtbot.addWidget(again)
    try:
        assert again.findChildren(QAction, "act_show_settings")[0].shortcut().toString() == "Ctrl+Alt+J"
    finally:
        again.engine.shutdown()
    row.reset()
    assert acts[0].shortcut().toString(QKeySequence.PortableText) == "Ctrl+,"


def test_why_these_stars(window):
    """PHO-17: after a suggestion from Gaia the table of every judged star opens, its verdicts in words."""
    page = window.photometry_page
    page.target, page._radii_set = (10.0, 10.0), True  # no images: the radii are not chosen again
    row = {"index": 1, "x": 40.0, "y": 30.0, "mag": 12.1, "colour": 0.8, "distance": 36.0, "peak": 9000.0,
           "snr": 300.0}  # fmt: skip
    table = [row | {"verdict": "chosen"}, row | {"index": 2, "verdict": "neighbour"}]
    page.set_comparisons([(40.0, 30.0)], {"colour": 0.7, "same_colour": True, "table": table})
    assert page.why_button.isEnabled() and "Why these stars?" in page.result.text()
    from astrowb.ui.kit.table_view import DataTable
    from astrowb.ui.photometry_stars import why_dialog

    d = why_dialog(page, page.judged_stars)
    view = d.findChild(DataTable)
    assert view.table.rowCount() == 2
    texts = {view.table.item(r, 0).text() for r in range(2)}
    assert texts == {"chosen", "a neighbour in its aperture or sky ring"}
    page.set_comparisons([], None)
    assert not page.why_button.isEnabled()


def test_a_star_left_out_can_be_used_anyway(window):
    """PHO-17 "Use anyway": the user's choice beats the rules; a star already used cannot be added twice."""
    from astrowb.ui.photometry_stars import why_dialog

    page = window.photometry_page
    page.target, page._radii_set = (10.0, 10.0), True
    row = {"index": 1, "mag": 12.1, "colour": 0.8, "distance": 36.0, "peak": 9000.0, "snr": 300.0}
    table = [row | {"x": 40.0, "y": 30.0, "verdict": "chosen"}, row | {"x": 70.0, "y": 50.0, "verdict": "neighbour"}]
    page.set_comparisons([(40.0, 30.0)], {"colour": 0.7, "same_colour": True, "table": table})
    d = why_dialog(page, page.judged_stars)
    from astrowb.ui.kit.table_view import DataTable

    view = d.findChild(DataTable)
    view.row_chosen.emit((40.0, 30.0))
    assert not d.use_button.isEnabled()
    view.row_chosen.emit((70.0, 50.0))
    d.use_button.click()
    assert page.comps == [(40.0, 30.0), (70.0, 50.0)] and not d.use_button.isEnabled()


def test_the_checks_tab(window):
    """PHO-33: the Photometry window's Checks tab lists the frames behind cloud."""
    window.show_workspace("photometry")
    page = window.photometry_page
    n = 40
    comp = np.full((n, 2), 1e5)
    comp[10:13] *= 0.5
    lc = {"comp_flux": comp.tolist(), "fwhm": [3.0] * n, "xy": [[[100.0, 100.0]]] * n, "peak": [[2e4]] * n,
          "saturation": 6e4, "file": [f"f{i}.fits" for i in range(n)], "rel_flux": [1.0] * n,
          "ellipticity": [0.1] * n, "extra": [{"role": "check", "rel_flux": [0.5] * n}]}  # fmt: skip
    flags = page.checks.show_checks(lc)
    assert flags["cloud"] == [10, 11, 12] and page.checks.table.table.rowCount() == 3
    assert "behind cloud" in page.checks.verdict.text()
    assert page.checks.table.table.item(0, 1).text() == "f10.fits"
    panels = page.checks.panels.figure.panels  # the series this curve has
    labels = ["Comparison counts", "FWHM", "x", "y", "Ellipticity", "Target peak / limit", "Comparison − check (mag)"]
    assert [p.y.label for p in panels] == labels
    assert np.allclose(panels[5].series[0].y, 1 / 3) and np.allclose(panels[6].series[0].y, 0)
    marked = panels[0].series[1]  # the cloud marked on every panel
    assert marked.name == "Flagged" and list(marked.x) == [10, 11, 12] and all(len(p.series) == 2 for p in panels)
    crossed = page.checks.mark(np.arange(n), np.ones(n), lc)  # PHO-36: crossed on the light curve it judged
    assert page.checks.mark(np.arange(n), np.ones(n), dict(lc)) == []  # not on another curve
    assert len(crossed) == 1 and list(crossed[0].x) == [10, 11, 12]
    lc["flags"] = [["C" if i == 30 else "", ""] for i in range(n)]  # a cosmic ray in the target's aperture
    flags = page.checks.show_checks(lc)
    menu = page.checks.leave_kind.menu()
    assert flags["spike"] == [30] and page.checks.leave_kind.isEnabled()
    assert [a.text() for a in menu.actions()] == [
        "behind cloud (3)",
        "cosmic ray or hot pixel in an aperture (1)",
    ]
    left = []
    page.checks.leave_out_flagged = lambda kind=None: left.append(kind)
    menu.actions()[1].trigger()
    del page.checks.leave_out_flagged  # the class's own again
    assert left == ["spike"]


from astrowb.ui.kit.tokens import role  # noqa: E402


def test_the_checks_marks_frames_and_the_stage_line(window, tmp_path):
    """PHO-33: flagged frames carry the reason in the Frames table (once, however often judged); the Light curve
    stage shows the verdict."""
    window.show_workspace("photometry")
    page = window.photometry_page
    n = 6
    page.images = [str(tmp_path / f"f{i}.fits") for i in range(n)]
    comp = np.full((n, 2), 1e5)
    comp[2:4] *= 0.5
    lc = {"comp_flux": comp.tolist(), "file": [f"f{i}.fits" for i in range(n)], "rel_flux": [1.0] * n}
    page.checks.show_checks(lc)
    page.checks.show_checks(lc)
    assert page.frame_table.item(2, 0).toolTip() == "behind cloud" and page.frame_table.item(0, 0).toolTip() == ""
    assert page.frame_table.item(3, 1).foreground().color().name() == role("non_linear")
    assert "behind cloud" in page.checks.line.text()
    assert window.area_windows["photometry"].stage_panels["lightcurve"].isAncestorOf(page.checks.line)


def test_the_checks_tab_shows_red_noise(window):
    """PHO-34: the RMS against bin size of the check star: white noise follows the 1/√N line (β ≈ 1), a slow
    wander does not (β well above 1)."""
    window.show_workspace("photometry")
    page = window.photometry_page
    rng = np.random.default_rng(8)
    n = 400
    white = 1 + rng.normal(0, 0.002, n)
    red = white + 0.003 * np.sin(np.arange(n) / 25.0)
    for curve, low, high in ((white, 0.8, 1.25), (red, 2.0, 99)):
        lc = {"comp_flux": [[1e5, 1e5]] * n, "rel_flux": [1.0] * n, "file": [""] * n,
              "extra": [{"name": "C3", "role": "check", "rel_flux": curve.tolist()}]}  # fmt: skip
        page.checks.show_checks(lc)
        assert low < page.checks.beta < high and page.checks.rms_box.isVisibleTo(page.checks)
        fig = page.checks.rms.figure
        assert "check star" in fig.title and f"β = {page.checks.beta:.2f}" in fig.title
        panel = fig.panels[0]
        assert panel.x.scale == panel.y.scale == "log" and [s.name for s in panel.series][-1] == "white noise"
    from time import perf_counter

    n = 1000  # the draw of a long night stays quick
    lc = {"comp_flux": [[1e5, 1e5]] * n, "rel_flux": [1.0] * n, "fwhm": [3.0] * n, "file": [""] * n,
          "extra": [{"name": "C3", "role": "check", "rel_flux": (1 + rng.normal(0, 0.002, n)).tolist()}]}  # fmt: skip
    page.checks._draw_panels(lc, {"cloud": list(range(0, n, 7))})  # once untimed: first-use costs are not the draw
    start = perf_counter()
    page.checks._draw_panels(lc, {"cloud": list(range(0, n, 7))})
    page.checks._draw_rms(lc)
    took = perf_counter() - start
    import sys

    if sys.gettrace() is None:  # coverage (the Linux CI job) traces every line and makes this 10x slower
        assert took < 0.5  # 50-60 ms here (the accept is 150 ms); slow, loaded CI runners need room


def test_the_checks_tab_offers_to_scale_errors_that_are_too_small(window):
    """PHO-34: scatter 2× the stated errors: the tab says so and scales them beside the formal ones (undone by a
    second press); the AAVSO magnitudes' errors follow."""
    from astrowb.photometry.export import ensemble_magnitudes

    window.show_workspace("photometry")
    page = window.photometry_page
    n = 200
    rel = 1 + np.random.default_rng(4).normal(0, 0.002, n)
    lc = {"time": list(range(n)), "comp_flux": [[1e5, 1e5]] * n, "rel_flux": rel.tolist(),
          "rel_flux_err": [0.001] * n, "file": [""] * n}  # fmt: skip
    page.light_curve = lc
    page.checks.show_checks(lc)
    assert "too small" in page.checks.noise.text() and page.checks.scale_button.isVisible() is not None
    page.checks.scale_button.click()
    f = lc["error_scale"]
    assert 1.8 < f < 2.2 and np.allclose(lc["rel_flux_err_scaled"], 0.001 * f) and lc["rel_flux_err"][0] == 0.001
    assert np.allclose(ensemble_magnitudes(lc, [10.0, 10.0])[1], 1.0857 * 0.001 * f / rel, rtol=1e-3)
    page.checks.scale_button.click()
    assert "error_scale" not in lc and "rel_flux_err_scaled" not in lc


def test_automatic_steps_can_be_turned_off(window, qtbot, tmp_path):
    """Settings → Automatic steps: with the switches off, opening frames and clicking the target start nothing by
    themselves; the buttons still do it (the owner, 2026-11-13)."""
    from astrowb.ui import automatic
    from astrowb.ui.settings_window import SettingsWindow

    dlg = SettingsWindow(window)
    for key, *_ in automatic.STEPS:
        from astrowb.ui.kit.fields import Toggle

        box = dlg.findChild(Toggle, f"auto_{key}")
        assert box is not None and box.isChecked()
        box.setChecked(False)
        assert not automatic.on(key, window.settings)
    dlg.close()
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[:60, :80]
    paths = []
    for i in range(3):
        img = rng.normal(100, 3, (60, 80)) + 2e4 / 14 * np.exp(-((xx - 30) ** 2 + (yy - 20) ** 2) / 4.5)
        h = fits.Header({"DATE-OBS": f"2026-10-01T20:{i:02d}:00", "EXPTIME": 30.0, "RA": 30.0, "DEC": 40.0})
        fits.PrimaryHDU(img.astype(np.float32), h).writeto(tmp_path / f"a{i}.fits")
        paths.append(tmp_path / f"a{i}.fits")
    page = window.photometry_page
    asked = []
    page.field_requested.connect(lambda *a: asked.append("field"))
    page.suggest_requested.connect(lambda *a: asked.append("suggest"))
    page.set_images(paths)
    page._clicked(30, 20)
    assert asked == [] and "Identify the field" in page.field_label.text()
    page.identify_button.click()
    page.suggest_button.click()
    assert asked == ["field", "suggest"]


def test_comparison_rules_set_by_the_user(window, qtbot):
    """PHO-17 rules section: the user's window, distance and count go with every Suggest; defaults restore."""
    from astrowb.ui import comparison_rules

    page = window.photometry_page
    page.rules_button.click()
    d = page.rules_dialog
    d.widgets["brighter_by_max"].setValue(0.5)
    d.widgets["max_distance_arcmin"].setValue(5)
    d.widgets["count"].setValue(3)
    d.accept()
    r = comparison_rules.rules()
    assert r["brighter_by_max"] == 0.5 and r["max_distance_arcmin"] == 5 and r["count"] == 3
    page.images, page.target, page.comps = ["a.fits"], (10.0, 10.0), []
    page._series = lambda: ["a.fits"]
    with qtbot.waitSignal(page.suggest_requested) as sent:
        page._suggest(auto=False)
    assert sent.args[2]["rules"]["count"] == 3
    page.rules_button.click()
    d = page.rules_dialog
    assert d.widgets["count"].value() == 3
    next(b for b in d.findChildren(type(page.rules_button)) if "defaults" in b.text()).click()
    d.accept()
    assert comparison_rules.rules()["count"] == 8 and comparison_rules.rules()["max_distance_arcmin"] is None


def test_nearby_eclipsing_binary_check_in_the_window(window, monkeypatch):
    """PHO-23: the button asks for the field first; with it, the step's rows come back as a table, a summary line."""
    from astrowb.ui import photometry_neb

    window.show_workspace("photometry")
    page = window.photometry_page
    page.neb_button.click()
    assert "Mark the target" in page.transit_result.text()
    page.images, page.target, page.comps, page.field, page.ref = ["a.fits"], (40.0, 60.0), [(100.0, 60.0)], None, 0
    page.neb_button.click()
    assert "Identify the field" in page.transit_result.text()
    page.field, asked = {"stars": {}, "scale": 1.0}, []
    page._series = lambda: ["a.fits"]
    monkeypatch.setattr(window, "run_step_for", lambda *a, **k: asked.append((a, k)))
    photometry_neb.run(window, page, depth=4.0)
    (area, step, inputs, params), kw = asked[0]
    assert step == "photometry.neb_check" and params["depth_ppt"] == 4.0 and inputs["comps_xy"] == [[100.0, 60.0]]
    row = {"disposition": "Not cleared", "gmag": 12.8, "separation": 40.0, "dmag": 2.8, "required_ppt": 50.0,
           "rms_ppt": 20.0, "ratio": 2.5, "x": 60.0, "y": 30.0}  # fmt: skip
    kw["on_done"]({"neb": [row, row | {"disposition": "Cleared", "x": 60.0, "y": 90.0}]})
    assert "1 of 2 neighbours cleared" in page.transit_result.text()
    assert page.neb_dialog.findChild(photometry_neb.DataTable).table.rowCount() == 2
    assert "params" not in kw and "apertures" not in params  # one aperture: nothing passed
    page.light_curve = {"by_aperture": {"radii": [3.0, 6.0]}}
    photometry_neb.run(window, page, depth=4.0)
    assert asked[1][0][3]["apertures"] == [[3.0, page.r_in.value(), page.r_out.value()],
                                           [6.0, page.r_in.value(), page.r_out.value()]]  # fmt: skip
    asked[1][1]["on_done"]({"neb": [row | {"r_ap": 6.0, "apertures": [{"r_ap": 6.0, "disposition": "Not cleared"}]}]})
    table = page.neb_dialog.findChild(photometry_neb.DataTable).table
    assert table.columnCount() == 12 and float(table.item(0, 11).text()) == 6


def test_oc_says_when_hjd_has_no_time_scale(window, tmp_path):
    path = tmp_path / "minima.txt"
    path.write_text("# HJD error type source\n2459000.5123 0.0004 I Paper 2020\n2459010.5100 0.0004 I Paper 2020\n")
    window.oc_page._load(str(path))
    assert "taken as UTC" in window.oc_page.result.text() and "69 s" in window.oc_page.result.text()


def test_transit_mcmc_choice_and_its_text(window):
    """PHO-26 MCMC: the box sends the steps with the fit; the result says the posterior intervals."""
    from astrowb.ui.photometry_transit import result_text

    page = window.photometry_page
    assert not page.transit_mcmc.isChecked()
    out = {"values": {"tc": 2461347.6112, "a_rs": 6.3, "b": 0.6}, "errors": {"tc": 5e-4, "a_rs": 0.5, "b": 0.07},
           "derived": {"depth_ppt": 21.9, "depth_mmag": 24.1, "t14_h": 1.64, "t23_h": 0.96, "inc": 84.1,
                       "rho_star": 2.4}, "chi2r": 1.06, "rms_ppt": 4.0, "beta": 1.0,
           "mcmc": {"params": {"tc": (2461347.61121, 4.8e-4, 5.1e-4), "b": (0.61, 0.12, 0.07)}, "acceptance": 0.3,
                    "converged": False}}  # fmt: skip
    text = result_text(out)
    assert "MCMC: tc 2461347.611210 −0.000480 +0.000510; b 0.6100 −0.1200 +0.0700." in text
    assert "not converged" in text


def test_transit_fit_filled_from_the_archive(window, monkeypatch):
    """PHO-26 archive fill: period and T0 into the fields; the fit starts from the archive's k, a/R★, b."""
    from astrowb.ui import photometry_transit

    page = window.photometry_page
    target = {"name": "Qatar-1 b", "period": 1.4200242, "t0": 2456234.103218, "k": 0.14629, "a_rs": 6.247, "b": 0.645}
    photometry_transit.fill(page, target)
    assert page.period.text() == "1.4200242" and page.t0.text() == "2456234.103218"
    assert "Rp/R★ 0.14629" in page.transit_result.text()
    n = 50
    page.light_curve = {"time": list(np.linspace(0, 0.2, n)), "rel_flux": [1.0] * n, "rel_flux_err": [0.002] * n}
    asked = []
    monkeypatch.setattr(window, "run_step_for", lambda *a, **k: asked.append(a))
    page.transit_button.click()
    params = asked[-1][3]
    assert (params["k"], params["a_rs"], params["b"]) == (0.14629, 6.247, 0.645) and params["mcmc_steps"] == 0
    assert params["eclipse"] is False
    page.transit_eclipse.setChecked(True)  # the shape stays the archive's; the eclipse is asked for
    page.transit_button.click()
    params = asked[-1][3]
    assert params["eclipse"] is True and (params["k"], params["a_rs"], params["b"]) == (0.14629, 6.247, 0.645)


def test_the_guide_leads_back_to_the_start_page(window):
    """User feedback UF-8: the guide had no way back to the start page."""
    window.show_workspace("guide")
    assert window.current_workspace() == "guide"
    window.guide_page.home_button.click()
    assert window.current_workspace() == "start"


def test_models_never_fit_from_an_invented_period(window, tmp_path):
    """User feedback UF-20: the fit started from P = 1 d, T0 = 0 and drew nonsense. Now the period and T0 are empty;
    with none known the fit is refused with what to do; with Light curves' period search done it takes that."""
    page = window.models_page
    path = tmp_path / "lc.csv"
    path.write_text("time,rel_flux\n" + "\n".join(f"{2459000 + i / 100},{1 - 0.3 * (i % 10 == 0)}" for i in range(200)))
    page.file.edit.setText(str(path))
    assert page.table.item(0, 1).text() == "" and page.table.item(1, 1).text() == ""
    asked = []
    page.fit_requested.connect(lambda inputs, params: asked.append(inputs))
    page.fit_button.click()
    assert not asked and "Give the period" in page.status.text()
    pp = window.period_page
    pp.time, pp.flux, pp.best, pp.magnitudes = [2459000.0, 2459000.05, 2459000.1], [1.0, 0.7, 1.0], 0.1, False
    page.fit_button.click()
    assert asked and asked[0]["start"]["period"] == 0.1 and asked[0]["start"]["t0"] == 2459000.05


def test_identify_again_asks_the_catalogues(window, monkeypatch):
    """User feedback UF-14: a second "Identify the field" read the saved answer; it now asks again (fresh)."""
    from astrowb.ui.photometry_stars import identify_field

    page = window.photometry_page
    asked = []
    monkeypatch.setattr(window, "run_step", lambda step, inputs, params=None, **k: asked.append((step, params)))
    page.images = ["a.fits"]
    identify_field(page)
    page.field = {"header": ""}
    identify_field(page)
    assert asked[0][1] == {"fresh": False} and asked[1][1] == {"fresh": True}


def test_the_fresh_identification_bypasses_the_cache(monkeypatch, tmp_path):
    from astrowb.engine.steps import execute
    from astrowb.photometry import field
    from astrowb.services import cache

    seen = []
    monkeypatch.setattr(field, "identify", lambda path, ctx: seen.append(cache._fresh[0]) or {"stars": {}})

    class Ctx:
        def progress(self, *a):
            pass

    (tmp_path / "a.fits").write_bytes(b"")
    execute("photometry.identify_field", {"image": str(tmp_path / "a.fits")}, {"fresh": True}, Ctx())
    execute("photometry.identify_field", {"image": str(tmp_path / "a.fits")}, {}, Ctx())
    assert seen == [True, False]


def test_faint_variable_stars_are_listed_not_ringed(window):
    """User feedback UF-13: rings on blank sky were VSX stars too faint to see; only visible ones are ringed (and
    named with their magnitude), the faint ones stay in the list, and ring when chosen."""
    page = window.photometry_page
    page.viewer.set_image(np.zeros((100, 120), np.float32))
    page.images = ["x.fits"]
    field = {"header": "", "matched": 50, "scale": 0.6, "stars": {}, "object": None,
             "variables": [{"name": "NY Vir", "mag": 13.3, "x": 30.0, "y": 40.0},
                           {"name": "Faint 1", "mag": 19.2, "x": 60.0, "y": 40.0},
                           {"name": "No mag", "mag": None, "x": 90.0, "y": 40.0}]}  # fmt: skip
    page.show_field(field)
    names = [m[4] for m in page.viewer.marker_list]
    assert names == ["NY Vir (13.3 mag)"]
    assert "too faint to see" in page.variables.itemText(1) and "too faint" not in page.variables.itemText(0)
    page.variables.setCurrentIndex(1)
    assert [m[4] for m in page.viewer.marker_list][-1].startswith("Faint 1")


def test_the_planning_window_has_stages(window):
    """UI-16.8: Site and night, Targets, Night, Schedule and send as stages beside the chart; a step done marks its
    stage on the rail."""
    win = window.open_area("plan")
    page = window.plan_page
    assert list(win.stage_panels) == ["site", "targets", "night", "schedule"]
    assert win.stage_panels["site"].isAncestorOf(page.lat) and win.stage_panels["targets"].isAncestorOf(page.table)
    assert win.stage_panels["night"].isAncestorOf(page.plan_button)
    assert win.stage_panels["schedule"].isAncestorOf(page.send_button)
    page.guide.set_state(1, "done")
    assert win.rail.states["targets"] == "done" and page.guide.states[1] == "done"
    win.close()


def test_the_plan_chart_choices_are_visible_in_every_stage(window):
    """UI-16.8: "More charts…" sits beside the chart, outside the stages, and shows with every stage chosen."""
    win = window.open_area("plan")
    win.show()
    page = window.plan_page
    assert not any(p.isAncestorOf(page.more_button) for p in win.stage_panels.values())
    for key in win.stage_panels:
        win.rail.choose(key)
        assert page.more_button.isVisible(), key
    win.close()


def test_the_oc_window_has_stages(window):
    """UI-16.5: Minima, Ephemeris, Model, Fit and report as stages beside the O−C diagram."""
    win = window.open_area("oc")
    page = window.oc_page
    assert list(win.stage_panels) == ["minima", "ephemeris", "model", "uncertainty", "report"]
    assert win.stage_panels["minima"].isAncestorOf(page.text) and win.stage_panels["ephemeris"].isAncestorOf(page.t0)
    assert win.stage_panels["model"].isAncestorOf(page.apsidal)
    assert win.stage_panels["uncertainty"].isAncestorOf(page.use_mcmc)
    assert win.stage_panels["report"].isAncestorOf(page.fit_button)
    page.text.setPlainText("2455867.40274 0.00005 I")
    assert win.rail.states["minima"] == "done"
    win.close()


def test_the_oc_window_results_tabs_and_stale_mark(window):
    """UI-16.5: a fit fills the Minima and Parameters tabs; changing an input afterwards marks them out of date."""
    win = window.open_area("oc")
    page = window.oc_page
    assert page.minima_view.table.rowCount() == 0
    page.text.setPlainText(
        "\n".join(f"{2455000.0 + 0.5 * k + (0.0004 if k % 7 == 0 else 0):.6f} 0.0003 I" for k in range(0, 60, 2))
    )
    page.period.setText("1.0")
    page.t0.setText("2455000.0")
    assert page.run_fit() is not None
    assert page.minima_view.table.rowCount() == 30 and page.parameters_view.table.rowCount() >= 3
    assert "(out of date)" not in win.docks["result_parameters"].windowTitle()
    page.period.setText("1.0001")
    assert "(out of date)" in win.docks["result_minima"].windowTitle()
    page.run_fit()
    assert "(out of date)" not in win.docks["result_minima"].windowTitle()
    win.close()


def test_the_calibration_window_has_stages(window):
    """UI-16.2: Frames, Calibrate, Continue as stages beside the list of frames and its problems; a step done marks
    its stage on the rail."""
    win = window.open_area("calibrate")
    page = window.calibrate_page
    assert list(win.stage_panels) == ["frames", "check", "masters", "calibrate", "review", "continue"]
    assert win.stage_panels["frames"].isAncestorOf(page.lights) and win.stage_panels["frames"].isAncestorOf(page.folder)
    assert win.stage_panels["calibrate"].isAncestorOf(page.output) and win.stage_panels["calibrate"].isAncestorOf(
        page.run_button
    )
    assert win.stage_panels["calibrate"].isAncestorOf(page.result)
    assert win.stage_panels["continue"].isAncestorOf(page.photometry_button)
    assert win.stage_panels["continue"].isAncestorOf(page.stack_options)
    assert win.stage_panels["masters"].isAncestorOf(page.masters_button)
    assert not any(p.isAncestorOf(page.table) for p in win.stage_panels.values())  # the list stays the view
    page.guide.set_state(2, "done")
    assert win.rail.states["calibrate"] == "done" and page.guide.states[2] == "done"
    win.close()


def test_the_calibration_window_has_no_grey_paragraph(window):
    """CAL-W: no muted paragraph in the stages or the view; the folder layout and the type detection are in the
    Help panel F1 opens on the Frames stage."""
    from PySide6.QtWidgets import QLabel

    win = window.open_area("calibrate")
    page = window.calibrate_page
    grey = [w.text() for w in win.findChildren(QLabel) if w.property("muted") and "More…" in w.text()]
    assert not grey, grey
    win.help_for_widget(page.lights)
    text = win.help_panel.text.toPlainText()
    assert win.docks["help"].isVisible() and "BDF" in text and "IMAGETYP" in text and "Double-click" in text
    win.close()


def test_the_models_window_has_stages(window):
    """UI-16.6: Data, System, Stars, Extras, Fit, Uncertainty as stages beside the light curve and its model; hidden
    on the visual-binary tab; the fitted values come as a Parameters results tab."""
    win = window.open_area("orbits")
    page = window.models_page
    panels = win.stage_panels
    assert list(panels) == ["data", "system", "stars", "extras", "fit", "uncertainty"]
    assert panels["data"].isAncestorOf(page.file) and panels["system"].isAncestorOf(page.table)
    assert panels["stars"].isAncestorOf(page.ld[1][1]) and panels["extras"].isAncestorOf(page.exposure)
    assert panels["extras"].isAncestorOf(page.use_orbit) and panels["extras"].isAncestorOf(page.overlay_button)
    assert panels["fit"].isAncestorOf(page.fit_button) and panels["fit"].isAncestorOf(page.status)
    assert panels["fit"].isAncestorOf(page.results_button) and panels["fit"].isAncestorOf(page.wd_button)
    assert panels["uncertainty"].isAncestorOf(page.use_mcmc) and panels["uncertainty"].isAncestorOf(page.mcmc_steps)
    assert panels["uncertainty"].isAncestorOf(page.posterior_button)
    assert not any(p.isAncestorOf(page.plot) for p in panels.values())
    assert "result_parameters" in win.docks
    page.guide.set_state(1, "done")
    assert win.rail.states["system"] == "done"
    page.tabs.setCurrentIndex(1)
    assert not win.docks["stages"].isVisibleTo(win)
    page.tabs.setCurrentIndex(0)
    assert win.docks["stages"].isVisibleTo(win)
    win.close()


def test_the_light_curves_window_has_stages(window):
    """UI-16.4: Data, Clean, Search beside the period-search plots, Frequencies and Variables for the other tabs."""
    win = window.open_area("timeseries")
    page = window.lightcurve_page.period_page
    assert list(win.stage_panels) == ["data", "clean", "search", "fold", "frequencies", "variables", "report"]
    assert win.stage_panels["data"].isAncestorOf(page.source) and win.stage_panels["data"].isAncestorOf(
        page.fetch_button
    )
    assert win.stage_panels["clean"].isAncestorOf(page.clip_button) and win.stage_panels["clean"].isAncestorOf(
        page.units_button
    )
    assert win.stage_panels["search"].isAncestorOf(page.method) and win.stage_panels["search"].isAncestorOf(
        page.search_button
    )
    assert not any(p.isAncestorOf(page.plot) for p in win.stage_panels.values())
    page.guide.set_state(1, "done")
    assert win.rail.states["clean"] == "done"
    fp, vf = window.lightcurve_page.frequency_page, window.lightcurve_page.varfind_page
    assert win.stage_panels["frequencies"].isAncestorOf(fp.button) and win.stage_panels["variables"].isAncestorOf(
        vf.button
    )
    win.show_stage("variables")  # a stage of another tab brings that tab forward
    assert window.lightcurve_page.currentWidget() is vf
    window.lightcurve_page.setCurrentIndex(1)
    assert win.rail.current == "frequencies" and win.docks["stages"].isVisibleTo(win)
    fp.guide.set_state(1, "done")
    assert win.rail.states["frequencies"] == "done"
    win.close()


def test_the_remote_sensing_window_has_stages(window):
    """UI-16.13: Scene, Display, Indices, Classes as stages beside the map; the read-out and the plot stay."""
    win = window.open_area("remotesensing")
    page = window.rs_page
    assert list(win.stage_panels) == ["scene", "display", "indices", "classes", "export"]
    assert win.stage_panels["scene"].isAncestorOf(page.open_button) and win.stage_panels["scene"].isAncestorOf(
        page.info
    )
    assert win.stage_panels["display"].isAncestorOf(page.show_combo)
    assert win.stage_panels["indices"].isAncestorOf(page.compute_button)
    assert win.stage_panels["classes"].isAncestorOf(page.classify_button)
    assert win.stage_panels["classes"].isAncestorOf(page.pca_button)
    assert not any(p.isAncestorOf(page.plot) or p.isAncestorOf(page.readout) for p in win.stage_panels.values())
    assert page.plot.isVisibleTo(page) and not page.guide.isVisibleTo(page)
    page.guide.set_state(2, "done")
    assert win.rail.states["indices"] == "done"
    win.close()


def test_the_remote_sensing_window_shows_histogram_statistics_and_products(window, tmp_path):
    """UI-16.13: the Histogram and Statistics tabs follow the shown band; Export lists the products written."""
    from test_remotesensing import scene

    path, _, _ = scene(tmp_path)
    win = window.open_area("remotesensing")
    page = window.rs_page
    page.open(str(path))
    assert win.stage_panels["export"].isAncestorOf(page.products_list)
    table = page.statistics_view.table
    assert table.rowCount() == 10 and table.item(0, 1).text() == str(60 * 80)
    page.show_product({"path": str(path), "explained": None})
    assert page.products_list.count() == 1
    from astrowb.ui.rs_views import histogram_figure

    assert histogram_figure([[float("nan")]], "x") is None
    win.close()


def test_the_observing_window_has_stages(window):
    """UI-16.9: Connect, Point, Focus, Sequence, Night as stages beside the exposure rows; the commands stay in
    the page's buttons."""
    win = window.open_area("observe")
    page = window.observe_page
    assert list(win.stage_panels) == ["connect", "point", "focus", "sequence", "night"]
    panels = win.stage_panels
    assert panels["connect"].isAncestorOf(page.url) and panels["connect"].isAncestorOf(page.safety)
    assert panels["point"].isAncestorOf(page.target) and panels["point"].isAncestorOf(page.preview_exp)
    assert panels["focus"].isAncestorOf(page.buttons["autofocus"]) and panels["focus"].isAncestorOf(page.filter_name)
    assert panels["sequence"].isAncestorOf(page.start_button) and panels["night"].isAncestorOf(page.log)
    assert not any(p.isAncestorOf(page.exposures) for p in panels.values())
    win.close()


def test_the_project_window_has_tabs(window, tmp_path):
    """UI-16.14: Files, History and Methods text as tabs; the methods text comes from the successful runs and can
    be copied."""
    from PySide6.QtWidgets import QApplication

    window.open_project(tmp_path / "p.astroproj")
    page = window.project_page
    assert [page.tabs.tabText(i) for i in range(page.tabs.count())] == ["Files", "History", "Methods text", "Tasks"]
    assert page.tabs.widget(0) is page.files_list and page.tabs.widget(1).isAncestorOf(page.runs_table)
    project = window.engine.project
    run = project.start_run("stacking.stack", {}, {"align": "stars", "method": "median", "rejection": "sigma clip"})
    project.finish_run(run, "done", {})
    page.tabs.setCurrentIndex(2)
    assert "aligned by stars and combined by their median with sigma clip rejection" in page.methods_text.toPlainText()
    page.methods_button.click()
    assert QApplication.clipboard().text() == page.methods_text.toPlainText()


def test_the_automation_window_chain_of_cards(window):
    """UI-16.12 (smallest form): the steps are a chain of cards with a one-line summary; selecting a card selects
    the step and shows its settings in the inspector on the right; Add / Up / Remove work on the chain."""
    page = window.automation_page
    page.new()
    assert page.steps.count() == 0
    page.add_step("calibration.scan")
    page.add_step("fits.save_as")
    assert page.steps.count() == 2 and page.steps.currentRow() == 1
    page.settings_table.item(0, 1).setText("scan.folder")  # an input link shows on the card
    cards = page.steps._group.buttons()
    assert "scan.folder" in cards[1].text() and cards[1].text().startswith("2. ")
    page.steps.setCurrentRow(0)
    assert page.settings_table.rowCount() > 0  # the inspector shows the selected step
    page.step_buttons[2].click()  # Down: the first step moves under the second
    assert [e["step"] for e in page.auto["steps"]] == ["fits.save_as", "calibration.scan"]
    assert page.steps.currentRow() == 1 and page.steps.count() == 2
    page.step_buttons[0].click()  # Remove
    assert [e["step"] for e in page.auto["steps"]] == ["fits.save_as"] and page.steps.count() == 1


def test_the_astrometry_window_has_stages(window):
    """UI-16.11: Images, Solve, Find, Measure, Report as stages beside the frame and the positions."""
    win = window.open_area("astrometry")
    page = window.astrometry_page
    assert list(win.stage_panels) == ["images", "solve", "find", "measure", "lightcurve", "report"]
    panels = win.stage_panels
    assert panels["images"].isAncestorOf(page.choose_button) and panels["solve"].isAncestorOf(page.solve_button)
    assert panels["find"].isAncestorOf(page.find_info) and panels["measure"].isAncestorOf(page.measure_button)
    assert panels["lightcurve"].isAncestorOf(page.lc_button) and panels["lightcurve"].isAncestorOf(page.lc_save)
    assert panels["report"].isAncestorOf(page.designation) and panels["report"].isAncestorOf(page.export_button)
    assert not any(p.isAncestorOf(page.viewer) or p.isAncestorOf(page.table) for p in panels.values())
    win.close()


def test_settings_files_folder_and_profile_reset(window):
    """UI-13: Files holds the download folder; numeric profile fields have a dot that puts "unknown" back."""
    win = window.show_settings()
    try:
        rows = {r.label.text(): r for _c, r, _n, _w in win.rows}
        folder = rows["Download folder"].control
        folder.changed.emit(["/data/nights"])
        assert window.settings.get("observatory.download_dir") == "/data/nights"
        gain = rows["Gain"]
        gain.control.setValue(1.6)
        assert gain.is_changed() and window.settings.get("profile")["camera"]["gain"] == 1.6
        gain.dot.click()
        assert gain.control.value() == 0 and window.settings.get("profile")["camera"]["gain"] == 0
        assert rows["Observer"].dot is None  # text fields keep no reset
    finally:
        win.close()


def test_start_window_empty_state_all_sessions_card_menu_and_search(window, qtbot, tmp_path):
    """UI-5: with no work the left column is an empty state; more than six pieces of work add "All sessions…"; an
    area card's menu opens its guide chapter; "Find anything" lists areas, files, guide topics and settings."""
    from astrowb.ui import start_search

    page = window.start_page
    page.set_recent([])
    assert page.empty.isVisibleTo(page) and not page.continue_list.isVisibleTo(page)
    assert not page.all_sessions.isVisibleTo(page)
    files = []
    for i in range(8):
        f = tmp_path / f"n{i}.fits"
        f.write_text("x")
        files.append(("photometry", str(f)))
    page.set_recent(files)
    assert not page.empty.isVisibleTo(page) and page.continue_list.count() == 6
    assert page.all_sessions.isVisibleTo(page)
    asked = []
    page.action.connect(asked.append)
    menu = page._card_menu("photometry", page.blocks[0], page.blocks[0].rect().center())
    next(a for a in menu.actions() if a.text() == "Open the guide chapter").trigger()
    menu.close()
    assert asked == ["guide:photometry"]
    window._start_action("guide:photometry")  # the guide opens, filtered to the area
    assert window.guide_page.search.text() == "Photometry"
    lines = [t for t, _a in start_search.commands(window)]
    assert any(t.startswith("Areas › Photometry") for t in lines)
    assert any(t.startswith("Guide › ") for t in lines) and any(t.startswith("Settings › General › ") for t in lines)
    assert any("All settings" in t for t in lines)
    seen = []
    page.search_requested.connect(seen.append)
    page.find.textEdited.emit("pho")
    assert seen == ["pho"] and page.find.text() == ""
    dialog = start_search.open_palette(window, "Areas")
    qtbot.addWidget(dialog)
    assert dialog.list.count() >= 10
    dialog.close()


def test_start_window_strip_has_time_tables_and_tasks(window):
    """UI-5 item 5: the strip shows whether the time tables are up to date, and a tasks chip."""
    assert window.time_chip.text() in ("● Time tables up to date", "● Time tables out of date")
    assert window.task_chip.text() == "" and not window.task_chip.isEnabled()


def test_delete_over_the_period_plot_leaves_out_lassoed_or_hovered_points_undoably(qtbot):
    """UI-12: Delete over the plot removes the lassoed points, else the point under the cursor (one undo step)."""
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t = np.linspace(0, 10, 50)
    page.set_light_curve(t, 1 + 0.01 * np.sin(t), "test")
    name = page._data_name()
    page.plot.points_selected.emit(name, [3, 4, 5])  # a lasso
    QTest.keyClick(page.plot, Qt.Key_Delete)
    assert len(page.time) == 47 and t[3] not in page.time
    page.undo_stack.undo()
    assert len(page.time) == 50
    page.plot.hit = (name, 10, 0.0, 0.0)  # no lasso: the point under the cursor
    QTest.keyClick(page.plot, Qt.Key_Delete)
    assert len(page.time) == 49 and t[10] not in page.time
    page.plot.hit = None
    QTest.keyClick(page.plot, Qt.Key_Delete)  # nothing under the cursor: nothing happens
    assert len(page.time) == 49


def test_the_spectroscopy_window_has_stages_per_job(window):
    """UI-16.3: one rail, each job showing its own stages; a stage of another job brings that job forward; the
    controls stay in the page's buttons."""
    win = window.open_area("spectroscopy")
    page = window.spectro_page
    shown = lambda: [k for k, b in win.rail.buttons.items() if not b.isHidden()]  # noqa: E731
    assert shown() == ["overview", "slit_frames", "slit_extract", "slit_lines"]
    panels = win.stage_panels
    assert panels["slit_frames"].isAncestorOf(page.reduce_tab.science.edit)
    assert panels["slit_extract"].isAncestorOf(page.reduce_tab.extract_button)
    assert panels["slit_lines"].isAncestorOf(page.reduce_tab.solve_button) and panels["slit_lines"].isAncestorOf(
        page.reduce_tab.status
    )
    assert panels["echelle_extract"].isAncestorOf(page.echelle_tab.find_button)
    assert panels["overview"].isAncestorOf(page.profile)
    assert panels["velocity_measure"].isAncestorOf(page.velocity_tab.rv_button)
    win.show_stage("echelle_lines")
    assert page.tabs.currentWidget() is page.echelle_tab and win.current_stage() == "echelle_lines"
    assert shown() == ["overview", "echelle_frames", "echelle_extract", "echelle_lines"]
    page.tabs.setCurrentWidget(page.cube_tab)
    assert shown() == ["overview", "cube"] and win.current_stage() == "cube"
    page.reduce_tab.guide.set_state(2, "done")
    assert win.rail.states["slit_extract"] == "done"
    win.close()


def test_transit_secondary_eclipse_choice_and_its_text(window):
    """PHO-26 eclipse: the box is off by default; the eclipse result says Mid-eclipse with the depth, and the
    details table shows occ."""
    from astrowb.ui.photometry_transit import parameter_rows, result_text

    page = window.photometry_page
    assert not page.transit_eclipse.isChecked()
    out = {"values": {"tc": 2461347.6112, "occ": 0.004}, "errors": {"tc": 5e-4, "occ": 4e-4}, "eclipse": True,
           "derived": {"depth_ppt": 3.98, "depth_mmag": 4.3}, "chi2r": 1.0, "bic": 5.0, "rms_ppt": 0.4,
           "beta": 1.0}  # fmt: skip
    text = result_text(out)
    assert text.startswith("Mid-eclipse") and "depth 3.98 ppt (4.3 mmag)" in text
    assert "occ" in [r[0] for r in parameter_rows(out)]


def test_the_calibration_check_masters_plan_and_review(window, tmp_path):
    """UI-16.2: groups with the frames that stand apart marked and left out, the masters to make, the Plan tab's
    choices (kept for the run), the quality table after a run."""
    rng = np.random.default_rng(2)
    frames = []
    for i in range(4):
        for kind, level in (("bias", 300.0), ("flat", 30000.0 if i < 3 else 62000.0)):
            h = fits.Header({"IMAGETYP": kind.upper(), "EXPTIME": 1.0, "FILTER": "V", "XBINNING": 1, "YBINNING": 1})
            path = tmp_path / f"{kind}{i}.fits"
            fits.PrimaryHDU(rng.normal(level, 3, (40, 40)).astype(np.float32), h).writeto(path)
            frames.append(
                {
                    "path": str(path),
                    "kind": kind,
                    "exptime": 1.0,
                    "filter": "V",
                    "temperature": None,
                    "binning": [1, 1],
                    "shape": [40, 40],
                    "readout": "",
                    "date_obs": None,
                    "object": None,
                }
            )
    light = dict(frames[0], path=str(tmp_path / "l0.fits"), kind="light", exptime=10.0)
    frames.append(light)
    win = window.open_area("calibrate")
    page = window.calibrate_page
    page.show_frames(frames, [])
    assert page.groups_tree.topLevelItemCount() == 3  # bias, flat, light
    assert "bias" in page.masters_text.text()
    page.check_button.click()
    assert list(page.marks) == [str(tmp_path / "flat3.fits")] and page.leave_button.isEnabled()
    assert page.plan_table.table.rowCount() == 1 and "dark" in page.plan_table.table.item(0, 6).text()
    page.plan_table.table.cellWidget(0, 5).setCurrentIndex(page.plan_table.table.cellWidget(0, 5).count() - 1)
    page.plan_table.table.cellWidget(0, 5).activated.emit(page.plan_table.table.cellWidget(0, 5).currentIndex())
    assert page.master_choices == {"V": {"flat": "none"}}
    page.leave_button.click()
    assert len(page.frames) == 8 and "flat3" in page.left_out_text.text()
    page.show_result({"calibrated": [], "masters": [], "quality": {"mbias": {"banding": {"value": 2.0, "ok": False}}}})
    assert page.review_table.table.rowCount() == 1 and "1 in amber" in page.review_status.text()
    win.close()


def test_the_calibration_preview_and_blink(window, tmp_path):
    """UI-16.2: a clicked frame shows its image and histogram; Review blinks a light raw and calibrated."""
    from astropy.io import fits

    from astrowb.ui.calibration_preview import pair_of

    raw, cal = tmp_path / "l0.fits", tmp_path / "out" / "l0.fits"
    cal.parent.mkdir()
    for path, level in ((raw, 500.0), (cal, 5.0)):
        fits.PrimaryHDU(np.random.default_rng(1).normal(level, 3, (30, 30)).astype(np.float32)).writeto(path)
    frame = {"path": str(raw), "kind": "light", "exptime": 10.0, "filter": "V", "temperature": None,
             "binning": [1, 1], "shape": [30, 30], "readout": "", "date_obs": None, "object": None}  # fmt: skip
    assert pair_of([frame], [str(cal)]) == (str(raw), str(cal))
    win = window.open_area("calibrate")
    page = window.calibrate_page
    page.show_frames([frame], [])
    page.groups_tree.setCurrentItem(page.groups_tree.topLevelItem(0).child(0))
    assert page.frame_preview.viewer.data is not None and "median" in page.frame_stats.text()
    page.show_result({"calibrated": [str(cal)], "masters": []})
    ba = page.before_after
    assert ba.pair == (str(raw), str(cal)) and ba.shown == 1
    ba.raw_button.click()
    assert ba.shown == 0 and float(np.median(ba.preview.viewer.data)) > 400
    page.warnings.setPlainText("x")
    assert page.problems_view.toPlainText() == "x"
    win.close()


def test_follow_enabled_survives_its_action_being_deleted(qtbot):
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QPushButton, QWidget

    from astrowb.ui.area_menus import _follow_enabled

    parent = QWidget()
    qtbot.addWidget(parent)
    button, action = QPushButton(parent), QAction(parent)
    _follow_enabled(button, action)
    action.deleteLater()
    qtbot.wait(50)
    button.setEnabled(False)  # the watcher fires on a deleted action: no exception
    button.setEnabled(True)


def test_velocity_table_time_header_follows_the_files_scale(window, tmp_path):
    """A JD, HJD or BJD file is labelled with its own scale; mixed scales show a note."""
    from astrowb.ui import velocity_table

    vel = window.spectro_page.velocity_tab

    def load(name, col):
        path = tmp_path / name
        path.write_text(f"{col},rv\n" + "".join(f"{2450000 + i},{i}\n" for i in range(7)))
        return velocity_table.open_dialog(vel, str(path))

    for name, col, scale in (("a.csv", "jd", "JD"), ("b.csv", "HJD", "HJD"), ("c.csv", "bjd", "BJD_TDB")):
        rows = load(name, col)
        assert {r["time_scale"] for r in rows} == {scale}
        assert vel.table.model.headerData(1, Qt.Horizontal) == scale and vel.time_note.isHidden()
    assert {r["time_scale"] for r in load("d.csv", "time")} == {""}
    assert vel.table.model.headerData(1, Qt.Horizontal) == "Time (as in the files)"
    mixed = load("e.csv", "hjd") + load("f.csv", "bjd")
    vel.show_rvs(mixed)
    assert "BJD_TDB, HJD" in vel.time_note.text() and not vel.time_note.isHidden()


def test_a_running_sequence_is_followed_live_in_photometry(window, fits_file):
    """PHO-19 item 4: the sequence's folder opens in Photometry's live follow; before stars are picked, its first
    frame is shown to click them on."""
    from astrowb.ui.observe_sequence import follow_in_photometry

    obs = window.observe_page
    assert not obs.follow_button.isEnabled()  # nothing running yet
    obs._sequence_dir = str(fits_file.parent / "missing")
    assert follow_in_photometry(obs, window) is False and "folder" in obs.job.text()
    obs.seq_name.setText("NY Vir")
    obs._sequence_dir = str(fits_file.parent)
    assert follow_in_photometry(obs, window) is False  # no stars yet: the first frame is shown
    phot = window.photometry_page
    assert phot.coord.text() == "NY Vir" and phot.images == [str(fits_file)]


def test_planning_marks_the_name_field_when_the_lookup_fails(window):
    window._target_refused("SIMBAD does not know 'betelguese'")
    field = window.plan_page.target_input
    assert field.property("invalid") and "betelguese" in window.plan_page.status.text()
    field.setText("Betelgeuse")
    assert not field.property("invalid")
