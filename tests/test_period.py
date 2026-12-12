import numpy as np
import pytest

from astrowb.timeseries.period import bls, fold, lomb_scargle, pdm


@pytest.fixture
def sampling():
    rng = np.random.default_rng(3)
    nights = np.repeat(np.arange(12) * 1.0, 60) + np.tile(np.linspace(0, 0.3, 60), 12)  # 12 nights, 7 h each
    return nights + rng.uniform(0, 0.002, nights.size), rng


def test_lomb_scargle_finds_pulsation(sampling):
    t, rng = sampling
    p_true = 0.3141
    y = 0.05 * np.sin(2 * np.pi * t / p_true) + rng.normal(0, 0.01, t.size)
    _, _, best = lomb_scargle(t, y, p_min=0.1, p_max=2)
    assert abs(best - p_true) / p_true < 0.002


def test_bls_finds_transit(sampling):
    t, rng = sampling
    p_true, dur = 1.337, 0.08
    y = 1 - 0.01 * (np.abs(fold(t, p_true, 0.2)) * p_true < dur / 2) + rng.normal(0, 0.003, t.size)
    _, _, best = bls(t, y, p_min=0.5, p_max=4)
    assert abs(best - p_true) / p_true < 0.003


def test_pdm_finds_eclipsing_binary(sampling):
    t, rng = sampling
    p_true = 0.8123  # two unequal eclipses per period: Lomb-Scargle tends to pick P/2
    ph = fold(t, p_true)
    y = 1 - 0.3 * np.exp(-0.5 * (ph / 0.03) ** 2) - 0.15 * np.exp(-0.5 * ((np.abs(ph) - 0.5) / 0.03) ** 2)
    y += rng.normal(0, 0.005, t.size)
    _, _, best = pdm(t, y, p_min=0.3, p_max=2)
    assert abs(best - p_true) / p_true < 0.002


def test_fold_phase_zero_at_t0():
    assert fold([10.0, 10.5, 11.0], 1.0, t0=10.0).tolist() == [0.0, -0.5, 0.0]


@pytest.mark.parametrize("method", ["pdm", "bls", "anova"])
def test_two_seasons_two_years_apart_are_searched_quickly(method):
    """Two TESS-like sectors 700 d apart: before, PDM ran for hours and BLS for minutes on such data."""
    import time

    from astrowb.timeseries.fourier import anova

    rng = np.random.default_rng(2)
    p = 0.3336330  # W UMa-like
    t = np.concatenate([np.arange(0, 27, 2 / 1440), np.arange(700, 727, 2 / 1440)])
    phase = (t / p) % 1
    secondary = 0.2 * np.exp(-0.5 * ((phase - 0.5) / 0.04) ** 2)
    y = 1 - secondary - 0.25 * np.exp(-0.5 * (np.minimum(phase, 1 - phase) / 0.04) ** 2)
    y += rng.normal(0, 0.002, len(t))
    start = time.time()
    # BLS folds the two unequal eclipses at P/2 too and peaks off P/2 there: its search starts above P/2
    p_min = 0.2 if method == "bls" else 0.1
    _, _, best = {"pdm": pdm, "bls": bls, "anova": anova}[method](t, y, p_min=p_min, p_max=2.0)
    assert time.time() - start < 60
    found = best if method == "bls" else best * (2 if best < 0.2 else 1)  # equal minima: P/2 is as good
    assert found == pytest.approx(p, abs=3e-6)  # the right cycle count across the 700-day gap


def test_bls_keeps_the_users_shortest_period():
    """A 0.2563 d transit with p_min 0.05: periods shorter than twice the longest trial duration are searched with
    the durations that fit them (the minimum period was raised to 0.32 d before)."""
    rng = np.random.default_rng(5)
    t = np.sort(rng.uniform(0, 27, 15000)) + 2459000
    ph = ((t - 2459000.1) / 0.2563 + 0.5) % 1 - 0.5
    y = 1 - 0.01 * (np.abs(ph * 0.2563) < 0.012) + rng.normal(0, 0.001, len(t))
    _, _, best = bls(t, y, p_min=0.05, p_max=13.5)
    assert best == pytest.approx(0.2563, rel=1e-3)


def test_points_without_errors_are_searched_unweighted_not_dropped(sampling):
    from astrowb import api

    t, rng = sampling
    y = 0.05 * np.sin(2 * np.pi * t / 0.3141) + rng.normal(0, 0.01, t.size)
    err = np.full(t.size, np.nan)
    err[:5] = 0.01  # an AAVSO visual light curve: a few points with an uncertainty, most without
    out = api.run("timeseries.period", time=t.tolist(), flux=y.tolist(), err=err.tolist(), p_min=0.1, p_max=2)
    assert abs(out["best"] - 0.3141) / 0.3141 < 0.002


def test_the_step_reports_the_baran_koen_snr_and_the_bls_sde(sampling):
    import json

    from astrowb import api

    t, rng = sampling
    y = 0.05 * np.sin(2 * np.pi * t / 0.3141) + rng.normal(0, 0.01, t.size)
    out = api.run("timeseries.period", time=t.tolist(), flux=y.tolist(), p_min=0.1, p_max=2)
    bk = out["peak_snr_bk"]
    assert len(bk["snr"]) == len(out["peak_snr"]) and bk["snr"][0] > bk["threshold"] > 4 and out["sde"] is None
    y = 1 - 0.01 * (np.abs(fold(t, 1.337, 0.2)) * 1.337 < 0.04) + rng.normal(0, 0.003, t.size)
    out = api.run("timeseries.period", time=t.tolist(), flux=y.tolist(), method="bls", p_min=0.5, p_max=4)
    from astrowb.timeseries.significance import sde

    assert out["sde"] == pytest.approx(sde(np.sqrt(out["power"]))) and out["peak_snr_bk"] is None
    json.dumps({k: out[k] for k in ("sde", "peak_snr_bk")})


def test_the_step_gives_the_local_snr_and_notes_peaks_with_fewer_than_two_cycles(sampling):
    import json

    from astrowb import api

    t, rng = sampling
    y = 0.05 * np.sin(2 * np.pi * t / 0.3141) + 0.02 * np.sin(2 * np.pi * t / 15) + rng.normal(0, 0.01, t.size)
    out = api.run("timeseries.period", time=t.tolist(), flux=y.tolist(), p_min=0.1, p_max=20)
    assert len(out["peak_snr_local"]) == len(out["peak_snr"]) and out["peak_snr_local"][0] > 4
    json.dumps(out["peak_snr_local"])
    span = np.ptp(t)
    for row in out["peaks"]:
        assert ("fewer than two cycles" in row["note"]) == (row["period"] > span / 2)
    assert any(row["period"] > span / 2 for row in out["peaks"])
