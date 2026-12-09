"""PER-4 / PER-5 in the Period search tab: the best peak's FAP and alias notes, the refined period with its error."""

import numpy as np

from astrowb.timeseries import fold

P = 0.3719


def _nightly(seed, n=300, nights=40):
    rng = np.random.default_rng(seed)
    t = np.sort(rng.integers(0, nights, n) + 0.3 + rng.uniform(0, 0.3, n))
    return t, 0.1 * np.sin(2 * np.pi * t / P) + rng.normal(0, 0.1, n)


def _search(t, y):
    from astrowb.photometry.steps import period_step

    class Ctx:
        def progress(self, *a):
            pass

    params = {"method": "lomb-scargle", "p_min": 0.1, "p_max": 5.0}
    return period_step({"time": t.tolist(), "flux": y.tolist()}, params, Ctx())


def test_the_peak_table_notes_the_daily_alias_and_the_verdict_gives_a_tiny_fap():
    from astrowb.ui.lightcurve_fold import peak_table, peak_verdict

    out = _search(*_nightly(0))
    assert out["fap"] < 1e-10 and abs(out["best"] / P - 1) < 0.01
    table = peak_table(out)
    assert "alias by 1 d⁻¹ of peak 1" in list(table["note"])
    assert table["note"][0] == ""
    assert peak_verdict(out).startswith("significant (FAP ")


def test_the_refined_period_is_within_its_error_of_the_truth():
    assert fold.harmonics_by_bic(*_nightly(0), P) == 1  # harmonics fitted to noise would shrink the error
    pulls = []
    for seed in range(20):
        t, y = _nightly(seed)
        p, err = fold.refine(t, y, P * 1.0005, None)  # started off the truth, as a periodogram peak would be
        pulls.append((p - P) / err)
    pulls = np.abs(pulls)
    assert np.sum(pulls < 1) >= 10 and np.sum(pulls < 2.5) >= 18  # Gaussian: 68 % and 99 %


def test_refine_on_the_page_folds_on_the_refined_period_and_gives_the_minima(qtbot):
    from astrowb.ui.lightcurve_fold import refine_text
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    t, y = _nightly(3)
    page.set_light_curve(t.tolist(), (1 + y).tolist(), "synthetic")
    page.show_result(_search(t, 1 + y))
    assert "FAP" in page.result.text()
    text = refine_text(page)
    assert "Refined period" in text and "primary minimum at phase" in text
    assert abs(page.best - P) < 1e-4
