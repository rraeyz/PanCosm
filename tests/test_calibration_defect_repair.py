"""CAL-8: the run's choice of bad-pixel repair (neighbours as before, along the rows, or flag only) and the DQ plane
that records flagged and repaired pixels apart."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb.calibration import masters
from astrowb.core import planes
from astrowb.engine.steps import execute

NY, NX, BIAS, RN, SKY, T = 40, 50, 300.0, 3.0, 400.0, 60.0
HOT = [(5, 7), (20, 33), (31, 12)]
COLUMN = 25


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _save(path, data, **cards):
    h = fits.Header({"FILTER": "V", "EGAIN": 2.0, "RDNOISE": RN * 2.0} | cards)
    fits.PrimaryHDU(np.asarray(data, np.float32), h).writeto(path)


@pytest.fixture(scope="module")
def night(tmp_path_factory):
    folder = tmp_path_factory.mktemp("defects")
    rng = np.random.default_rng(3)
    rate = np.full((NY, NX), 0.02)
    rate[tuple(np.array(HOT).T)] = 50.0
    rate[:, COLUMN] = 20.0  # a hot column
    for i in range(7):
        _save(folder / f"b{i}.fits", BIAS + rng.normal(0, RN, (NY, NX)), IMAGETYP="BIAS", EXPTIME=0.0)
    for i in range(7):
        _save(folder / f"d{i}.fits", BIAS + rate * T + rng.normal(0, RN, (NY, NX)), IMAGETYP="DARK", EXPTIME=T)
    _save(folder / "l0.fits", BIAS + rate * T + SKY + rng.normal(0, RN, (NY, NX)), IMAGETYP="LIGHT", EXPTIME=T)
    return folder


def _run(night, out, **params):
    frames = execute("calibration.scan", {"folder": str(night)}, {}, Ctx())["frames"]
    execute("calibration.run", {"frames": frames, "output_dir": str(out)}, params, Ctx())
    fr = planes.read(out / "l0.fits")
    return np.asarray(fr.sci, np.float32), fr.dq, fits.getheader(out / "l0.fits")


def _mask():
    mask = np.zeros((NY, NX), bool)
    mask[tuple(np.array(HOT).T)] = True
    mask[:, COLUMN] = True
    return mask


def test_flag_only_neighbours_and_rows(night, tmp_path):
    plain, _, _ = _run(night, tmp_path / "plain")
    flagged, dq_none, h_none = _run(night, tmp_path / "none", fix_defects=True, defect_repair="none")
    mended, dq_nb, h_nb = _run(night, tmp_path / "nb", fix_defects=True)  # default: neighbours
    rows, _, _ = _run(night, tmp_path / "rows", fix_defects=True, defect_repair="rows")
    bad = fits.getdata(tmp_path / "nb" / "masters" / "defects_00.fits") > 0
    assert (bad == _mask()).all()  # the hot pixels and the column, nothing else
    # none: the data of the run without repair, the pixels BAD and not REPAIRED
    np.testing.assert_array_equal(flagged, plain)
    assert (dq_none[bad] & planes.BAD).all() and not (dq_none[bad] & planes.REPAIRED).any()
    assert "flagged, not repaired" in h_none.comments["CALDEF"]
    # neighbours: exactly today's repair (masters.repair after the calibration), REPAIRED and not BAD
    np.testing.assert_array_equal(mended, masters.repair(plain, bad))
    assert (dq_nb[bad] & planes.REPAIRED).all() and not (dq_nb[bad] & planes.BAD).any()
    assert h_nb.comments["CALDEF"].endswith("pixels repaired")
    # rows: the column interpolated along each row, within the noise of the sky
    assert np.abs(rows[:, COLUMN] - SKY).max() < 6 * RN
    assert not np.array_equal(rows, mended) and np.array_equal(rows[~bad], plain[~bad])


def test_page_passes_the_choice(qtbot, tmp_path):
    from astrowb.ui.calibrate_page import CalibratePage

    page = CalibratePage()
    qtbot.addWidget(page)
    page.output.setText(str(tmp_path))
    assert not page.defect_repair.isEnabled()
    page.fix_defects.setChecked(True)
    assert page.defect_repair.isEnabled()
    page.defect_repair.setCurrentIndex(page.defect_repair.findData("none"))
    page.frames = []
    with qtbot.waitSignal(page.run_requested) as sig:
        page._run()
    assert sig.args[-1]["fix_defects"] and sig.args[-1]["defect_repair"] == "none"
