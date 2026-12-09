"""PHO-48: a light curve written and read back is the same dict; Astropy reads it with units and the aliases."""

import numpy as np
import pytest
from astropy.table import Table

from astrowb.photometry import lcfile


def measured(n=12):
    rng = np.random.default_rng(0)
    return {
        "file": [f"f{i:02d}.fits" for i in range(n)], "time": (2459800.5 + np.arange(n) / 1440).tolist(),
        "time_scale": "BJD_TDB", "rel_flux": rng.normal(1, 0.002, n).tolist(),
        "rel_flux_err": [0.002] * n, "comp_flux": rng.normal(1e5, 300, (n, 3)).tolist(),
        "xy": rng.normal(100, 1, (n, 4, 2)).tolist(), "peak": rng.normal(2e4, 10, (n, 4)).tolist(),
        "radii": [[4.0, 10.0, 16.0]] * n, "hjd_utc": None, "saturation": 65535.0, "fwhm": [3.1] * (n - 1) + [None],
        "lost": {"f99.fits": ["target"]}, "partial": {}, "fixed": [], "coord": "02:04:10 +46:41:16",
    }  # fmt: skip


def test_round_trip(tmp_path):
    lc = measured()
    p = lcfile.write(lc, tmp_path / "n.lc.ecsv", provenance={"step": "photometry.light_curve"})
    back = lcfile.read(p)
    assert back.keys() == lc.keys()
    for k, v in lc.items():
        assert back[k] == v, k
    t = Table.read(p)
    assert str(t["time"].unit) == "d" and np.allclose(t["flux"], lc["rel_flux"]) and t["xy"].shape == (12, 4, 2)
    assert t.meta["provenance"]["step"] == "photometry.light_curve"
    t.meta["version"] = 99
    t.write(tmp_path / "old.lc.ecsv", format="ascii.ecsv")
    with pytest.raises(ValueError, match="not a light-curve file"):
        lcfile.read(tmp_path / "old.lc.ecsv")


def test_var_plane_record_round_trips(tmp_path):
    lc = measured() | {"var_plane": [i % 3 == 0 for i in range(12)]}
    back = lcfile.read(lcfile.write(lc, tmp_path / "v.lc.ecsv"))
    assert back["var_plane"] == lc["var_plane"] and Table.read(tmp_path / "v.lc.ecsv")["var_plane"].description


