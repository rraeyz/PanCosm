"""CAL-23: 48 frames with the wrong OBJECT and no coordinates get the right OBJECT, RA / Dec and BJD_TDB (equal to
timing's within 1 ms) in copies; the originals untouched."""

import numpy as np
import pytest
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.io import fits

from astrowb import timing
from astrowb.calibration import headers

TARGET = {"name": "NY Vir", "ra": 204.70, "dec": -2.03}
SITE = {"lat": 36.8242, "lon": 30.3356, "height": 2500.0}


def night(tmp_path, n=48):
    paths = []
    for i in range(n):
        h = fits.Header({"OBJECT": "NSVS07826147", "DATE-OBS": f"2026-05-14T20:{i:02d}:00", "EXPTIME": 30.0})
        p = tmp_path / "raw" / f"f{i:02d}.fits"
        p.parent.mkdir(exist_ok=True)
        fits.PrimaryHDU(np.zeros((4, 4), np.float32), h).writeto(p)
        paths.append(str(p))
    return paths


def test_the_wrong_object_fixed_and_bjd_written_in_copies(tmp_path):
    paths = night(tmp_path)
    rules = {"set": {"OBJECT": "NY Vir", "OBJCTRA": "13 38 48.0", "OBJCTDEC": "-02 01 48"}, "target": TARGET,
             "site": SITE, "computed": ["DATE-AVG", "JD_UTC", "BJD_TDB", "AIRMASS"]}  # fmt: skip
    rows = headers.preview(paths[:2], rules)
    assert {"file": "f00.fits", "key": "OBJECT", "old": "NSVS07826147", "new": "NY Vir"} in rows
    out = headers.apply(paths, rules, tmp_path / "fixed")
    assert len(out) == 48 and fits.getheader(paths[0])["OBJECT"] == "NSVS07826147"  # originals untouched
    h = fits.getheader(out[10])
    assert h["OBJECT"] == "NY Vir" and h["DATE-AVG"].startswith("2026-05-14T20:10:15")
    where = EarthLocation.from_geodetic(SITE["lon"], SITE["lat"], SITE["height"])
    truth = timing.bjd_tdb(timing.mid_time(h), SkyCoord(204.70, -2.03, unit="deg"), where).jd
    assert abs(h["BJD_TDB"] - truth) * 86400 < 1e-3 and 1.0 < h["AIRMASS"] < 3.0
    assert any("keywords edited" in str(c) for c in h["HISTORY"])


def test_rename_delete_and_the_clock_and_the_guard(tmp_path):
    paths = night(tmp_path, 2)
    rules = {"rename": {"OBJECT": "OLDOBJ"}, "delete": ["EXPTIME"], "computed": ["JD_UTC"], "clock_offset_s": 2.0}
    with pytest.raises(ValueError):
        headers.apply(paths, rules)  # neither a folder nor in place: nothing written
    out = headers.apply(paths, {"computed": ["JD_UTC"], "clock_offset_s": 2.0}, tmp_path / "a")
    base = fits.getheader(out[0])["JD_UTC"]
    out = headers.apply(paths, rules, tmp_path / "b")
    h = fits.getheader(out[0])
    assert h["OLDOBJ"] == "NSVS07826147" and "OBJECT" not in h and "EXPTIME" not in h
    assert base == pytest.approx(timing.mid_time(fits.getheader(paths[0])).utc.jd + 2 / 86400, abs=1e-7)
    headers.apply(paths[:1], {"set": {"OBSERVER": "IA"}}, in_place=True)
    assert fits.getheader(paths[0])["OBSERVER"] == "IA"


