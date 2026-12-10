"""PHO-25: "Typed by me" as the source of the comparison magnitudes (no look-up; values kept per filter)."""

import json

import pytest
from PySide6.QtWidgets import QTableWidgetItem

from astrowb.engine.steps import execute
from astrowb.settings import Settings


class Ctx:
    def progress(self, *a):
        pass

    def check(self):
        pass


def _no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a catalogue was asked")

    monkeypatch.setattr("astrowb.photometry.catalog.vizier_fetch", boom)
    monkeypatch.setattr("astrowb.services.aavso_vsp.sequence", boom)
    monkeypatch.setattr("astrowb.gaia._run", boom)


def test_the_typed_source_looks_nothing_up(monkeypatch, tmp_path):
    _no_network(monkeypatch)
    (tmp_path / "a.fits").write_bytes(b"")  # never opened: no plate solution needed either
    inputs = {"image": str(tmp_path / "a.fits"), "target_xy": [5.0, 5.0], "comps_xy": [[1.0, 1.0], [2.0, 2.0]]}
    out = execute("photometry.catalog", inputs, {"filter": "B", "source": "typed", "typed": [11.2, None]}, Ctx())
    cat = out["catalog"]
    assert cat["filter"] == "B" and cat["comps"][1] is None  # an empty cell is a miss, not 0
    assert cat["comps"][0] == {"mag": 11.2, "err": None, "colour": None, "source": "typed"}
    json.dumps(cat)


@pytest.fixture
def page(qtbot, tmp_path):
    import numpy as np
    from astropy.io import fits

    from astrowb.ui.main_window import MainWindow

    fits.PrimaryHDU(np.zeros((100, 100), np.float32)).writeto(tmp_path / "a.fits")
    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    win.show_workspace("photometry")
    p = win.photometry_page
    p.images, p.target, p.comps = [str(tmp_path / "a.fits")], (50.0, 50.0), [(10.0, 10.0), (20.0, 20.0)]
    p._draw_markers()
    yield p
    win.engine.shutdown()


def _type(page, row, text):
    page.star_table.setItem(row, 4, QTableWidgetItem(text))


def test_typed_values_become_the_comparison_magnitudes(page, qtbot, monkeypatch):
    from astrowb.ui import photometry_standard

    _no_network(monkeypatch)
    page.catalog = {"comps": [{"mag": 9.0}, {"mag": 9.5}], "filter": "V"}  # an earlier look-up: not used
    page.catalogue_choice.setCurrentIndex(page.catalogue_choice.findData("typed"))
    assert page.mag_source.currentData() == "typed" and not page.catalogue_button.isEnabled()
    page.band.setCurrentText("V")
    _type(page, 1, "11,25")  # row 0 is T1, then C1, C2
    assert page.typed_mags == {"V": {"C1": "11,25"}}
    assert page.known_comp_mags() == [11.25, None]  # C2 empty: a miss, not 0 and not the old catalogue
    assert photometry_standard.params(page) == {"filter": "V", "source": "typed", "typed": [11.25, None]}
    page.band.setCurrentText("B")  # per filter
    assert page.known_comp_mags() == [None, None] and page.star_table.item(1, 4).text() == ""
    page.band.setCurrentText("V")
    assert page.star_table.item(1, 4).text() == "11,25"
    page._catalog()  # the Standard magnitudes button
    qtbot.waitUntil(lambda: (page.catalog or {}).get("comps", [{}])[0] is not None
                    and page.catalog["comps"][0].get("source") == "typed", timeout=20000)  # fmt: skip
    assert page.catalog["comps"] == [{"mag": 11.25, "err": None, "colour": None, "source": "typed"}, None]
    assert "not in the catalogues" in page.result.text()


def test_typed_values_survive_the_page_state_and_the_star_list(page, tmp_path):
    page.catalogue_choice.setCurrentIndex(page.catalogue_choice.findData("typed"))
    page.band.setCurrentText("V")
    _type(page, 2, "12.5")
    state = page.undo_state()
    _type(page, 2, "")
    assert page.typed_mags == {"V": {}}
    page.set_undo_state(state)
    assert page.typed_mags == {"V": {"C2": "12.5"}} and page.known_comp_mags() == [None, 12.5]
    path = page.save_star_list(str(tmp_path / "s.stars.json"))
    page.typed_mags = {}
    page.load_star_list(path)
    assert page.typed_mags == {"V": {"C2": "12.5"}} and page.known_comp_mags() == [None, 12.5]
    assert Settings(tmp_path).get("photometry.catalogue_source") == "typed"  # the choice is remembered
