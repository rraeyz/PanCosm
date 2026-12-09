"""A folder typed wrong in the Calibration window is said at once (red field) and at Scan, not passed over."""

from astrowb.ui.calibrate_page import CalibratePage


def test_a_wrong_folder_turns_red_and_scan_says_it(qtbot, tmp_path):
    page = CalibratePage()
    qtbot.addWidget(page)
    sent = []
    page.scan_requested.connect(lambda *a: sent.append(a))
    page.lights.setText(str(tmp_path / "ligths"))
    assert page.lights.property("invalid") and "ligths" in page.lights.toolTip()
    page.scan_button.click()
    assert not sent and "ligths" in page.warnings.toPlainText()
    page.lights.setText(str(tmp_path))
    page.folder.setText(f"{tmp_path}; {tmp_path / 'nope'}")  # one of several folders missing
    assert not page.lights.property("invalid") and page.folder.property("invalid")
    page.folder.setText(str(tmp_path))
    page.scan_button.click()
    assert sent == [(str(tmp_path), str(tmp_path))]


def test_scan_with_no_folder_says_what_to_give(qtbot):
    page = CalibratePage()
    qtbot.addWidget(page)
    page.scan_button.click()
    assert page.warnings.toPlainText()
