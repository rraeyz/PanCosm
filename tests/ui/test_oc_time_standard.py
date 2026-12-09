"""UI-16.5: the count line and the time-standard line of the Minima stage; synthetic minima."""

import pytest

from astrowb.ui.oc_page import OCPage

BODY = "2455000.0 0.001 I\n2455010.0 0.002 II\n2455020.0 0.001 I\n"


def _page(qtbot, text):
    page = OCPage()
    qtbot.addWidget(page)
    page.text.setPlainText(text)
    return page


def test_counts_follow_the_text(qtbot):
    page = _page(qtbot, BODY)
    assert page.minima_count.text() == "3 minima · 2 primary · 1 secondary"
    page.text.appendPlainText("2455030.0 0.001 II")
    assert page.minima_count.text() == "4 minima · 2 primary · 2 secondary"


def test_assumed_and_unstated_show_the_warning_stated_does_not(qtbot):
    page = _page(qtbot, "HJD\n" + BODY)
    assert "HJD (UTC assumed) ⚠" in page.minima_standard.text() and page.minima_standard.toolTip()
    page.text.setPlainText("HJD_TT\n" + BODY)
    assert "HJD_TT" in page.minima_standard.text() and "⚠" not in page.minima_standard.text()
    assert page.minima_standard.toolTip() == ""
    page.text.setPlainText(BODY)
    assert "not stated ⚠" in page.minima_standard.text() and page.minima_standard.toolTip()


def test_a_minimum_in_another_time_standard_is_refused_with_the_reason(qtbot):
    page = _page(qtbot, "# times: HJD_UTC\n" + BODY)
    assert page.add_minimum(2455040.0, 0.001, "this work", time_scale="BJD_TDB") is False
    assert "2455040" not in page.text.toPlainText() and "BJD_TDB" in page.result.text()


def test_a_minimum_in_the_tables_standard_is_appended(qtbot):
    page = _page(qtbot, "# times: BJD_TDB\n" + BODY)
    assert page.add_minimum(2455040.0, 0.001, "this work", time_scale="BJD_TDB")
    assert page.text.toPlainText().endswith("2455040.000000 0.001000 I this work")
    empty = _page(qtbot, "")  # an empty table takes the minimum's standard
    assert empty.add_minimum(2455040.0, 0.001, time_scale="JD_UTC")
    assert empty.text.toPlainText().startswith("# times: JD_UTC\n2455040.000000")


def test_a_jd_utc_minimum_is_converted_into_a_bjd_table_with_the_coordinates(qtbot):
    from astropy.coordinates import SkyCoord

    from astrowb.core.units import convert_times

    page = _page(qtbot, "# times: BJD_TDB\n" + BODY)
    page.star.setText("Test star")
    page.star_coords = ("Test star", 31.04, 46.69)
    assert page.add_minimum(2455040.0, 0.001, "this work", time_scale="JD_UTC")
    added = float(page.text.toPlainText().splitlines()[-1].split()[0])
    expected = convert_times([2455040.0], "JD_UTC", SkyCoord(31.04, 46.69, unit="deg"))["BJD_TDB"][0]
    assert added == pytest.approx(expected, abs=2e-6) and abs(added - 2455040.0) > 1e-4