def test_the_dialog_previews_and_writes_copies(tmp_path, qapp):
    from astrowb.ui.headers_dialog import HeadersDialog

    paths = night(tmp_path, 3)
    d = HeadersDialog()
    d.choose(paths)
    d.object.setText("NY Vir")
    d.ra.setText("13:38:48.1")
    d.dec.setText("-02:01:49")
    rows = d.preview()
    assert any(r["key"] == "OBJECT" and r["new"] == "NY Vir" for r in rows) and d.table.model.rowCount() == len(rows)
    out = d.write(out_dir=tmp_path / "copies")
    h = fits.getheader(out[0])
    assert h["OBJECT"] == "NY Vir" and h["RA"] == pytest.approx(204.70042, abs=1e-4) and "BJD_TDB" in h
    assert d.write(in_place=True, confirmed=True) and fits.getheader(paths[0])["OBJECT"] == "NY Vir"


def test_the_choose_button_does_not_pass_its_checked_flag_as_paths(qapp, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from astrowb.ui.headers_dialog import HeadersDialog

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([], "")))
    d = HeadersDialog()
    next(b for b in d.findChildren(type(d.copies_button)) if b.text().startswith("Choose")).click()
    assert d.paths == []


@pytest.mark.parametrize("stamp, shift", [("end", -30.0), ("middle", -15.0)])
def test_the_time_stamp_shifts_the_mid_time_by_the_right_amount(tmp_path, stamp, shift):
    h = fits.getheader(night(tmp_path, 1)[0])
    rules = {"target": TARGET, "site": SITE, "computed": ["DATE-AVG", "BJD_TDB"]}
    start, other = headers.new_values(h, rules), headers.new_values(h, rules | {"time_stamp": stamp})
    # the barycentric correction itself drifts by up to ~1e-4 s per second: a few ms over 30 s
    assert (other["BJD_TDB"] - start["BJD_TDB"]) * 86400 == pytest.approx(shift, abs=5e-3)
    assert other["DATE-AVG"] == {"end": "2026-05-14T19:59:45.000", "middle": "2026-05-14T20:00:00.000"}[stamp]
    assert "DATE-OBS" not in other  # not rewritten unless asked


def test_correcting_date_obs_writes_the_start_and_a_history_line(tmp_path):
    paths = night(tmp_path, 1)
    rules = {"time_stamp": "end", "correct_date_obs": True}
    assert headers.new_values(fits.getheader(paths[0]), {"correct_date_obs": True}) == {}  # "start": nothing to fix
    h = fits.getheader(headers.apply(paths, rules, tmp_path / "fixed")[0])
    assert h["DATE-OBS"] == "2026-05-14T19:59:30.000"
    assert any("DATE-OBS was 2026-05-14T20:00:00 (the exposure's end)" in str(c) for c in h["HISTORY"])


def _wait(qapp, d, before):
    import time

    for _ in range(200):
        qapp.processEvents()
        if d.note.text() != before:
            return
        time.sleep(0.01)


def test_the_resolve_button_fills_the_position_and_says_failures(qapp, monkeypatch):
    from astropy.table import Table

    from astrowb.services import simbad
    from astrowb.ui.headers_dialog import HeadersDialog

    monkeypatch.setattr(simbad, "object_table", lambda name: Table({"ra": [204.70], "dec": [-2.03]}))
    d = HeadersDialog()
    d.object.setText("NY Vir")
    d.resolve()
    _wait(qapp, d, d.note.text())
    assert float(d.ra.text()) == pytest.approx(204.70) and float(d.dec.text()) == pytest.approx(-2.03)
    assert "SIMBAD" in d.note.text()

    def offline(name):
        raise ConnectionError("no network")

    monkeypatch.setattr(simbad, "object_table", offline)
    d.object.setText("V0 Nowhere")
    d.resolve()
    _wait(qapp, d, d.note.text())
    assert "cannot reach SIMBAD" in d.note.text()


def test_a_corrected_date_obs_is_not_shifted_a_second_time():
    from astropy.io import fits

    from astrowb.calibration.headers import new_values

    h = fits.Header({"DATE-OBS": "2026-03-01T22:00:00", "EXPTIME": 60.0})
    rules = {"time_stamp": "end", "correct_date_obs": True}
    first = new_values(h, rules)
    h["DATE-OBS"], h["HISTORY"] = first["DATE-OBS"], first["HISTORY"]
    assert "DATE-OBS" not in new_values(h, rules)
