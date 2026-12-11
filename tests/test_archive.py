"""TESS / Kepler light curves: pipeline files read with the right time system; the download is mocked."""

import numpy as np
import pytest
from astropy.io import fits
from astropy.table import Table

from astrowb.engine.steps import execute
from astrowb.timeseries import archive


def lc_file(path, ref=(2457000, 0.0), sector=14, n=500, level=1000.0, telescope="TESS", flags=(), cards=(), t0=1683.0):
    t = np.linspace(t0, t0 + 25.0, n)
    flux = level * (1 - 0.01 * (np.abs((t - 1690.0) % 2.5) < 0.1))
    q = np.zeros(n, int)
    q[::50] = 512  # pipeline flags
    for step, bit in flags:
        q[3::step] |= bit
    flux[7] = np.nan
    cols = [
        fits.Column(name=k, format="D", array=v)
        for k, v in (
            ("TIME", t),
            ("PDCSAP_FLUX", flux),
            ("PDCSAP_FLUX_ERR", np.full(n, 0.5)),
            ("SAP_FLUX", 0.9 * flux + np.linspace(0, 5, n)),
            ("SAP_FLUX_ERR", np.full(n, 0.5)),
        )
    ]
    cols.append(fits.Column(name="QUALITY", format="J", array=q))
    hdu = fits.BinTableHDU.from_columns(cols, name="LIGHTCURVE")
    hdu.header["BJDREFI"], hdu.header["BJDREFF"] = ref
    for k, v in cards:
        hdu.header[k] = v
    fits.HDUList([fits.PrimaryHDU(header=fits.Header({"TELESCOP": telescope, "SECTOR": sector})), hdu]).writeto(path)
    return str(path)


def test_read_and_join():
    import tempfile
    from pathlib import Path

    d = Path(tempfile.mkdtemp())
    a = archive.read_mission_lc(lc_file(d / "a.fits", sector=14))
    b = archive.read_mission_lc(lc_file(d / "b.fits", sector=15, level=1300.0))
    assert a["time"][0] == pytest.approx(2457000 + 1683.0) and a["time_scale"] == "BJD_TDB"
    assert len(a["time"]) == 500 - 10 - 1  # flagged and NaN points dropped
    assert np.median(b["rel_flux"]) == pytest.approx(1.0) and a["source"] == "TESS 14"
    j = archive.join([b, a])
    assert np.all(np.diff(j["time"]) >= 0) and j["source"] == "TESS 15, TESS 14"


class FakeObservations:
    def query_criteria(self, **kw):
        assert kw["obs_collection"] == "TESS" and kw["objectname"] == "AI Dra"
        return Table({"obsid": [1]})

    def get_product_list(self, obs):
        return Table({"productSubGroupDescription": ["LC", "TPF", "LC"], "project": ["SPOC", "SPOC", "TESS-SPOC"]})

    def download_products(self, products, download_dir, cache):
        self.folder = download_dir
        return Table({"Local Path": [lc_file(f"{download_dir}/s{i}.fits", sector=i) for i in range(len(products))]})


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def test_mission_step_with_a_mocked_archive(tmp_path, monkeypatch):
    fake = FakeObservations()
    real = archive.download
    monkeypatch.setattr(archive, "download", lambda *a, **k: real(*a, observations=fake, **k))
    folder = str(tmp_path / "archive")  # not there yet: the first download makes it
    out = execute("timeseries.mission_lc", {"target": "AI Dra", "folder": folder}, {}, Ctx())["light_curve"]
    assert len(out["time"]) == 489 and out["source"] == "TESS 0"  # the SPOC light curve; TESS-SPOC only without it


