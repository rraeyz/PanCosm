"""CAL-3: the Calibration window's dark scaling box — off by default for a CMOS profile, on otherwise; it always
sends scale_darks "on" or "off"."""

import pytest


@pytest.mark.parametrize(("sensor", "ticked"), [("CMOS", False), ("CCD", True), ("unknown", True)])
def test_the_box_follows_the_profile_sensor(qtbot, tmp_path, monkeypatch, sensor, ticked):
    from astrowb.core import profiles
    from astrowb.ui.calibrate_page import CalibratePage

    section = profiles.section
    monkeypatch.setattr(profiles, "section", lambda s, name: section(s, name) | ({"sensor": sensor} if name ==
                                                                                 "camera" else {}))  # fmt: skip
    page = CalibratePage()
    qtbot.addWidget(page)
    assert page.scale_darks.isChecked() is ticked
    page.output.setText(str(tmp_path))
    page.frames = []
    page.scale_darks.setChecked(not ticked)  # a CMOS user switches scaling back on
    with qtbot.waitSignal(page.run_requested) as sig:
        page._run()
    assert sig.args[-1]["scale_darks"] == ("off" if ticked else "on")