def test_save_all_writes_the_whole_night(tmp_path):
    """PHO-27 item 5: one folder with the light curve, the measurements table, the star list, the fit and the plot."""
    import csv
    import json

    from matplotlib.figure import Figure

    from astrowb.photometry.reports.save_all import save_all

    lc = measured() | {"target_flux": [5e4] * 12, "target_flux_err": [200.0] * 12}
    fig = Figure()
    fig.add_subplot().plot(lc["time"], lc["rel_flux"])
    fit = {"values": {"tc": 2459800.51}, "errors": {"tc": np.float64(3e-4)},
           "derived": {"depth_ppt": 20.0, "t14_h": 2.1}, "beta": 1.1, "chi2r": 1.1, "model": [1]}  # fmt: skip
    stars = {"target": (100, 100), "comps": [(50, 60), (150, 40), (30, 170)], "radii": (4, 10, 16)}
    files = save_all(tmp_path / "night", lc, stars, fit, fig)
    aavso = save_all(tmp_path / "aavso", lc, aavso={"OBSCODE": "XYZ", "STAR_NAME": "Qatar-1", "FILTER": "R"})
    from astrowb.photometry.reports import aavso_exoplanet

    text = (tmp_path / "aavso" / "AAVSO_exoplanet.txt").read_text(encoding="utf-8")
    assert "AAVSO_exoplanet.txt" in {p.name for p in aavso} and aavso_exoplanet.validate(text) == []
    assert "AAVSO_exoplanet.txt" not in {p.name for p in save_all(tmp_path / "x", lc, aavso={"STAR_NAME": "Q"})}
    row = {"disposition": "Cleared", "gmag": 13.1, "separation": 41.0, "dmag": 3.2, "required_ppt": 95.0,
           "rms_ppt": 9.0, "ratio": 10.6, "x": 60.0, "y": 30.0}  # fmt: skip
    yy, xx = np.mgrid[:200, :220]
    image = 100 + 5e3 * np.exp(-((xx - 100) ** 2 + (yy - 100) ** 2) / 8)
    star_list = stars | {"scale": 1.2}
    assert "field.png" in {p.name for p in save_all(tmp_path / "neb", lc, star_list, neb=[row], image=image)}
    assert (tmp_path / "neb" / "field.png").read_bytes()[:4] == b"\x89PNG"
    assert (tmp_path / "neb" / "seeing_profile.png").is_file()
    lines = (tmp_path / "neb" / "NEB" / "NEB_check.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("disposition,gmag") and lines[1].startswith("Cleared,13.1,41.0")
    names = sorted(p.name for p in files)
    assert names == ["ExoClock.txt", "ExoClock_form.txt", "light_curve.lc.ecsv", "light_curve.pdf", "light_curve.png",
                     "measurements.csv", "methods.txt", "notes.txt", "references.bib", "stars.json", "summary.pdf",
                     "transit_fit.json"]  # fmt: skip
    assert (tmp_path / "night" / "summary.pdf").read_bytes().startswith(b"%PDF")
    text = (tmp_path / "night" / "methods.txt").read_text(encoding="utf-8")
    assert "12 frames" in text and "aperture of 4.0 px" in text and "3 comparison stars" in text
    assert "Eastman et al. (2010)" in text and "2459800.51000 ± 0.00030 BJD_TDB" in text
    assert (tmp_path / "night" / "references.bib").read_text(encoding="utf-8").count("@ARTICLE") == 3
    assert lcfile.read(tmp_path / "night" / "light_curve.lc.ecsv")["rel_flux"] == lc["rel_flux"]
    rows = list(csv.reader(open(tmp_path / "night" / "measurements.csv", encoding="utf-8")))
    assert len(rows) == 13 and "rel_flux_T1" in rows[0]
    back = json.loads((tmp_path / "night" / "transit_fit.json").read_text(encoding="utf-8"))
    assert back["errors"]["tc"] == 3e-4 and "model" not in back


def _night(t0, seed):
    rng = np.random.default_rng(seed)
    n = 30
    comp = rng.normal([2e5, 1.5e5, 1e5], 300, (n, 3))
    target = rng.normal(8e4, 250, n)
    return {"time": (t0 + np.arange(n) / 720).tolist(), "time_scale": "BJD_TDB", "target_flux": target.tolist(),
            "target_flux_err": rng.uniform(200, 300, n).tolist(), "comp_flux": comp.tolist(),
            "comp_flux_err": rng.uniform(300, 600, (n, 3)).tolist(), "rel_flux": (target / comp.sum(1)).tolist(),
            "rel_flux_err": [0.003] * n, "file": [f"n{seed}_{i}.fits" for i in range(n)]}  # fmt: skip


def test_files_read_back_everywhere(tmp_path):
    """PHO-48's acceptance: measure → save → read → join nights is the in-memory join, every star's own errors kept
    (the CSV shared them); Light curves, Models and Exoplanets read the file too."""
    from astrowb.models.data import read_light_curve
    from astrowb.photometry.nights import join_nights, read_export

    a, b = _night(2459800.6, 1), _night(2459801.6, 2)
    paths = [lcfile.write(lc, tmp_path / f"{k}.lc.ecsv") for k, lc in enumerate((a, b))]
    joined, again = join_nights([a, b]), join_nights([read_export(p) for p in paths])
    for k in ("time", "rel_flux", "rel_flux_err", "night_offsets", "comp_flux_err"):
        assert np.allclose(np.asarray(again[k], float), np.asarray(joined[k], float), rtol=0, atol=0), k
    t, f, e, info = read_light_curve(paths[0])
    med = np.median(a["rel_flux"])
    assert np.allclose(t, a["time"]) and np.allclose(f, np.asarray(a["rel_flux"]) / med)
    assert np.allclose(e, 0.003 / med) and info["value_column"] == "rel_flux"
    from astrowb.ui.exoplanets_page import read_light_curve as exo_read  # the Exoplanets window's Open

    assert exo_read(str(paths[0]))["rel_flux"] == a["rel_flux"]


def test_light_curves_window_opens_the_file(qtbot, tmp_path):
    from astrowb.ui.period_page import PeriodPage

    a = _night(2459800.6, 1)
    path = lcfile.write(a, tmp_path / "a.lc.ecsv")
    page = PeriodPage()
    qtbot.addWidget(page)
    page._load(str(path))
    assert np.allclose(page.time, a["time"]) and np.allclose(page.err, 0.003)


def test_tfop_notes_say_the_night():
    from astrowb.photometry.reports.tfop import notes

    lc = measured()
    fit = {"values": {"tc": 2459800.51, "k": 0.15, "airmass": 0.01}, "errors": {"tc": 3e-4},
           "derived": {"depth_ppt": 21.9, "t14_h": 1.64}}  # fmt: skip
    neb = [{"disposition": "Cleared"}, {"disposition": "Not cleared"}]
    text = notes(lc | {"radii": [[4.0, 10.0, 16.0]] * 12}, fit, scale=0.57, predicted_tc=2459800.51 - 2 / 1440, neb=neb)
    assert "Aperture radius 4.0 px (2.3″)" in text and "Pixel scale 0.570″/px" in text
    assert "Detrending: airmass" in text and "Depth 21.90 ppt" in text and "T14 1.64 h" in text
    assert "+2.0 ± 0.4 min (on time)" in text and "1 of 2 neighbours" in text


def test_oc_page_times_the_minima_of_a_light_curve_file(qtbot, tmp_path):
    import numpy as np

    from astrowb.photometry import lcfile
    from astrowb.ui.oc_page import OCPage

    t0, period = 2460000.0, 0.8
    t = np.arange(t0 - 0.2, t0 + 1.0, 0.002)
    shift = 0.0004  # the true minima are a little late: O-C > 0
    flux = np.ones_like(t)
    for c in (t0, t0 + period):
        flux -= 0.3 * np.exp(-0.5 * ((t - c - shift) / 0.04) ** 2)
    flux += np.random.default_rng(3).normal(0, 0.001, len(t))
    path = str(tmp_path / "night.lc.ecsv")
    lcfile.write({"time": t.tolist(), "rel_flux": flux.tolist(), "rel_flux_err": [0.001] * len(t)}, path)
    page = OCPage()
    qtbot.addWidget(page)
    page._load(path)
    assert "reference T0" in page.result.text() and page.text.toPlainText() == ""
    page.t0.setText(str(t0))
    page.period.setText(str(period))
    page._load(path)
    from astrowb.timeseries.ephemeris import parse_minima

    found = parse_minima(page.text.toPlainText())
    assert len(found) == 2 and all(m.source == "night.lc.ecsv" for m in found)
    for m, c in zip(found, (t0, t0 + period), strict=True):
        assert abs(m.time - c - shift) < 3 * m.error


def test_recipe_reads_a_light_curve_file_and_finds_its_period(tmp_path):
    import io
    import json

    from astrowb import cli

    t = np.arange(0, 10, 0.01)
    flux = 1 + 0.05 * np.sin(2 * np.pi * t / 1.7) + np.random.default_rng(1).normal(0, 0.002, len(t))
    lc = {"time": (2460000 + t).tolist(), "time_scale": "BJD_TDB", "rel_flux": flux.tolist(),
          "rel_flux_err": [0.002] * len(t), "fwhm": [3.0] * len(t)}  # fmt: skip
    path = lcfile.write(lc, tmp_path / "n.lc.ecsv")
    from astrowb.engine import steps

    out = steps.get("timeseries.read_light_curve").func({"lc_file": str(path)}, {}, None)["light_curve"]
    assert out == lcfile.read(path) and np.allclose(out["rel_flux"], lc["rel_flux"], rtol=1e-12)
    assert out["time_scale"] == "BJD_TDB" and out["time"] == lc["time"]
    auto = {"name": "lc", "steps": [
        {"step": "timeseries.read_light_curve"},
        {"step": "timeseries.period", "inputs": {"time": "light_curve.time", "flux": "light_curve.rel_flux"},
         "params": {"p_min": 0.5, "p_max": 5}}]}  # fmt: skip
    recipe = tmp_path / "r.json"
    recipe.write_text(json.dumps(auto))
    o, e = io.StringIO(), io.StringIO()
    code = cli.main(["recipe", str(recipe), "--set", f"lc_file={path}", "--json", "--quiet"], o, e)
    assert code == 0, e.getvalue()
    assert abs(json.loads(o.getvalue())["best"] - 1.7) < 0.02
    for bad in (tmp_path / "none.lc.ecsv", recipe):
        with pytest.raises(ValueError, match="light-curve file"):
            steps.get("timeseries.read_light_curve").func({"lc_file": str(bad)}, {}, None)


def test_the_read_step_takes_the_photometry_csv_export_too(tmp_path):
    """PHO-48: the CSV the Photometry window exports is read by the same step (relative errors only, as written)."""
    from astrowb.engine import steps

    path = tmp_path / "night.csv"
    path.write_text(
        "BJD_TDB,target_flux,comp1_flux,rel_flux,rel_flux_err\n"
        "2460000.1,1000,2000,0.5,0.005\n2460000.2,1100,2000,0.55,0.0055\n"
    )
    out = steps.get("timeseries.read_light_curve").func({"lc_file": str(path)}, {}, None)["light_curve"]
    assert out["time"] == [2460000.1, 2460000.2] and out["time_scale"] == "BJD_TDB"
    assert out["rel_flux"] == [0.5, 0.55] and out["rel_flux_err"] == [0.005, 0.0055]