def test_period_page_downloads_through_the_main_window(qtbot, tmp_path, monkeypatch):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    try:
        sent = []
        monkeypatch.setattr(
            win,
            "run_step",
            lambda sid, inputs, params, on_done, on_fail, **kw: sent.append((sid, inputs, params, on_done)),
        )
        page = win.period_page
        page.archive_target.setText("AI Dra")
        page.mission.setCurrentText("Kepler")
        page._fetch()
        sid, inputs, params, on_done = sent[0]
        assert (
            sid == "timeseries.mission_lc" and params == {"mission": "Kepler"} and inputs["folder"].endswith("archive")
        )
        on_done({"light_curve": {"time": list(range(20)), "rel_flux": [1.0] * 20, "source": "Kepler 3"}})
        assert page.source.text() == "20 points from AI Dra (Kepler 3)" and page.search_button.isEnabled()
        page.mission.setCurrentText("ZTF")
        page._fetch()
        assert page.source.text() == "Downloading from IRSA…"  # not MAST; a failure replaces it with the error
    finally:
        win.engine.shutdown()


def test_quality_masks_are_lightkurves():
    """The bits of lightkurve 2.6.0's TessQualityFlags / KeplerQualityFlags; its Kepler docstring gives the sums."""
    assert archive.QUALITY_BITMASKS["Kepler"]["default"] == 1130799
    assert archive.QUALITY_BITMASKS["Kepler"]["hard"] == 1664431
    tess = archive.QUALITY_BITMASKS["TESS"]
    assert tess["default"] == 1 + 2 + 4 + 8 + 16 + 32 + 128 + 512 + 16384 and tess["hard"] == tess["default"] + 7232


def test_quality_choice_flux_column_and_crowding(tmp_path):
    path = lc_file(tmp_path / "a.fits", flags=[(20, 64)], cards=[("CROWDSAP", 0.62), ("FLFRCSAP", 0.91)])
    n_cosmic = len(range(3, 500, 20))
    default = archive.read_mission_lc(path)
    assert len(default["time"]) == 500 - 10 - 1  # a cosmic ray in the aperture (64) is kept by default
    assert len(archive.read_mission_lc(path, quality="hard")["time"]) == 500 - 10 - 1 - n_cosmic
    assert len(archive.read_mission_lc(path, quality="none")["time"]) == 500 - 1
    sap = archive.read_mission_lc(path, flux="SAP")
    assert np.median(sap["rel_flux"]) == pytest.approx(1.0) and sap["rel_flux"] != default["rel_flux"]
    assert default["crowding"] == [{"source": "TESS 14", "crowdsap": 0.62, "flfrcsap": 0.91}]
    assert len(default["warnings"]) == 1 and "0.62" in default["warnings"][0]  # FLFRCSAP 0.91 is fine
    with pytest.raises(ValueError, match="quality mask"):
        archive.read_mission_lc(path, quality="hardest")
    with pytest.raises(ValueError, match="flux column"):
        archive.read_mission_lc(path, flux="KSPSAP")


def test_stitch_equals_lightkurves_rule(tmp_path):
    """lightkurve 2.6.0 LightCurveCollection.stitch(): each curve's normalize() (flux and flux_err divided by
    np.nanmedian of the flux, after the quality mask), then vstack; sorted in time here (the files are given out of
    order). The reference is computed from the arrays written, without the reader."""
    from astropy.io import fits

    specs = [(15, 1300.0, 1710.0, [(9, 2048)]), (14, 1000.0, 1683.0, [(13, 64)]), (16, 800.0, 1737.0, [(7, 16)])]
    paths = [lc_file(tmp_path / f"s{s}.fits", sector=s, level=lv, t0=t0, flags=f) for s, lv, t0, f in specs]
    out = archive.join([archive.read_mission_lc(p) for p in paths])
    ref_t, ref_f, ref_e = [], [], []
    for p in paths:
        d = fits.getdata(p, "LIGHTCURVE")
        keep = (d["QUALITY"] & archive.QUALITY_BITMASKS["TESS"]["default"]) == 0
        med = np.nanmedian(d["PDCSAP_FLUX"][keep])
        ok = keep & np.isfinite(d["PDCSAP_FLUX"])
        ref_t.append(d["TIME"][ok] + 2457000)
        ref_f.append(d["PDCSAP_FLUX"][ok] / med)
        ref_e.append(d["PDCSAP_FLUX_ERR"][ok] / med)
    order = np.argsort(np.concatenate(ref_t))
    for k, ref in (("time", ref_t), ("rel_flux", ref_f), ("rel_flux_err", ref_e)):
        np.testing.assert_allclose(out[k], np.concatenate(ref)[order], rtol=1e-6)
    assert out["source"] == "TESS 15, TESS 14, TESS 16" and [c["source"] for c in out["crowding"]][0] == "TESS 15"


