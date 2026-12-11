"""EXO-10: a planet's parameter sets from the NASA Exoplanet Archive (recorded rows written here, no network), the
fit's starts and Gaussian priors from one set, offline answers from the cache, and the Exoplanets window's fill."""

import json
import math

import pytest

from astrowb.exoplanets import priors_from_archive as pa
from astrowb.planning.targets import TargetError
from astrowb.services import cache, exoplanet_archive

COMPOSITE = [{"pl_name": "Test-1 b", "pl_orbper": 1.42, "pl_orbpererr1": 2e-6, "pl_orbpererr2": -2e-6,
              "pl_tranmid": 2455000.5, "pl_tranmiderr1": 3e-4, "pl_tranmiderr2": -3e-4, "pl_ratror": 0.145,
              "pl_ratdor": 6.3, "pl_ratdorerr1": 0.1, "pl_ratdorerr2": -0.1, "pl_imppar": 0.69, "st_teff": 4900,
              "st_logg": 4.55, "st_met": 0.2, "st_dens": 2.6}]  # fmt: skip
PS = [
    {"pl_name": "Test-1 b", "pl_refname": "<a refstr=ALPHA_ET_AL__2015 href=x target=ref>Alpha et al. 2015</a>",
     "default_flag": 0, "pl_orbper": 1.4200, "pl_tranmid": 2455000.4, "pl_ratror": 0.14, "pl_ratdor": None},
    {"pl_name": "Test-1 b", "pl_refname": "<a refstr=BETA_ET_AL__2017 href=y target=ref>Beta et al. 2017</a>",
     "default_flag": 1, "pl_orbper": 1.42, "pl_orbpererr1": 4e-6, "pl_orbpererr2": -2e-6, "pl_tranmid": 2455000.5,
     "pl_tranmiderr1": 2e-4, "pl_tranmiderr2": -2e-4, "pl_ratdor": 6.25, "pl_ratdorerr1": 0.12,
     "pl_ratdorerr2": -0.08, "pl_imppar": 0.7, "st_teff": 4910, "st_tefferr1": 100, "st_tefferr2": -100},
]  # fmt: skip


def ask(table, planet):
    return {"pscomppars": COMPOSITE, "ps": PS}[table] if planet.lower() == "test-1 b" else []


def test_every_set_with_its_reference_default_after_the_composite():
    sets = exoplanet_archive.parameter_sets("Test-1", ask)  # " b" added
    assert [s["ref"] for s in sets] == ["NASA Exoplanet Archive, composite", "NASA Exoplanet Archive, Beta et al. "
                                        "2017", "NASA Exoplanet Archive, Alpha et al. 2015"]  # fmt: skip
    assert [s["default"] for s in sets] == [False, True, False]
    beta = sets[1]["values"]
    assert beta["period"] == (1.42, pytest.approx(3e-6)) and beta["teff"] == (4910.0, 100.0)
    assert beta["a_rs"] == (6.25, pytest.approx(0.1)) and beta["b"] == (0.7, None)
    assert "a_rs" not in sets[2]["values"]  # an empty column is not a value
    with pytest.raises(TargetError, match="does not know 'Nothing b'"):
        exoplanet_archive.parameter_sets("Nothing b", ask)


def test_starts_and_priors_carried_to_the_night():
    s = exoplanet_archive.parameter_sets("Test-1 b", ask)[1]
    night = 2455000.5 + 1000 * 1.42 + 0.01
    tc, err = pa.mid_time(s, night)
    assert tc == pytest.approx(2455000.5 + 1420.0) and err == pytest.approx(math.hypot(2e-4, 1000 * 3e-6))
    st = pa.starts(s, night)
    assert st["tc"] == tc and st["a_rs"] == 6.25 and st["b"] == 0.7 and "k" not in st
    assert pa.priors(s, ["tc", "a_rs", "b"], night) == {"tc": [tc, err], "a_rs": [6.25, pytest.approx(0.1)]}
    assert pa.priors(s, pa.ON_BY_DEFAULT) == {"a_rs": [6.25, pytest.approx(0.1)]}  # tc off by default


def test_offline_answers_from_the_cache(monkeypatch):
    calls = []

    def get(url, params, timeout):
        calls.append(params["query"])
        rows = PS if " from ps " in params["query"] else COMPOSITE
        return json.dumps(rows).encode()

    monkeypatch.setattr(exoplanet_archive.http, "get", get)
    online = exoplanet_archive.parameter_sets("Test-1 b")
    assert len(calls) == 2 and "pl_refname,default_flag" in calls[1]
    cache.set_offline(True)
    try:
        assert exoplanet_archive.parameter_sets("Test-1 b") == online and len(calls) == 2
    finally:
        cache.set_offline(False)


def test_window_fills_starts_and_ticked_priors_name_their_source(qtbot):
    from astrowb.ui import exoplanets_archive as ui
    from astrowb.ui.exoplanets_page import ExoplanetsPage

    page = ExoplanetsPage()
    qtbot.addWidget(page)
    ui.show_sets(page, exoplanet_archive.parameter_sets("Test-1 b", ask))
    assert page.set_choice.count() == 3 and page.set_choice.currentIndex() == 1  # the default set
    assert page.period.value() == pytest.approx(1.42) and page.a_rs.value() == pytest.approx(6.25)
    assert "Beta et al. 2017" in page.prior_boxes["a_rs"].toolTip() and page.prior_boxes["a_rs"].isChecked()
    assert not page.prior_boxes["tc"].isChecked() and not page.prior_boxes["b"].isEnabled()  # b has no error
    assert ui.chosen_priors(page) == {"a_rs": [6.25, pytest.approx(0.1), "archive: " + page.archive_sets[1]["ref"]]}
    page.set_choice.setCurrentIndex(0)
    assert page.expected_rho.value() == pytest.approx(2.6) and page.k.value() == pytest.approx(0.145)
    ui.show_sets(page, TargetError("the NASA Exoplanet Archive does not know 'x b'"))
    assert "x b" in page.archive_note.text()


def test_a_reference_with_html_entities_reads_as_text():
    ref = "<a refstr=OZTURK___ERDEM_2019 href=z target=ref>&Ouml;zt&uuml;rk &amp; Erdem 2019</a>"
    assert exoplanet_archive.reference(ref) == "Öztürk & Erdem 2019"
