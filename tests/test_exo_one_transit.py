"""EXO-9 / EXO-W: the One-transit way in on a synthetic night written here as a .lc.ecsv file: the empty state's
button opens it, the archive stage (a recorded-style composite row, never the network) gives a Gaussian prior on
a/R★, the Star stage's table limb darkening gives priors on u1, u2; photometry.transit_fit fits it off the UI thread,
the Results stage shows it and "Tables for a paper…" writes both tables."""

import numpy as np
import pytest
from PySide6.QtWidgets import QFileDialog, QPushButton

from astrowb.occult.model import transit
from astrowb.photometry import lcfile
from astrowb.settings import Settings
from astrowb.ui import exoplanets_archive, exoplanets_limbdark, exoplanets_tables

P, TC, K, A, B = 1.42, 2459500.6123, 0.145, 6.3, 0.5
ROW = {"pl_name": "Synth-1 b", "pl_orbper": P, "pl_orbpererr1": 2e-6, "pl_orbpererr2": -2e-6,
       "pl_tranmid": TC - 1000 * P, "pl_tranmiderr1": 3e-4, "pl_tranmiderr2": -3e-4, "pl_ratror": 0.14,
       "pl_ratdor": A, "pl_ratdorerr1": 0.1, "pl_ratdorerr2": -0.1, "pl_imppar": B}  # fmt: skip


@pytest.fixture
def window(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    yield win
    win.engine.shutdown()


def test_one_transit_with_archive_and_table_priors(window, qtbot, tmp_path, monkeypatch):
    rng = np.random.default_rng(11)
    t = np.linspace(TC - 0.12, TC + 0.12, 265)
    f = transit(t - TC, P, 0.0, K, A, np.degrees(np.arccos(B / A)), "quadratic", (0.4, 0.2))
    path = tmp_path / "night.lc.ecsv"
    lcfile.write({"time": t.tolist(), "rel_flux": (f + rng.normal(0, 0.0015, t.size)).tolist(),
                  "rel_flux_err": [0.0015] * t.size, "time_scale": "BJD_TDB"}, path)  # fmt: skip
    win = window.open_area("exoplanets")
    page = window.exoplanets_page
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a, **k: ([str(path)], ""))
    page.ways.findChild(QPushButton, "one_transit").click()
    assert page.table.table.rowCount() == 1 and not page.ways.isVisible()

    page.planet_name.setText("Synth-1 b")
    exoplanets_archive.ask(page, lambda table, planet: {"pscomppars": [ROW], "ps": []}[table])
    qtbot.waitUntil(lambda: page.set_choice.count() > 0, timeout=10000)
    assert set(exoplanets_archive.chosen_priors(page)) == {"a_rs"}
    exoplanets_limbdark.show(page, {"u1": 0.4, "u2": 0.2, "source": "a synthetic table", "star": (5800, 4.4, 0.0)})
    page.ld_prior.setChecked(True)
    page.detrend.setText("")
    page.fit_button.click()
    qtbot.waitUntil(lambda: 0 in page.fits, timeout=60000)

    fit = page.fits[0]
    assert abs(fit["values"]["tc"] - TC) < 3 * fit["errors"]["tc"]
    sources = {r["name"]: r["source"] for r in fit["priors"]}
    assert "archive" in sources["a_rs"] and "a synthetic table" in sources["u1"]
    assert page.values.table.rowCount() > 8 and win.rail.states["results"] == "done"
    assert page.plot_widget.isVisible() and page.tables_button.isEnabled()
    folder = tmp_path / "tables"
    folder.mkdir()
    assert exoplanets_tables.save(page, str(folder)) == str(folder)
    assert len(list(folder.iterdir())) == 10 and "a/R" in (folder / "priors.md").read_text()
    assert "a synthetic table" in (folder / "methods.txt").read_text()
    win.close()
