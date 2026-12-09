"""PER-16: the Report stage's "Period report…" writes the figure set and the report text of the last search."""

import numpy as np

from astrowb import api


def test_period_report_writes_figures_and_text(qtbot, tmp_path):
    from astrowb.ui.lightcurve_fold import save_report
    from astrowb.ui.period_page import PeriodPage

    page = PeriodPage()
    qtbot.addWidget(page)
    assert save_report(page, tmp_path) is None and "first" in page.result.text()
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(0, 30, 400))
    y = 0.3 * np.sin(2 * np.pi * t / 0.7) + 0.05 * rng.normal(size=t.size)
    page.set_light_curve(t.tolist(), y.tolist(), "synthetic")
    out = api.run("timeseries.period", time=t.tolist(), flux=y.tolist(), method="lomb-scargle", p_min=0.1, p_max=5.0)
    page.show_result(out)
    paths = save_report(page, tmp_path)
    assert {p.name for p in paths} == {"light_curve.pdf", "periodogram.pdf", "folded.pdf", "report.txt"}
    assert all(p.stat().st_size > 500 for p in paths)
    text = (tmp_path / "report.txt").read_text(encoding="utf-8")
    assert "\\begin{tabular}" in text and "400 points" in text and "Baluev" in text
    best = next(line for line in text.splitlines() if line.startswith("$"))  # the highest peak, with its error
    value, err = best[1:].split("$")[0].rstrip(")").split("(")
    err = int(err) * 10 ** -len(value.split(".")[1])
    assert abs(float(value) - 0.7) < 3 * err < 1e-3
