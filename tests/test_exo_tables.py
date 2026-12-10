"""EXO-12: the parameter table as ECSV and Exoplanets → Tables for a paper… writing both tables into a folder."""

import numpy as np
import pytest
from astropy.table import Table

from astrowb.exoplanets import report
from astrowb.occult.model import transit
from astrowb.photometry import lcfile, transitfit
from astrowb.settings import Settings

P, TC, K, A, B = 1.42, 2459500.6123, 0.145, 6.3, 0.5
NAMES = ("parameters", "priors")
FILES = sorted(
    [f"{s}{e}" for s in NAMES for e in (".tex", "_aastex.tex", ".md", ".ecsv")] + ["methods.tex", "methods.txt"]
)


def light_curve():
    rng = np.random.default_rng(3)
    t = np.linspace(TC - 0.12, TC + 0.12, 265)
    airmass = 1.2 + 0.5 * (t - t[0])
    f = transit(t - TC, P, 0.0, K, A, np.degrees(np.arccos(B / A)), "quadratic", (0.4, 0.2)) * (1 + 0.01 * airmass)
    return t, f + rng.normal(0, 0.0015, t.size), airmass


def synthetic_fit(mcmc=None):
    t, f, airmass = light_curve()
    out = transitfit.fit(t, f, np.full(t.size, 0.0015), P, {"tc": TC, "k": 0.14, "a_rs": A, "b": B},
                         detrend={"airmass": airmass})  # fmt: skip
    if mcmc:
        out["mcmc"] = {"params": mcmc}
    return out


def test_fit_rows_group_and_take_the_posterior_when_there_is_one():
    out = synthetic_fit()
    rows = report.fit_rows(out)
    assert [r[0] for r in rows] == ["Transit"] * 5 + ["Detrending"]
    assert rows[1][1:3] == report.symbol("k") and rows[5][1] == report.symbol("airmass")[0]
    e = out["errors"]["k"]
    assert rows[1][3] == (out["values"]["k"], e, e)
    rows = report.fit_rows(synthetic_fit({"k": (0.15, 0.002, 0.003)}))
    assert rows[1][3] == (0.15, 0.002, 0.003)


def test_the_parameter_table_reads_back_from_ecsv():
    rows = [("Transit", *report.symbol("k"), (0.145, 0.002, 0.003)),
            ("Detrending", *report.symbol("airmass"), (0.01, 0.001, 0.001))]  # fmt: skip
    t = Table.read(report.ecsv(rows), format="ascii.ecsv")
    assert t.colnames == ["group", "symbol", "description", "median", "minus", "plus"]
    assert list(t["group"]) == ["Transit", "Detrending"] and list(t["symbol"]) == [r[1] for r in rows]
    assert list(t["median"]) == [0.145, 0.01] and list(t["plus"]) == [0.003, 0.001]


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_tables_for_a_paper_are_saved_from_the_window(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    t, f, _ = light_curve()
    path = tmp_path / "night.lc.ecsv"
    lcfile.write({"time": t.tolist(), "rel_flux": f.tolist(), "rel_flux_err": [0.0015] * t.size}, path)
    win = window.open_area("exoplanets")
    page = window.exoplanets_page
    action = next(a for m in win.findChildren(type(win.file_menu)) for a in m.actions()
                  if a.text() == "Tables for a paper…")  # fmt: skip
    page.add_files([str(path)])
    assert not page.tables_button.isEnabled() and not action.isEnabled()
    page.show_fit(synthetic_fit())
    assert action.isEnabled()
    folder = tmp_path / "tables"
    folder.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(folder))
    action.trigger()
    assert sorted(p.name for p in folder.iterdir()) == FILES
    table = Table.read(folder / "parameters.ecsv", format="ascii.ecsv")
    assert list(table["group"]) == ["Transit"] * 5 + ["Detrending"]
    assert table["median"][1] == pytest.approx(page.fits[0]["values"]["k"])
    assert "deluxetable" in (folder / "priors_aastex.tex").read_text()
    assert (
        "least squares" in (folder / "methods.txt").read_text() and "\\mathcal" in (folder / "methods.tex").read_text()
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(tmp_path / "missing"))
    action.trigger()  # a folder that is not there: said, not a crash
    assert "Saved" not in page.result.text()
    win.close()
