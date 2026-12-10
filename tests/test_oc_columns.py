"""OC-1.3: the column-mapping dialog and minima_table.read_with_mapping; synthetic minima files made here."""

import numpy as np
import pytest
from astropy.coordinates import SkyCoord
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from astrowb.core.units import convert_times
from astrowb.timeseries import minima_table as mt

# source, time (HJD_UTC), type, error: a layout the automatic reader cannot place (the time is not first)
TEXT = "Obs  HJD  Type  Err\nSmith 2455000.1234 II 0.0004\nJones 2455001.5678 I 0.0002\nLee 2455002.0001 s 0.0003\n"
TYPED = [
    (2455000.1234, 0.0004, "II", "Smith"),
    (2455001.5678, 0.0002, "I", "Jones"),
    (2455002.0001, 0.0003, "II", "Lee"),
]
MAPPING = {"columns": ["source", "time", "kind", "error"], "standard": "HJD_UTC", "separator": "whitespace"}


def test_a_four_column_hjd_file_reads_as_the_typed_records_in_bjd_tdb():
    target = SkyCoord("02h04m10s +46d41m16s")
    rows = mt.read_with_mapping(TEXT, MAPPING)
    typed = [mt.record(t, e, k, "HJD_UTC", source=s) for t, e, k, s in TYPED]
    assert [{k: v for k, v in r.items() if k not in ("id", "bjd_tdb")} for r in rows] == [
        {k: v for k, v in r.items() if k not in ("id", "bjd_tdb")} for r in typed
    ]
    mt.add_bjd(rows, target)
    bjd = convert_times([t for t, *_ in TYPED], "HJD_UTC", target)["BJD_TDB"]
    assert np.allclose([r["bjd_tdb"] for r in rows], bjd, rtol=0, atol=1e-9)


def test_a_mapping_without_a_time_column_or_with_text_for_a_number_raises():
    with pytest.raises(ValueError, match="no column is the time"):
        mt.read_with_mapping(TEXT, MAPPING | {"columns": ["source", "error", "kind", "ignore"]})
    with pytest.raises(ValueError, match="no line reads"):
        mt.read_with_mapping(TEXT, MAPPING | {"columns": ["source", "time", "error", "kind"]})
    with pytest.raises(ValueError, match="line 5: 'Ann 2455003.1 I abc' does not read"):
        mt.read_with_mapping(TEXT + "Ann 2455003.1 I abc\n", MAPPING)


def test_the_dialog_loads_the_file_with_the_chosen_columns(qtbot, tmp_path):
    from astrowb.settings import Settings
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path))
    qtbot.addWidget(win)
    win.open_area("oc")
    page = win.oc_page
    path = tmp_path / "minima.txt"
    path.write_text(TEXT, encoding="utf-8")
    page._load(str(path))
    d = page.columns_dialog
    assert len(d.roles) == 4 and d.roles[0].value() == "time"
    QTest.mouseClick(d.button_row.itemAt(d.button_row.count() - 1).widget(), Qt.LeftButton)
    assert "no line reads" in d.status.text() and page.minima_input.rowCount() == 0  # column 1 is a name
    for combo, role in zip(d.roles, MAPPING["columns"], strict=True):
        combo.setValue(role)
    d.standard.setValue("HJD_UTC")
    QTest.mouseClick(d.button_row.itemAt(d.button_row.count() - 1).widget(), Qt.LeftButton)
    t = page.minima_input
    assert t.rowCount() == 3 and [t.item(r, 3).text() for r in range(3)] == ["II", "I", "II"]
    assert "HJD_UTC" in page.text.toPlainText() and "3 minima added" in page.result.text()
    assert win.settings.get("dialog.oc_columns.mapping")["columns"] == MAPPING["columns"]
    win.engine.shutdown()