class RecordedMast(FakeObservations):
    """A MAST answer written here: two sectors, SPOC 120 s and 20 s and TESS-SPOC in one, SPOC in the other."""

    def query_criteria(self, **kw):
        return Table({"obs_id": ["a", "b", "c", "d"], "t_exptime": [120.0, 20.0, 600.0, 120.0],
                      "sequence_number": [14, 14, 14, 15]})  # fmt: skip

    def get_product_list(self, obs):
        return Table(
            {
                "obs_id": ["a", "a", "b", "c", "d"],
                "productSubGroupDescription": ["LC", "TPF", "LC", "LC", "LC"],
                "project": ["SPOC", "SPOC", "SPOC", "TESS-SPOC", "SPOC"],
                "productFilename": ["a_lc.fits", "a_tp.fits", "b_fast-lc.fits", "c_lc.fits", "d_lc.fits"],
            }
        )

    def download_products(self, products, download_dir, cache):
        self.asked = list(products["obs_id"])
        return super().download_products(products, download_dir, cache)


def test_product_table_and_a_chosen_product_per_sector(tmp_path):
    mast = RecordedMast()
    rows = archive.product_table("AI Dra", "TESS", mast)
    assert [(r["sector"], r["author"], r["exptime"], r["file"]) for r in rows] == [
        (14, "SPOC", 20.0, "b_fast-lc.fits"),
        (14, "SPOC", 120.0, "a_lc.fits"),
        (14, "TESS-SPOC", 600.0, "c_lc.fits"),
        (15, "SPOC", 120.0, "d_lc.fits"),
    ]
    paths = archive.download("AI Dra", "TESS", tmp_path, observations=mast, chosen=["b", "d"])
    assert mast.asked == ["b", "d"] and len(paths) == 2


def test_products_dialog_ticks_one_per_sector(qtbot):
    from PySide6.QtCore import Qt

    from astrowb.ui.mission_products import ProductsDialog, crowding_text

    rows = archive.product_table("AI Dra", "TESS", RecordedMast())
    d = ProductsDialog(rows)
    qtbot.addWidget(d)
    assert d.params() == {"flux": "PDCSAP", "quality": "default", "products": ["b", "d"]}  # SPOC first
    d.table.item(2, 0).setCheckState(Qt.Checked)  # TESS-SPOC of sector 14 replaces the SPOC one
    d.quality.setCurrentIndex(1)
    assert d.params() == {"flux": "PDCSAP", "quality": "hard", "products": ["c", "d"]}
    assert "TESS 14 0.62 / 0.91" in crowding_text([{"source": "TESS 14", "crowdsap": 0.62, "flfrcsap": 0.91}])
    assert crowding_text([{"source": "Kepler 3", "crowdsap": None, "flfrcsap": None}]) == ""


def test_quality_bits_stay_with_the_points_and_the_filter_removes_the_flagged(tmp_path):
    paths = [
        lc_file(tmp_path / f"s{s}.fits", sector=s, t0=t0, flags=[(20, 64)]) for s, t0 in ((15, 1710.0), (14, 1683.0))
    ]
    out = archive.join([archive.read_mission_lc(p, quality="none") for p in paths])
    q = np.asarray(out["quality"])
    assert out["quality_flags"] == "TESS" and len(q) == len(out["time"]) == 2 * 499
    assert np.array_equal(archive.flagged(q, "TESS", "default"), (q & 512) != 0)  # 64 is not in the default mask
    assert np.array_equal(archive.flagged(q, "TESS", "hard"), q != 0)
    assert archive.flagged(q, "TESS", "any").sum() == 2 * (10 + len(range(3, 500, 20)))
