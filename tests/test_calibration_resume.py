"""CAL-14: an interrupted calibration run resumed writes only the missing frames."""

import numpy as np
from astropy.io import fits

from astrowb.calibration import planes_out
from astrowb.engine.steps import execute


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _night(tmp_path):
    rng = np.random.default_rng(1)
    raw = tmp_path / "raw"
    raw.mkdir()
    shape = (30, 40)
    for i in range(3):
        for kind, level, extra in (("BIAS", 300, {}), ("DARK", 320, {"EXPTIME": 5.0}), ("FLAT", 20000, {})):
            h = fits.Header({"IMAGETYP": kind, "EXPTIME": 1.0} | extra)
            data = (level + rng.normal(0, 3, shape)).astype(np.float32)
            fits.PrimaryHDU(data, h).writeto(raw / f"{kind.lower()}{i}.fits")
    for i in range(4):
        h = fits.Header({"IMAGETYP": "LIGHT", "EXPTIME": 5.0, "OBJECT": "T", "DATE-OBS": f"2026-12-10T02:0{i}:00"})
        fits.PrimaryHDU((900 + rng.normal(0, 10, shape)).astype(np.float32), h).writeto(raw / f"l{i}.fits")
    scan = execute("calibration.scan", {"folder": str(raw)}, {}, Ctx())
    return {"frames": scan["frames"], "output_dir": str(tmp_path / "cal")}


def _counted(monkeypatch):
    written = []
    save = planes_out.save

    def counting(path, *a, **k):
        written.append(str(path))
        return save(path, *a, **k)

    monkeypatch.setattr(planes_out, "save", counting)
    return written


def _data(path):
    with fits.open(path, memmap=False) as hdul:  # a memory map keeps the file open: Windows refused the unlink
        return [np.array(h.data) for h in hdul if h.data is not None]


def test_resume_writes_only_the_missing_lights(tmp_path, monkeypatch):
    inputs = _night(tmp_path)
    full = execute("calibration.run", inputs, {}, Ctx())
    assert len(full["calibrated"]) == 4 and len(full["masters"]) == 3 and full["kept"] == []
    before = {p: _data(p) for p in full["calibrated"]}
    masters = {p: (tmp_path / p).stat().st_mtime_ns for p in full["masters"]}
    gone = full["calibrated"][1:3]
    for p in gone:
        (tmp_path / p).unlink()
    written = _counted(monkeypatch)
    out = execute("calibration.run", inputs, {"resume": True}, Ctx())
    assert written == gone
    assert sorted(out["kept"]) == sorted(set(full["calibrated"]) - set(gone))
    assert out["calibrated"] == full["calibrated"]
    for p in full["calibrated"]:
        assert all(np.array_equal(a, b, equal_nan=True) for a, b in zip(_data(p), before[p], strict=True))
    assert {p: (tmp_path / p).stat().st_mtime_ns for p in full["masters"]} == masters  # same hash: kept too

    written.clear()  # the flat off: other parameters, another hash, nothing kept
    out = execute("calibration.run", inputs, {"resume": True, "divide_flat": False}, Ctx())
    assert out["kept"] == [] and sorted(written) == sorted(full["calibrated"])


def test_a_cut_file_is_written_again(tmp_path, monkeypatch):
    inputs = _night(tmp_path)
    full = execute("calibration.run", inputs, {}, Ctx())
    cut = full["calibrated"][0]
    data = open(cut, "rb").read()
    open(cut, "wb").write(data[: len(data) - 2880])
    open(full["calibrated"][1] + ".part", "wb").write(b"half")  # an interrupted write beside a finished file
    written = _counted(monkeypatch)
    out = execute("calibration.run", inputs, {"resume": True}, Ctx())
    assert sorted(written) == sorted(full["calibrated"][:2])
    assert sorted(out["kept"]) == sorted(full["calibrated"][2:])
    assert open(cut, "rb").read() != data[: len(data) - 2880]


def test_the_hash_ignores_resume():
    from astrowb.calibration.resume import hashed

    assert hashed({"resume": True, "sigma": 3.0}) == {"sigma": 3.0}
