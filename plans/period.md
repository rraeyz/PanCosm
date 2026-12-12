# Light curves, period and frequency: plan

Read `PLAN.md` first, all of it, then `plans/architecture.md` "Conventions" and "Definition of done", then
`plans/interface.md` (rules, kit, anatomy, UI-16.4).

## Rules card (the same in every plan file; the full rules are PLAN.md R1–R12)

1. Read PLAN.md, this file's "Conventions" and "Definition of done", your area file, and `plans/interface.md` before
   you touch anything the user sees.
2. Claim the step in its file and push before starting (English or Turkish); one step at a time; push at least
   hourly; mark it done with the commit.
3. First search the code: reuse or improve what exists, never write it twice. Question the step: if a bullet is
   wrong, do what is right, write why under the step and tell the owner (no approval needed).
4. Research first (papers, reference programs' source); learn, never copy; nothing GPL bundled.
5. Synthetic test with known truth **and** real data against a reference; the reference numbers become a test.
6. Use the program as a user (real clicks, screenshots in four languages, looked at) before calling it done.
7. Only kit components in the interface; workflow first; one primary action; tooltips; undo; nothing locked.
8. Errors by code, saying what happened and what to do, translated into Turkish (German and Spanish wait for ARC-25,
   PLAN.md R0). Guide updated in English and Turkish.
9. Measure time and memory; meet the budget; CPU and GPU paths give the same result.
10. Commits in the owner's name only, no "Claude" anywhere; everything to `main`; never delete without the owner.

## Scope and goal

Everything done with a light curve after it exists: loading and joining data from our own photometry, surveys and
space missions; cleaning; searching for periods with every established method; judging what is real; folding;
multi-frequency analysis of pulsators; time–frequency analysis; and the report.

**Goal:** Period04's frequency analysis, Peranso's breadth of period methods, VStar's wavelets, lightkurve's handling
of space data and AstroImageJ's GPU periodograms — in one window where a click on a peak folds the curve at once,
every peak comes with its significance and its aliases, and a million points stay interactive.

## What the reference programs do

Read (never copied): Period04 (Lenz & Breger 2005, CoAst 146, 53, and its manual: modules Time string, Fourier, Fit;
weights; subsets by attribute; zero-point adjustment; amplitude / phase variation mode; periodic time shift; Monte
Carlo and analytic errors; noise spectrum); Peranso (Paunzen & Vanmunster 2016, AN 337, 239: Lomb–Scargle, Bloomfield,
DFT (Deeming), DCDFT (Ferraz-Mello), CLEANest (Foster), FALC (Harris), ANOVA, PDM, Lafler–Kinman, Dworetsky, Renson,
Abbe, Jurkevich, EEBLS; spectral window; prewhitening; significance by permutation); VStar (DCDFT, WWZ, Fourier
model, polynomial fits); lightkurve (`to_periodogram`, `flatten`, `fold`, `bin`, river plots, seismology module);
Astropy `LombScargle` (fast, floating mean, multi-term, false-alarm methods) and `BoxLeastSquares`; AstroImageJ
`Periodogram_.java`, `BLSGpu.java`, `TLSGpu.java`; the Python prewhitening tools SMURFS and PyWhiten (as descriptions
of current practice: automatic frequency extraction with S/N stops, chunked time-dependent analysis).

| Topic | Period04 | Peranso | VStar | lightkurve / Astropy | AstroImageJ | Ours now |
| --- | --- | --- | --- | --- | --- | --- |
| Fourier spectrum | DFT with weights, any range and step; spectral window; noise spectrum | DFT, DCDFT, Lomb–Scargle, Bloomfield | DCDFT | Lomb–Scargle (fast, floating mean, multi-term) | — | Deeming DFT, spectral window, Lomb–Scargle (Astropy), CLEAN |
| Phase-dispersion methods | — | PDM, Lafler–Kinman, Dworetsky, Renson, Jurkevich, Abbe | — | — | — | PDM (GPU twin) |
| Variance methods | — | ANOVA | AoV | — | — | ANOVA with harmonics |
| Transits / eclipses | — | EEBLS | — | BLS | BLS, **TLS** (GPU) | BLS (Astropy; GPU twin) |
| Asteroids | — | FALC (Fourier fit with per-night zero points) | — | — | — | none |
| Significance | S/N from the noise spectrum (criterion 4) | permutation test | — | false-alarm probability (Baluev, bootstrap) | SDE for BLS / TLS | none (a warning when the data cannot hold the period) |
| Multi-frequency fit | least squares of all f, A, φ together; harmonics and combinations as fixed relations; improve all / selected | prewhitening | Fourier model | — | several planets in turn | prewhitening loop with S/N stop, linear + non-linear fit |
| Errors | analytic (Montgomery & O'Donoghue 1999), correlation matrix, Monte Carlo | period error by formula | — | — | — | covariance |
| Variable amplitudes / phases | per subset | — | WWZ | — | — | none |
| Time–frequency | — | — | WWZ (Foster 1996) | sliding periodogram ("river") | — | none |
| Data handling | subsets by 4 attributes, weights, zero points | observation sets, nights | observation sources as plug-ins | missions' files, quality flags, stitch, flatten | — | load CSV / AAVSO / ZTF / ASAS-SN, TESS / Kepler from MAST, outliers, binning |
| Speed | compiled, single thread | compiled | Java | Astropy fast LS O(N log N) | GPU (OpenCL) | NumPy; GPU for BLS and PDM |

## What we already have (do not redo)

- `timeseries/period.py` (`frequency_grid`, `search`, `lomb_scargle`, `bls`, `pdm`, `fold`), `fourier.py` (`dft`,
  `spectral_window`, `fourier_fit`, `prewhiten`, `noise_at`, `anova`, `clean`, `times_of_maximum`, `sigma_clip`,
  `bin_time`), `archive.py` (TESS / Kepler / K2 PDCSAP, sectors joined), `surveys.py` (AAVSO, ZTF, ASAS-SN),
  `compute/{bls,periods}.py` (GPU twins), steps `photometry.period`, `timeseries.frequencies`, `timeseries.survey_lc`,
  `photometry.mission_lc`; `period_warnings`.
- Window "Light curves and period" with tabs Period search, Frequency analysis, Variable star search.
- Checked: FG Vir (TESS s46) all 8 modes of Breger et al. 2005; a W UMa period to 6 digits; BLS / PDM exact on
  synthetic data.

## Decisions

- One light-curve container (PER-1) for all windows; flux is the internal unit, magnitudes are a view.
- The frequency axis is the internal axis (cycles per day); period and µHz are views.
- Every periodogram result is a table of peaks with significance, not only a best value.
- Our own TLS implementation (the reference package depends on a GPL transit model); the reference package is run
  beside ours for validation only.

## To ask the owner

- Nothing blocks. A real multi-site or multi-season data set of a pulsator from the owner's group would make a good
  validation of zero-point adjustment (PER-1.4).

## For the owner to try

- After PER-W: load a TESS light curve of an eclipsing binary by name, search, click the highest peak and its
  double; say whether the folded curve and the peak table answer "which period is right?" at a glance.

## Data used

- FG Vir TESS sector 46; a W UMa star over three TESS sectors; AI Dra sector 24; KIC 6525196 — from the history.
- To add (each with `SOURCE.md`): Period04's tutorial data set or an equivalent public multi-site δ Scuti campaign
  with a published frequency table; a TESS planet host with a known shallow transit (for TLS against BLS); an
  ASAS-SN + ZTF sparse multi-band curve of a known RR Lyrae; a Mira with a long AAVSO visual curve (for WWZ);
  a solar-like oscillator from Kepler (for PER-14).

## Steps

Order of work: PER-W, then P1: 1, 2, 3, 4, 5, 6, 7, 8, 16; P2: 9, 10, 11, 12, 13, 17; P3: 14, 15, 18.

### PER-W. The window on the new anatomy  (P1)
**done** — (2026-11-28) speed with 10^6 points (the time plot, 830 × 760 px, offscreen): a pan 770 → 128 ms a frame — points of one style take their atlas place at once (`ui/plot/fast_scatter.FastScatter`; pyqtgraph looked it up point by point), one point per 2 px cell for a 5 px dot, the cells filled without np.unique's sort (`spec.decimate_points`); `test_a_dense_scatter_shares_one_atlas_place_and_keeps_one_point_per_dot`. The accept's 30 fps (33 ms) is not reached: pyqtgraph's own record array per update (38 ms at 10^5 points) and the paint are the rest. (2026-11-28) `2` and `H` fold at twice and half the period (`PeriodPage.fold_times`, next to ← → between peaks); test_a_click_on_a_periodogram_peak_folds_at_once. (2026-11-28) The walk: name + Enter downloads, Search, a click on the peak's row in the Peaks inspector folds there — three actions (tests/ui/walks/test_walk_period_four_clicks.py, the archive answered in the test). (2026-11-28) The plots keep their width in a small window (the walk's 800 px: a 70 px sliver before, 428 px now): a stage dock as wide as the current stage's rows, not a fixed 440 px plus the rail's names (`StagePanel.width_changed`, `Anatomy._fit_stage_dock`), the rail with its marks only and the inspector under the stage panel below 1000 px (`Anatomy._narrow_docks`), combo boxes that drop Qt's stale minimum width in `kit/fit.fit_width`; test_name_to_folded_curve_in_four_clicks asserts the plot ≥ 45 % of the window. (2026-11-28) 30 fps with 10^6 points (same plot, offscreen, the better of seven pans): 60 → 29–33 ms a frame under the other workers' load — the finite points kept once per series, not copied on each pan (`PlotView._add_series`), the cells keyed on all points clipped to the view, not on copies of those inside, in int32 (`spec.decimate_points`, the same points kept), the scatter's record array from np.zeros (np.empty filled its object fields one by one, 10 ms for 34 000 points; `FastScatter.setData`); test_a_pan_over_a_million_points_draws_at_30_frames_a_second (a CI runner gets twice the time). (2026-11-28) The jobs switch: a Segmented in the toolbar over the window's tabs — Period search, Frequency analysis, Variable star search, Occultation — following them both ways and the rail's stages (`spectro_stages.job_switch(win, tabs, tips)`, shared with Spectroscopy, called from `lightcurve_stages.light_curve_stages`); test_the_jobs_switch_follows_the_tabs_and_their_stages. The Minima of the series job joins the switch as a tab with OC-3's window job.
- `plans/interface.md` UI-16.4: stages Data, Clean, Search, Fold, Frequencies, Report; three linked plots (light
  curve, periodogram, folded curve); Inspector with the peak table. Jobs in the toolbar switch: **Period ·
  Frequencies · Minima of the series (OC-3) · Variable search (PHO-30)**.
- **Extra accept:** name → download → search → click a peak → folded curve in **four clicks**; arrow keys move
  between peaks; `2` and `H` fold at twice and half the period; all three plots stay above 30 fps with 10^6 points.
- **Depends on:** ARC-4.6, ARC-5, ARC-6, ARC-8, UI-1 … UI-4, PER-1.
- **Files:** `ui/lightcurves/{window,controller,state,menus}.py`, `ui/lightcurves/panels/{data,clean,search,fold,frequencies,report,peaks}.py` (jobs Minima and Variable search as sub-packages), `tests/ui/walks/lightcurves.py`, guide 07

### PER-1. The light-curve container and its sources  (P1)
**partial** — done (2026-11-12): `timeseries/lightcurve.py`: `LightCurve` (time with its standard, flux or
magnitude with errors, set, band, flag bits USER / OUTLIER / QUALITY / UPPER, metadata; select, flagged,
to_mag / to_flux, normalised per set, phase, append with the sets renumbered, Astropy tables both ways);
`zero_points` (per-set offsets fitted with the periodic model, as Period04): a 0.03 mag offset between two cameras
recovered within its error (< 0.003); `weights` (none, errors, per set, Period04's deviation weights). (2026-11-28)
Item 3 in part, BJD_TDB on load: `surveys.to_light_curve` converts JD / HJD (UTC) with `core/units.convert_times`
when the star's coordinates are known (the survey step's look-up) and keeps the original as `time_scale_original`;
without them the times stay and the Period page says so (`surveys.KEPT`, also for a light-curve file not in
BJD_TDB); a file saying HJD with no scale gets ARC-15's rule (`surveys.hjd_notes`, `hjd_scale_unknown`);
test_jd_utc_with_coordinates_becomes_timings_bjd_tdb, test_without_coordinates_times_are_kept_and_said. (2026-11-28)
Item 3's upper limits and visual estimates as their own sets: `surveys.parse` keeps limit rows with the UPPER flag
(AAVSO "Fainter Than" or "<", ASAS-SN ">"; ZTF's IRSA rows have no limit marker), `surveys.to_light_curve` keeps
them and AAVSO's "Vis." points out of the curve as `upper_limits` and `visual` on its flux scale, so no search or fit
sees them; the Period page draws the limits as down triangles, never searched (`PeriodPage.set_survey_curve`,
`_upper_series`); test_upper_limits_and_visual_estimates_are_their_own_sets_and_not_searched. Left: the
readers of every source (item 2), the CSV wizard, the visual set on the Period page and visual off by default when it
is the most numerous band, the plain-table load (no standard written), the overlap join and band scaling, the Data stage, the 5 × 10⁶-point
plot check.
- **Reference:** Period04's time strings with four attributes per point (date, observatory, observer, other),
  weights and zero-point adjustment per subset; lightkurve's `LightCurve` (time, flux, flux_err, quality, meta) and
  `LightCurveCollection.stitch`; AAVSO, ASAS-SN Sky Patrol (v1 and v2), ZTF (IRSA), ATLAS forced photometry, Gaia
  DR3 epoch photometry (DataLink), OGLE, SuperWASP (public archive), KELT, NSVS, Catalina, Hipparcos epoch
  photometry, TESS / Kepler / K2 products (SPOC, QLP, TESS-SPOC FFI, TGLC, eleanor-lite on MAST as HLSPs).
- **Ours now:** dicts and arrays per page; `archive.py`, `surveys.py`; the Photometry export.
- **Build:**
  1. `timeseries/lightcurve.py`: `LightCurve` with columns time (with `TimeStandard`), flux, flux_err, optional
     magnitude view, `set` (data set id), `band`, `flag` (bit: left out by the user, outlier, bad quality, upper
     limit), and metadata (object, coordinates, source, citation, zero points applied); methods: select, mask,
     `to_flux` / `to_mag`, normalise per set, bin (time, phase), fold, append; conversion from and to PHO-48's file
     and Astropy tables; never copies arrays needlessly (10^7 points).
  2. Readers in `services/` for every source above (ARC-14), each returning one or several sets with bands and
     citations; a generic text / CSV wizard (column mapping, time standard, magnitude or flux, upper-limit marker);
     the Data stage's "Download…" searches all sources for a name / coordinates in parallel and lists what each has
     (number of points, span, bands) with tick boxes.
  3. Time standards unified to BJD_TDB on load (ARC-15) with the original kept; AAVSO JD (geocentric UTC) and
     visual estimates handled (visual and upper limits kept as their own sets, off by default for period work).
  4. Joining sets: per-set zero-point offsets fitted with the periodic model (as Period04's "adjust zero points")
     or by the overlap of nearest points; per-set scale (amplitude ratio between bands) optional; the offsets are
     shown and can be typed.
  5. Weights: none, 1/σ², per set, by deviation (Period04's deviation weights with its cut-off).
  6. The Data stage lists the sets with colour, band, points, span, median error, tick to use; the light-curve plot
     colours by set or by band.
- **Accept:** each reader passes a test on a recorded file; 5 × 10^6 points load and plot (decimated) with pan at
  30 fps; two synthetic sets with a 0.03 mag offset and different noise join with the offset recovered within its
  error; AAVSO visual + CCD data of the Mira set load as separate sets.
- **Files:** `timeseries/lightcurve.py`, `services/lc_*.py`, `timeseries/{archive,surveys}.py` (moved), UI data
  panel, tests.

### PER-2. Cleaning that does not eat the signal  (P1)
**done** — done (2026-11-12), the engine: `timeseries/clean.py`: `segments` (gaps over k × the cadence or a
given length), `event_mask` (a known ephemeris), `trend` per segment with a mask (time-windowed biweight with the
scale fixed while the location iterates, sliding median, Savitzky–Golay, polynomial with the order by BIC, spline
with a knot spacing), `nightly_means`, `outliers` (both / up / down). Tests: the biweight equals wotan 2.1's on a
stored curve within 2e-9 (tests/validation/data/wotan_biweight.txt with its manifest and script; wotan run in its
own environment); with the events masked a 1 % transit keeps its depth within 3 % under biweight, median and spline
detrending and the trend's residual stays below the white noise. Done (2026-12-10): `clean.high_pass` (per segment,
the spline trend with a knot every 1 / cut-off days, at the curve's level); `archive.read_mission_lc` / `join` keep the
points' QUALITY bits (`quality`, `quality_flags`), `archive.flagged` (default / hard / any flag); the Clean stage's
High-pass (d⁻¹) and Remove flagged (mission quality) rows (`ui/period_clean.py`: `add_rows`, `set_quality`; undoable
edits, the filter off with a tooltip for non-mission curves). Tests:
`test_high_pass_keeps_a_pulsation_and_removes_a_slow_drift_per_segment`,
`test_quality_bits_stay_with_the_points_and_the_filter_removes_the_flagged`,
`test_clean_stage_high_pass_and_mission_quality_filter_are_undoable`. Done (2026-12-10): the history list with its
switches (`ui/clean_history.py`: `replay`, `set_history`, `add`, `leave_out`, `bring_back`, `history_list`): the
page keeps the loaded curve and the clean operations (outliers, bin, flux ↔ magnitude, high-pass, flagged, points
left out by time) as entries with a check box each; the curve is the entries switched on re-applied in order; one
undo step per entry and per switch; a new curve empties the list. Tests:
`test_switching_clean_steps_off_restores_the_earlier_curve_exactly`,
`test_switching_a_step_off_and_on_gives_the_same_curve`.
- **Reference:** lightkurve `remove_outliers`, `flatten` (Savitzky–Golay with a break tolerance and a mask),
  `remove_nans`; Wōtan (Hippke et al. 2019, AJ 158, 143: comparison of detrending filters for transit searches —
  the biweight with a window of 3 × the transit duration is the best general choice); Period04 "subtract zero points
  / trends".
- **Ours now:** `fourier.sigma_clip` (against neighbours in time, per night, or in phase), `bin_time`, delete points
  by clicking, flux ↔ magnitude.
- **Build:** `timeseries/clean.py`: outliers (have; plus upward-only for flares / downward-only options); gaps and
  segments detected (a gap > 5 × the median cadence starts a segment); detrending per segment: polynomial (order by
  BIC), spline with knot spacing, sliding median, **biweight location** (window in days), Savitzky–Golay; each with
  an optional mask of events (known period / epoch / duration, or ranges drawn on the plot) so that eclipses and
  transits are not flattened; nightly means subtracted (ground-based multi-night data); high-pass with a chosen
  cut-off frequency for pulsators; quality-flag filters for mission data; binning in time. Every operation is an
  entry in the session's history (ARC-5) shown as a list in the Clean stage with eye icons to switch each off and
  compare — non-destructive.
- **Accept:** synthetic curve with a slow trend, a 1 % transit and outliers: after the default "transit-safe"
  preset the transit depth is within 3 % of the truth and the trend's residual below the white noise; the biweight
  result equals the reference implementation's on a stored curve within 1e-6 (the reference package run beside
  ours); switching a history entry off restores the earlier curve exactly.
- **Files:** `timeseries/clean.py`, UI clean panel, tests.

### PER-3. Every period-search method, one interface  (P1)
**partial** — done (2026-11-12): `timeseries/methods.py` with period.py's signature ((periods, power, best), higher
is better): `gls` (floating mean, weights, n harmonics; Astropy), `aovmh` (Schwarzenberg-Czerny 1996, 8 harmonics
by default), `conditional_entropy` (Graham et al. 2013, 10 × 5 grid), `string_length` (Lafler–Kinman); the fold
statistics go through period.search's budget. `timeseries.period` takes them all, its help says which suits which
light curve. Tests: each statistic's formula on noise-free data; with 250 points on 30 nights (7 h a night), 20
realisations each, the advised methods find a sine, an RR Lyrae-like saw-tooth and an Algol-type binary in ≥ 95 %.
**Found:** AoV with n harmonics and the string length score k · P as well as P (the cycles fold on top of each
other; AoV's spare harmonics even fit some noise in gappy data and scored 9 % higher at 7 P): both take the
shortest of the near-equal peaks (a true half period scored 0.01–0.1 of the period's own); conditional entropy
picks half an Algol's period (not advised for it). Left: pdm2 (Stellingwerf 2011's binless statistic and its
significance: the definition is not written down here), tls, cleanest; the grid of item 2;
native and GPU kernels; budgets. Done (2026-12-10): the chooser and "Compare methods" —
`ui/period_compare.py` (`method_box`: all eight methods of the step with a tooltip each; `compare`: each method as
its own `timeseries.period` task over the same range, a DataTable of best period, highest power, FAP, alias note or
the failure's message; a double-click shows that method's periodogram and folds on it). Tests:
tests/ui/test_period_compare.py. Done (2026-12-11): `methods.pdm` (Stellingwerf 1978: θ = s² / σ² pooled over 10
bins in 2 covers, power 1 − θ; the step's `pdm_covers`, beside period.pdm's 20 bins without covers and its GPU
twin), `methods.jurkevich` (Jurkevich 1971: V_m² / V² in 10 bins, power 1 − ratio), `methods.dcdft` (Ferraz-Mello
1981: 1, cos, sin orthonormalised over the times by Gram–Schmidt, weights from the errors; power the fitted
sinusoid's share of the variance — equals GLS with a floating mean to 1e-6); all three through period.search's
budget, in the step's choice and the chooser; the step's description moved to `engine/step_params.py` (size).
Tests: `test_pdm_jurkevich_and_dcdft_from_their_papers` (noise-free saw-tooth and sine; DCDFT = Astropy's GLS) and
the advised-method recovery (sine, saw-tooth, Algol; 250 points on 30 nights) in tests/test_period_methods.py.
Done (2026-12-11): citations — `@cites` on every method of `timeseries/methods.py` (gls: zechmeister2009 and
vanderplas2015; aovmh: schwarzenbergczerny1996; conditional_entropy: graham2013; string_length: lafler1965; pdm:
stellingwerf1978; jurkevich: jurkevich1971; dcdft: ferrazmello1981; multiband: vanderplas2015), their entries in
`resources/citations/citations.bib` checked against Crossref's records of their DOIs (and IOP's page for the ApJ
letter page L107). Test: tests/test_citations.py `test_every_cited_key_has_an_entry` (imports methods).
Done (2026-12-12): `methods.acf` (McQuillan, Aigrain & Mazeh 2013: rotation.acf at lag = each trial period, 0 in
the lobe about lag 0 — before the ACF first turns negative — and beyond the longest lag; best rotation.acf_period's
pick when in range, else the grid maximum) and `methods.falc` (Harris et al. 1989: falc.spectrum with 4 harmonics
and a zero point per band when the step has point_bands, else one set; power the rms scaled to 0..1, 1 at the
lowest; the shortest period within 3 % of the best rms, as k · P fits as well) in the step's choice, its help and the
chooser; multiband (already in both) refuses a light curve without two bands by its message template. Bib entries
mcquillan2013 and harris1989 checked against Crossref. **Found:** the ACF cannot see a period from nightly data (the
lags far from whole days have no overlapping points): its help says continuous data. Tests:
`test_falc_and_acf_find_a_sine` (FALC: 250 points on 30 nights; ACF: 250 points round the clock over 30 d),
`test_acf_on_a_spotted_star`, `test_the_step_runs_acf_falc_and_refuses_multiband_without_bands` in
tests/test_period_methods.py.
- **Read first (the papers, not other programs' code):** Lomb 1976; Scargle 1982; Zechmeister & Kürster 2009 (A&A
  496, 577: generalised LS with floating mean and weights); Ferraz-Mello 1981 (AJ 86, 619: DCDFT); Deeming 1975;
  Schwarzenberg-Czerny 1989 (ANOVA) and 1996 (ApJ 460, L107: multi-harmonic AoV with orthogonal polynomials);
  Stellingwerf 1978 (PDM) and 2011 (PDM2); Lafler & Kinman 1965; Dworetsky 1983; Renson 1978; Clarke 2002 (string
  lengths for multi-band data); Jurkevich 1971; Graham et al. 2013 (MNRAS 434, 2629: conditional entropy);
  Kovács, Zucker & Mazeh 2002 (BLS); Hippke & Heller 2019 (A&A 623, A39: TLS — the search statistic, the default
  transit shape with limb darkening, the duration grid, SDE); Harris et al. 1989 (Icarus 77, 171: FALC); Roberts,
  Lehár & Dreher 1987 (CLEAN); Foster 1995 (AJ 109, 1889: CLEANest); McQuillan, Aigrain & Mazeh 2013 (ACF for
  rotation); VanderPlas & Ivezić 2015 (ApJ 812, 18: multi-band periodogram); VanderPlas 2018 (ApJS 236, 16:
  "Understanding the Lomb–Scargle periodogram" — the practical guide for grids, windows, aliases, FAP).
- **Ours now:** LS, BLS, PDM, ANOVA, DFT, CLEAN.
- **Build:**
  1. `timeseries/methods/` one module per method with the common signature `power(lc, freqs, **options) →
     PeriodogramResult(freq, power, statistic_name, higher_is_better, options, peaks)`: `gls` (floating mean,
     weights, n harmonics), `dcdft`, `dft` (amplitude spectrum in the data's unit), `aov` (phase bins), `aovmh`
     (multi-harmonic), `pdm`, `pdm2` (binless), `string_length` (Lafler–Kinman, Dworetsky, Renson, Clarke
     multi-band), `jurkevich`, `conditional_entropy`, `bls`, `tls`, `falc` (Fourier order m with one zero point per
     night / set, the F-test for the order), `acf` (period from the first peaks of the autocorrelation of evenly
     resampled data), `multiband` (shared-phase model with per-band terms), `clean`, `cleanest`.
  2. The frequency grid: automatic from the data span T and an oversampling factor (default 5 per 1/T for
     sinusoidal methods; for BLS / TLS the optimal uniform-in-duty-cycle grid of Ofir 2014); range from a pseudo-
     Nyquist (median cadence, with the note that uneven sampling allows higher) to 1/T; "budget" guard (have) with a
     clear message and the GPU offer.
  3. A method chooser that explains: a table in the Help panel and one line under the choice ("Eclipsing binary →
     AoV multi-harmonic or PDM; shallow transit → TLS; pulsator → GLS / DFT; sparse survey data → conditional
     entropy or multi-band; asteroid → FALC"); "Compare methods" runs a chosen set and overlays the normalised
     periodograms with a table of each method's best period.
  4. Native CPU kernels (ARC-9, threaded) for the fold statistics (`pdm`, `aov`, `aovmh`, `string_length`,
     `conditional_entropy`, `tls`) and GPU twins through `compute` for `gls` (direct sums), `dft`, `pdm` (have),
     `aov`, `conditional_entropy`, `bls` (have), `tls`; all with NumPy reference twins and equality tests; the fast
     O(N log N) LS of Astropy stays the default path for evenly spaced-like data.
  5. Step `timeseries.periodogram(method, …)` replaces the per-method steps (old step ids kept as wrappers).
- **Accept:**
  1. Each method against an independent statement of its formula on small data (tests) and against a reference
     implementation where one exists (Astropy LS and BLS; the reference TLS package run beside ours: same best
     period and SDE within 2 % on the TESS planet host; Period04's or the published table for the δ Scuti set).
  2. Recovery tests: sinusoid, saw-tooth (RR Lyrae-like), Algol-type eclipses, W UMa, shallow transit (depth = 1σ
     per point, 3 transits), each with realistic gaps: the methods advised for each recover the period in ≥ 95 % of
     100 realisations.
  3. Budgets: 10^5 points × 10^5 frequencies: GLS < 3 s (fast path), PDM / AoV / CE < 10 s native on 4 cores, < 2 s
     GPU; TLS on a 27-day TESS sector at 2 minutes < 60 s CPU, < 10 s GPU.
- **Files:** `timeseries/methods/*.py`, `native/src/fold.rs`, `compute/*.py`, steps, tests, guide 07 and 13.

### PER-4. Is the peak real? Significance, window, aliases, errors  (P1)
**partial** — done (2026-11-12): `timeseries/significance.py`: `peak_table` (the highest local peaks, each noted when
it follows from a higher one: alias by k × 1 d⁻¹ or 1 yr⁻¹ including the reflection at zero, harmonic, subharmonic),
`fap_baluev` (Astropy's Baluev bound over the searched range), `fap_shuffled` (values shuffled among the times, any
method), `frequency_error` (Montgomery & O'Donoghue 1999), `verdict` (the top peak in words); `timeseries.period`
returns `peaks` and, for LS-type power, `fap`. Tests: nightly sampling with P = 0.3719 d at S/N 1 per point: the
daily aliases labelled and the true peak first in ≥ 90 % (20 of 20 measured); pure noise: the analytic 1 % level
exceeded in 1.25 % of 400 realisations; shuffled and analytic FAP within a factor 2 near 1 %; M&O's error within
20 % of the scatter of 200 fitted frequencies. Left: SDE for TLS, MCMC frequency errors, the shuffled FAP in the window (no step option yet), the Baran & Koen S/N and the SDE
in the window. Done (2026-12-09): the peak table and verdict in the window: `ui/lightcurve_fold.peak_table`
gains the engine's note column (`peak_note`; `timeseries.period` lists the notes of all 10 rows), `peak_verdict`
under the best period (Baluev FAP for LS-type, the alias note); templates in `ui/period_messages.py`. Test:
`tests/test_period_verdict.py` (nightly sinusoid: FAP < 1e-10, "alias by 1 d⁻¹ of peak 1" in the table).
Done (2026-12-10): `significance.window_peaks` (the highest peaks of the spectral window on the search grid: the
sampling's own 1 d⁻¹, 1 yr⁻¹, gaps); "Show the spectral window" on the Period search plot's toolbar
(`ui/period_window.py`: window(|f − f_best|) scaled to the best peak, a comparison-colour line named with the three
highest window peaks); the S/N of the peak table (`significance.peak_snrs`, Lomb–Scargle / GLS) checked. Tests:
`tests/test_spectral_window.py` (nightly sampling: the window's top peak within 1/T of 1 d⁻¹; the overlay peaks at
the best frequency at its height; a sinusoid at S/N 8: the mean of 10 within 20 %; pure noise: ≤ 2 of 50 pass 4).
Done (2026-12-12): three engine pieces, each from its paper (fetched: arXiv 2106.09718, astro-ph/0206099).
(a) The second S/N criterion, Baran & Koen 2021 (AcA 71, 113), reported per peak beside Breger's (which is
unchanged; no rule combines the two): amplitude spectrum S(ν) = 2 |Σ (y_t − ȳ) e^(−2πiνt)| / N_p (their Eq. 1–2,
`fourier.dft`); the S/N of a peak is S(ν_peak) over the median of S on the searched grid (their U, Eq. A5); the
threshold at false-alarm probability p is u_p = (2c/√π) {μ ln N − σ ln[−ln(1 − p)]}^½ with μ = 1.05, σ = 1.04
(Koen 2015, their Eq. A1) and c = √(π / (4 ln 2)) = 1.0645 (Eq. A6), i.e. 1.201 {1.05 ln N − 1.04 ln[−ln(1 − p)]}^½
(Eq. 5), p = 0.001 as theirs. For a search over part of (0, ν_Nyq] they replace N_p by N_eff = N_p · (searched
range / ν_Nyq) (§4); with ν_Nyq = 0.5 / Δt and T = N_p Δt that is N_eff = 2 T (f_max − f_min), used here because
uneven data have no single Δt (it reproduces their example: 27 d, 5–21 d⁻¹ → 864, threshold 4.54; a longer T at
the same N raises it, as their sector gaps do). Their caveats hold: the threshold is for the highest peak of one
spectrum, not for residuals after prewhitening. `significance.bk_threshold`, `significance.peak_snrs_bk`;
`timeseries.period` returns `peak_snr_bk` {snr per listed peak, threshold} for LS-type power. (b) SDE (Kovács,
Zucker & Mazeh 2002, A&A 391, 369, Eq. 6): SDE = (SR_peak − ⟨SR⟩) / sd(SR) over the frequency band tested;
`significance.sde`; Astropy's BLS power is the log-likelihood ½ ivar_in (ȳ_out − ȳ_in)², which is ∝ SR² up to the
factor (1 − r) of the in-transit weight share r (small for transits), so `timeseries.period` (method bls) returns
`sde` of √power. (c) `significance.frequency_error_bootstrap`: the points resampled with replacement n times
(200, seeded), the frequency refitted from the peak each time (`frequency.improve_all`, weights 1/err²), σ of the
refits. Tests: `tests/test_significance.py` (u_0.001 = 5.03 at N = 19440 and 4.54 at 864 as their Table 1 / §4;
pure noise, evenly sampled: the 5 % threshold exceeded in 5 ± 3.5 % of 300 realisations (6.7 %); SDE formula on a
tiny spectrum, noise's BLS SDE below 6 and a transit's above; the bootstrap σ within 25 % of the scatter over 200
realisations (1.17 ×)),
`tests/test_period.py` (`sde` and `peak_snr_bk` in the step's output).
Done (2026-12-12), items 4 and 6: `significance.local_noise` (the running median of a spectrum over ±width_dex/2 in
log frequency, width 0.1 dex: our choice; medians at centres 0.01 dex apart, interpolated),
`significance.peak_snrs_local` (the amplitude spectrum at each listed peak over `local_noise` of the residual amplitude spectrum,
the top peak's sinusoid removed); `timeseries.period` returns `peak_snr_local` beside `peak_snr` for LS-type power.
`period_warnings`' "fewer than two cycles" (which also covers a span too short for the range) is appended to the note
of each listed peak whose period exceeds half the span (`photometry/steps.FEW_CYCLES`, template in
`ui/period_messages.py`); the `warnings` output stays. "Period near the sampling" has no check in `period_warnings`
(the sampling's aliases are already notes), so none was added. Tests: `tests/test_significance.py` (random walk +
white noise + a sinusoid at 5 d⁻¹: the local level at 0.05 d⁻¹ > 3 × that at 5 d⁻¹; the sinusoid's local S/N > 4;
the low-frequency bumps with Breger S/N > 4 below 4), `tests/test_period.py` (`peak_snr_local` and the notes).
- **Read first:** Baluev 2008 (MNRAS 385, 1279: analytic false-alarm bound); VanderPlas 2018 §7 (window, aliases,
  failure modes); Breger et al. 1993 (A&A 271, 482: S/N ≥ 4), Baran & Koen 2021 (AcA 71, 113: thresholds for TESS
  lengths); Montgomery & O'Donoghue 1999 (DSSN 13, 28: errors of f, A, φ), Kovács 1981 (period error); Loumos &
  Deeming 1978 (resolution 1.5/T); Eyer & Bartholdi 1999 (Nyquist for uneven sampling); Schwarzenberg-Czerny 1991
  (correlated noise factor).
- **Build:**
  1. For every periodogram: the spectral window centred on the highest peak (overlay), the list of alias families
     of each peak (f ± k × 1 d⁻¹, ± 1 yr⁻¹, ± the sampling's own window peaks found numerically, harmonics f/2, 2f,
     f/3, 3f) marked on the plot and noted in the peak table ("alias of peak 1 by 1 d⁻¹").
  2. Significance per method: analytic FAP (Baluev) for LS-type; bootstrap / permutation FAP for any method (N
     shuffles in batch on the GPU or threads, with the 10 %, 1 %, 0.1 % levels drawn); S/N of a DFT peak from the
     residual spectrum's mean amplitude in a box (have `noise_at`) with the criterion line selectable (4.0, 3.5 for
     combinations, the Baran & Koen value for the data length); SDE and SNR for BLS / TLS with the usual thresholds
     (SDE ≥ 9 for TLS, ≥ 7 BLS) and odd / even depth difference, the secondary-eclipse depth at phase 0.5 and the
     number of transits.
  3. Period / frequency error: analytic (M&O 1999 with the correlated-noise factor), from the peak width and S/N
     (Kovács), by bootstrap, and by MCMC of the harmonic model; shown side by side; the largest reported.
  4. Red-noise aware levels: the periodogram of the residuals smoothed in log frequency as the local noise (for
     space data with granulation / spots).
  5. The peak table (Inspector): rank, frequency, period, power or amplitude, S/N, FAP, notes (alias / harmonic /
     combination of …), tick "accept"; a verdict line for the top peak in words ("significant (FAP < 0.1 %), not an
     alias of the sampling; its double is also plausible: check the folded curve — eclipses?").
  6. The honest warnings of `period_warnings` (span too short, fewer than two cycles, period near the sampling) move
     into this framework as notes.
- **Accept:** pure noise: the 1 % FAP level is exceeded in 0.5–2 % of 2000 realisations for GLS, PDM, AoV, CE;
  analytic and bootstrap FAP agree within a factor 2 at 1 %; ground-based-like sampling with a true period of
  0.3719 d: the daily alias family is labelled and the true peak is ranked first in ≥ 90 % at S/N 10; frequency
  errors from M&O match the scatter of fitted frequencies over 500 realisations within 20 %.
- **Files:** `timeseries/significance.py`, `timeseries/aliases.py`, UI peak table, tests, guide 13.

### PER-5. Folding and refining  (P1)
**partial** — done (2026-11-12), the engine: `timeseries/fold.py`: `binned` (median per phase bin with its error),
`refine` (a mean and n harmonics with the frequency free, by least squares about the middle of the data; error from
the covariance scaled by χ²ᵣ), `eclipses` (both minima of a folded binary: phases, depths below maximum light,
widths at half depth, e cos ω ≈ π/2 (φ_II − 0.5)), `p_or_2p` (folded on 2P, odd and even minima: a depth difference
beyond 3 σ makes 2P the orbital period). Tests: 20 refinements of a W UMa with nightly gaps, pulls with σ 0.6–1.5;
a W UMa that GLS finds at half its period gets its orbital period back (z ≈ 9), equal minima keep the half; an
eccentric Algol's depths, widths and secondary phase. Left: the fold panel (slider, keys, colours by cycle), T0
choices, "P or 2P?" in the window, "Send to O−C / Models / Exoplanets", the 10⁶-point refolding speed. Done
(2026-12-09): "Refine period" on the Fold stage (`ui/lightcurve_fold.refine_text`): the period refined with its error
and both minima's phases, depths and e cos ω (`fold.eclipses`), folded on the refined period; `fold.harmonics_by_bic`
picks the number of harmonics (`refine(n_harmonics=None)`): 4 harmonics on a sinusoid in nightly data gave pulls with
σ ≈ 1.6, BIC gives 0.69 within 1σ over 100 seeds. Test: `tests/test_period_verdict.py` (≥ 10 of 20 within 1σ,
≥ 18 within 2.5σ; the page refines and folds). Done (2026-12-10): the fold panel (`ui/fold_controls.py`): a period
slider of ± 50 resolution elements (`resolution_step`, P² / T) refolding live on at most 20 000 points (every k-th,
`PeriodPage._plot_phase(stride)`) and on all of them on release; keys ← → one element, Shift a tenth, Ctrl the
neighbouring peak (was ← →), `2` / `H` / `3` × 2, ÷ 2, × 3 ("thirds" read as three times the period: a harmonic
found at P/3) (`fold_key`); colour by set / band or cycle number (`folded_series`, the plot's `values` with a colour
bar); T0 choices (`t0_choice`): faintest point, the primary minimum (`fold.eclipses`), the binned maximum, typed;
"P or 2P?" (`p_or_2p_text`: the odd / even depth difference and its σ) and "Use 2P". Test:
`tests/test_fold_controls.py`. Done (2026-12-10): "Send to" on the Fold stage (`ui/fold_send.py`: `add_send_button`,
`send`, `connect`), enabled while there is a fold: O−C gets the period and T0 (and the star's name when the curve is a
download of the name typed); Models and Exoplanets get the light curve as the page holds it (a CSV by `save_csv` in
`sent/` beside the settings) with the period and T0 in their own fields (Exoplanets keeps 7 / 6 decimals; it refuses
magnitudes). The period's error is not sent: no target has a field for it. Test: `tests/ui/test_fold_send.py`.
Left: the 10⁶-point speed check.
- **Ours now:** `timeseries/period.fold`, the folded plot of the Period search tab (`ui/period_page.py`, `ui/workspaces.fold_phase`).
- **Build:** the folded plot: phase −0.25 … 1.25 (or 0 … 2), points coloured by set / band / time (cycle number as
  a colour scale to see period error as a drift), binned median with error bars, optional harmonic model; a period
  slider and keys (← → by one resolution element / 10; `2` double, `H` half, `3` thirds) with the plot updating
  live; T0 choices: time of minimum (by OC-2 on the folded curve), of maximum, or typed; "Refine": local maximum of
  the chosen statistic on a fine grid + harmonic-fit refinement, with the error (PER-4.3); eclipsing-binary help:
  primary and secondary depths, their phase difference (→ e cos ω), widths, and the test "P or 2P?" (odd / even
  depth difference with its significance); outputs: ephemeris line, the folded curve as a file, "Send to O−C",
  "Send to Models / Exoplanets" with the starting values measured here.
- **Accept:** dragging the slider refolds 10^6 points at ≥ 20 fps (phase computed in the view on decimated data,
  exact on release); on the W UMa set the P-or-2P test picks the orbital period; refined periods of the recovery
  tests are within 1σ of the truth.
- **Files:** `timeseries/fold.py`, UI fold panel, tests.

### PER-6. Frequency analysis as Period04, and beyond  (P1)
**partial** — done (2026-11-12), the engine: `timeseries/frequency.py`: terms with f / A / φ fit flags and
relations (Σ n_j f_j of independent terms: computed, not fitted, their errors propagated); `improve_all`
(Levenberg–Marquardt on the normal equations with the analytic Jacobian, weights, covariance errors; 50 terms on
10⁵ points in 1.6 s here, a case in tools/speed.py — MINPACK's QR without BLAS took 10 s); `identify` (simplest
combination of up to three stronger independent terms, |n| ≤ 3, within 1.5/T or 4 σ of the propagated errors;
unresolved pairs): every injected combination found and a false one in under 5 % of 200 realisations;
`analytic_errors` (M&O 1999 with Schwarzenberg-Czerny's √D from the residual runs), `monte_carlo_errors` (model +
shuffled residuals, threads): within 25 % of each other and of the covariance on white noise; `variations`
(amplitude and phase per subset with errors). Also: `time_shift` (the orbit's light-travel time delaying every
pulsation, fitted with the terms: a 100 s light-time orbit recovered to a few seconds from a start 30 % off) and
`to_table` (c/d or µHz, amplitude units, relations as text, t_ref in the meta; ECSV and LaTeX). Left: the δ Scuti
campaign check, the interface (items 1–2, 6), the native DFT (item 8).
- **Read first:** Period04 manual (Fourier and Fit modules; "Improve all", "Calculate amplitude / phase
  variations", "Periodic time shift"); Lenz & Breger 2005; Breger et al. 1999 (combination frequencies); Pápics
  2012 (identification of combinations and harmonics by resolution); Kurtz et al. 2015 (the fσ / TESS practices);
  Shibahashi & Kurtz 2012 (frequency modulation by binary motion).
- **Ours now:** `fourier.prewhiten` (automatic loop to an S/N stop), `fourier_fit`, `noise_at`, the Frequency
  analysis tab.
- **Build:**
  1. The frequency list as the heart of the Frequencies stage (kit `TableView`, editable): id (F1 …), frequency,
     amplitude, phase, their errors, S/N, "fit" ticks per column (f / A / φ free or fixed), relation (independent |
     `2 F1` | `F1 + F2` | `F3 − F1` | typed expression — the frequency is then computed, not fitted), note.
  2. Loop by hand (Period04's way): compute the spectrum of the residuals → click a peak (or "Take the highest")
     → it is added → "Improve all" (non-linear least squares of all free parameters at once; Levenberg–Marquardt
     with analytic Jacobian; weights) → the residual spectrum redraws. And automatic: "Run until S/N < limit" (have)
     with a cap on the number and a stop when the improvement of BIC ends.
  3. Automatic identification after each improvement: harmonics and combinations (orders up to 3 terms, coefficients
     |n| ≤ 3) of stronger independent frequencies within the resolution 1.5/T (and the error bars) are proposed in
     the Relation column for the user to accept; frequencies closer than the resolution are flagged "unresolved".
  4. Errors: analytic (M&O 1999, with the correlated-noise factor from the residuals' autocorrelation), from the
     covariance of the fit, and Monte Carlo (N simulated data sets with the fitted model + shuffled residuals, in
     threads) — the three in the table on request.
  5. Subsets: by set, band, night, or ranges; zero point per subset fitted with the model; **amplitude and phase
     variation**: the same frequencies fitted per subset with A and / or φ free (table and plot A(t), φ(t));
     **periodic time shift**: an orbital light-time term (P_orb, a sin i / c, e, ω, T) applied to all pulsation
     phases and fitted (binary pulsators).
  6. Views: amplitude spectrum (original, residual, significance curve = 4 × noise), spectral window, the fit over
     the data (zoomable), residuals, phase plot of any single frequency with the others removed.
  7. Units: frequency c/d and µHz; amplitude mmag, ppt, ppm; phase in cycles (0–1) of sine with the reference time
     stated; exports of the table (LaTeX, ECSV), the model, the prewhitened curve.
  8. Scale: 10^6 points, 200 frequencies: "Improve all" with the native kernel for the design matrix and the DFT.
- **Accept:** the δ Scuti campaign's published frequencies (the first 15) are reproduced within their published
  errors and Period04's values within 1e-6 c/d where Period04's output is available as a stored table; combination
  identification finds every injected combination in a synthetic three-mode signal and proposes no false one in
  95 % of 200 realisations; Monte Carlo and analytic errors agree within 25 % on white noise; "Improve all" for 50
  frequencies on 10^5 points < 2 s; a residual DFT of 10^5 × 10^5 < 3 s (GPU < 1 s).
- **Files:** `timeseries/frequency.py` (from `fourier.py`), `native/src/dft.rs`, `compute/dft.py`, UI frequencies
  panel, tests, guide 07.

### PER-7. Data from the missions, handled as lightkurve does  (P1)
**partial** — done (2026-12-09): `timeseries/archive.py`: `QUALITY_BITMASKS` (none / default / hard, the bits of
lightkurve 2.6.0's `TessQualityFlags` / `KeplerQualityFlags`, MIT), `read_mission_lc(path, flux, quality)` (PDCSAP /
SAP; divided by the median of the kept fluxes as `normalize()`; CROWDSAP / FLFRCSAP read, `low_fraction_warnings`
below 0.8), `join` (stitch: concatenated, sorted; crowding and warnings carried), `product_table` (author, exposure,
sector of each light curve MAST has; `services/mast.with_obs` adds t_exptime / sequence_number by obs_id as
lightkurve's search does), `download(chosen=…)`; step `timeseries.mission_products`, `timeseries.mission_lc` takes
quality and products; `ui/mission_products.py`: `ProductsDialog` (one per sector, flux, flags) behind the period
page's Choose button, the crowding line under the light curve. Tests (`tests/test_archive.py`):
`test_quality_masks_are_lightkurves`, `test_quality_choice_flux_column_and_crowding`,
`test_stitch_equals_lightkurves_rule` (synthetic files, 1e-6), `test_product_table_and_a_chosen_product_per_sector`
(a recorded answer), `test_products_dialog_ticks_one_per_sector`. Left: the W UMa reference made with lightkurve
itself, momentum-dump and scattered-light shading, "Make my own from the pixels" (PHO-32), the smearing note, the
Kepler quarter from the description when MAST leaves sequence_number empty, the move to `timeseries/missions.py`.
- **Ours now:** `timeseries/archive.py` (`read_mission_lc`, `join`, `download`: PDCSAP / SAP, quality ≠ 0 dropped, sectors joined).
- **Build:** in the Data stage for TESS / Kepler / K2: the choice of product per sector (author SPOC 120 s / 20 s,
  TESS-SPOC FFI, QLP, and others on MAST) with a table of what exists; flux column choice (PDCSAP default, SAP);
  quality bitmask (default / hard / none); per-sector normalisation and stitching; crowding and flux-fraction
  values shown (CROWDSAP, FLFRCSAP) with a warning below 0.8; momentum-dump and scattered-light intervals shaded
  on the plot; "Make my own from the pixels" opens PHO-32; exposure-time smearing noted for folding of short
  periods (30-minute cadence).
- **Accept:** for the W UMa set the stitched curve equals lightkurve's `stitch()` of the same files within 1e-6
  relative (reference stored); the product table for a recorded target lists what MAST has.
- **Depends on:** PER-1.
- **Files:** `services/mast.py`, `timeseries/missions.py` (from `archive.py`, re-exported), `ui/lightcurves/panels/data.py`, `tests/test_missions.py`

### PER-8. GPU and native speed for search and significance  (P1)
**open**
- **Build:** the kernels of PER-3.4 and the batch FAP of PER-4.2; `tools/speed.py` cases for each; chunking by the
  adapter's limits; the phase precision trick already used for PDM (float64 phase reference per chunk on the CPU,
  small residual on the GPU) applied to all GPU fold kernels; the owner's RTX 4050 measurements written here and in
  `compute/thresholds.json` (ARC-10).
- **Accept:** GPU = CPU within the documented tolerance for every kernel (tests under the software adapter); the
  budgets of PER-3; "auto" picks the faster path at the measured sizes.
- **Files:** `native/src/{fold,dft}.rs`, `compute/{gls,dft,aov,entropy,tls,permutation}.py`, `compute/thresholds.json`, `tests/test_compute.py`, `tools/speed.py`

### PER-9. Time–frequency analysis  (P2)
**partial** — done (2026-11-12): `timeseries/timefreq.py`: Foster's WWZ (Z, amplitude, N_eff; masked where the
effective or the absolute weight is below a minimum — N_eff alone counted far points across a gap), `ridge` (the
peak frequency per time, parabola-refined). Tests: a 300 → 330 d chirp traced within 2 %; a switch from 1.0 to
1.3 c/d seen on either side of a gap that stays empty. Done (2026-12-10): `timefreq.sliding_gls` (Astropy's GLS in
windows `step` apart, NaN below min_points); the step `timeseries.timefreq` (WWZ or sliding GLS: map, ridge, notes;
JSON with NaN as None); the Light curves window's Time–frequency tab (`ui/timefreq_tab.py`: light curve over the map
on a shared time axis, colour bar, ridge), drawn by a new plot kind "image" (`ui/plot/image_item.py`, publish's
pcolormesh). Tests: `tests/test_timefreq_map.py` (a 1.0 → 1.3 c/d switch traced within one frequency step on each
side, sparse windows NaN, the step's JSON for both methods, the tab's two panels). Left: the native / GPU twin for
the 5 s target (NumPy: 2.5 s for a quarter of the grid), the Mira set.
- **Read first:** Foster 1996 (AJ 112, 1709: the weighted wavelet Z-transform, constant c and its meaning);
  Templeton 2004 (JAAVSO 32, 41); lightkurve's sliding periodograms.
- **Build:** `timeseries/timefreq.py`: WWZ (frequency × time grid; Z statistic and the amplitude; decay constant
  choice with its trade-off explained; edge and gap masking by the effective number of points); sliding-window GLS /
  DFT ("dynamic spectrum"); a ridge tracer (period against time with errors); image plot with the time axis shared
  with the light curve; GPU twin for WWZ.
- **Accept:** a synthetic chirp (period drifting 300 → 330 d) is traced within 2 %; a mode switching between two
  frequencies is shown at the right epoch; the Mira AAVSO set shows its known period change; WWZ 5000 points × 200
  frequencies × 200 times < 5 s CPU.
- **Files:** `timeseries/timefreq.py`, `compute/wwz.py`, `ui/lightcurves/panels/timefreq.py`, `tests/test_timefreq.py`

### PER-10. Shapes and classes: Fourier parameters and a suggested type  (P2)
**partial** — done (2026-11-12): `timeseries/shape.py`: the Fourier decomposition of the folded curve (sine series,
order by BIC), R_k1 and φ_k1 with errors propagated from the covariance (inside 1σ in 60–76 % of 200 realisations),
the rise time and the skewness of the fitted curve. RRab metallicity done (2026-12-12): `shape.rrab_metallicity` —
Jurcsik & Kovács 1996 (A&A 312, 111) Eq. (3) [Fe/H] = −5.038 − 5.394 P + 1.345 φ31 (φ31 of the sine series in V,
Kovács & Zsoldos 1995 Eq. 1, the series of `decompose`; each φ_k1 the value nearest the sample mean, ⟨φ31⟩ = 5.1),
its error from Eqs. (4)–(5), and the compatibility condition (Eq. 6 D_F with the Table 6 interrelations, D_m < 3,
order ≥ 6). Step `timeseries.fourier_shape` (2026-12-12, `timeseries/steps.py:fourier_shape_step`, output
`fourier_shape`): the curve folded at the given period, the order, A₀, amplitudes, R_k1 and φ_k1 with errors, rise
time, skewness and `rrab_metallicity` (the output's label: valid only for RRab stars in V);
`tests/test_lc_analysis_steps.py::test_fourier_shape_step`. Tests
`test_rrab_metallicity_reproduces_jurcsik_kovacs_table_8` (RZ Cet, RX Leo, W Tuc from their CDS table → Table 8's
[Fe/H] within 0.01, D_m within 0.1), `test_rrab_metallicity_of_a_fitted_curve`, `test_a_sinusoid_is_not_an_rrab`.
Left: the class boundaries with citations and the suggestion (classify.py), the colour–magnitude position, the 30
stored curves.
- **Ours now:** `fourier.fourier_fit`, `fourier.times_of_maximum`; no Fourier parameters (R21, φ21) and no class suggestion.
- **Read first:** Simon & Lee 1981 (ApJ 248, 291: R21, φ21, …); Deb & Singh 2009 (A&A 507, 1729); Jurcsik & Kovács
  1996 ([Fe/H] from φ31, with its validity conditions); Gaia DR3 variability classification papers (Rimoldini et
  al. 2023) for the features that separate classes.
- **Build:** Fourier decomposition of the folded curve (order by BIC): amplitudes, R_k1, φ_k1 with errors; rise
  time, skewness, amplitude; eclipse parameters (PER-5); with Gaia colour and absolute magnitude (parallax) a
  position in the colour–magnitude diagram; a **suggested** class from published boundaries (period, amplitude,
  R21, φ21, φ31, colour, M_G) with the features shown beside the published ranges and the cross-match to VSX / Gaia
  classes — never a silent label; RRab metallicity estimate only inside the published validity ("Dm" criterion).
- **Accept:** on 30 stored survey curves of known class (RRab, RRc, DCEP, DSCT, EA, EB, EW, Mira) the suggestion
  matches the catalogue in ≥ 85 %, and where it differs the table shows which feature disagrees.
- **Files:** `timeseries/shape.py`, `timeseries/classify.py`, `resources/data/class_boundaries.toml` (with citations), `tests/test_lc_shape.py`

### PER-11. Asteroid rotation: FALC and multi-night zero points  (P2)
**partial** — done (2026-11-12): `timeseries/falc.py`: Harris et al.'s FALC (Fourier series in rotational phase and
a zero point per night, linear at each trial period; the RMS spectrum, refined), the order by successive F-tests
(the highest significant harmonic: a missing one does not stop it), the composite amplitude. Test: three nights with
±0.05 mag offsets give a 5.3 h double-peaked rotation within 0.2 %, its amplitude and the offsets. Left: the ALCDEF
export, the light-time check, the asteroid set, the panel.
- **Build:** on PER-3's `falc`: nights as sets with free zero points (or fixed from calibrated magnitudes, PHO-21),
  Fourier order by F-test, the period spectrum (RMS against period), the composite light curve with amplitude and
  the usual plot style, double-peaked assumption explained (P vs P/2), export to ALCDEF with the result fields;
  light-time correction check.
- **Accept:** the asteroid set's published period is recovered within its error; synthetic three-night data with
  zero-point errors of 0.05 mag recover the period.
- **Files:** `timeseries/methods/falc.py`, `ui/lightcurves/panels/asteroid.py`, `tests/test_falc.py`

### PER-12. Injection and detection limits  (P2)
**partial** — done (2026-11-12): `timeseries/injection.py`: `recovery` (signals injected over a period × amplitude
grid into given data, any search, recovered within half the frequency resolution — a relative period tolerance
missed long periods — aliases optional for eclipses; threads), `gls_half_amplitude` (the analytic 50 % level).
Tests: the measured 50 % amplitudes of two periods within 20 % of the analytic one. Done (2026-12-10): shapes
`transit` (a box, minima.py's trapezoid with no ingress, duration 0.05 of the period by default) and `eclipse` (the
secondary half as deep at phase 0.5; P/2 and 2P count), `recovery(shape=…)`; `detection_map` (the JSON grid, searched
with the period window's Lomb–Scargle or BLS) and `limit_curve` (the 50 / 90 % contour per period); step
`timeseries.detection_limits`; Light curves → Search → Detection limits… (`ui/detection_limits.py`). Tests:
`test_deep_dips_are_found_and_shallow_ones_are_not`, `test_the_map_grows_with_the_amplitude_and_its_contour_is_ordered`,
`tests/test_detection_limits.py`. Left: the GPU batch and its 2-minute target (BLS takes ~0.8 s per injection).
- **Build:** "What could I have detected?": inject sinusoids / transits / eclipses of given shape over a grid of
  periods and amplitudes into the residuals (or the cleaned data), run the chosen search, and map the recovery
  fraction; a contour plot of 50 % and 90 % detection; batch on the GPU.
- **Accept:** on white noise the 50 % contour follows the analytic expectation for GLS within 20 %; a 30 × 30 grid
  with 20 injections each finishes in < 2 min on the GPU-less reference machine for 20 000 points.
- **Files:** `timeseries/injection.py`, `ui/lightcurves/panels/limits.py`, `tests/test_injection.py`

### PER-13. Multi-band and sparse survey data together  (P2)
**partial** — done (2026-11-12): `methods.multiband` (VanderPlas & Ivezić 2015: a mean per band, shared harmonics
and each band's own, through the same coarse-to-fine search as the other methods): two sparse bands of an RRab with
different means and amplitudes give the period within 1e-4. Done (2026-12-10): the stacked folded plot,
`ui/fold_bands.py` (`set_bands`, `stacked_figure`, `stacked_fold`): the Fold stage's "Bands stacked" draws one
folded panel per band on a shared phase axis, each with its own y range, at the fold's period and T0; one band
disables it (`tests/test_fold_bands.py`). Done (2026-12-10): several bands on the page and searched jointly:
`surveys.to_light_curve(band="all")` (`_all_bands`: every band with ≥ 3 measured points, each normalised on its own,
joined in time order, "bands" a label per point); a loaded survey file and a downloaded ZTF / AAVSO curve use it,
`period_compare.take_bands` puts the labels on the page and chooses "multiband", a ninth method of
`timeseries.period` (input `point_bands`; fewer than two bands refused, said on the page); Compare methods adds the
multiband row only with bands (`tests/test_multiband_load.py`). Left: the survey readers' cleaning presets, the
stored RR Lyrae set's alias check.
- **Build:** on PER-3's `multiband` and Clarke's string length: joint period search over g / r (ZTF), V / g
  (ASAS-SN), G / BP / RP (Gaia), o / c (ATLAS) with per-band amplitudes and means; the folded plot stacked by band;
  survey-specific cleaning presets (ASAS-SN camera offsets as sets; ZTF `catflags`; ATLAS error cuts) applied by
  the readers and listed in the Clean history.
- **Accept:** the sparse RR Lyrae set gives the catalogue period from the joint search where each single band
  alone gives an alias in at least one (asserted on the stored data).
- **Files:** `timeseries/methods/multiband.py`, `services/lc_{ztf,asassn,atlas,gaia}.py` (cleaning presets), `tests/test_multiband.py`

### PER-14. Solar-like and classical pulsators: seismology basics  (P3)
**partial** — done (2026-11-12): `timeseries/seismology.py`: the power density spectrum in ppm² µHz⁻¹ (Parseval
normalised), the background divided out by a running median in log frequency, νmax from the smoothed excess, Δν
from the spectrum's autocorrelation near Stello et al.'s expectation, the scaling relations with Huber et al.
2011's solar values: a synthetic red giant's νmax = 100 µHz and Δν = 9 µHz within 3 %. Done (2026-12-12): the
background fit `seismology.fit_background` / `background_model` — Kallinger et al. 2014 (A&A 570, A41) Eq. 2,
P(ν) = Pn + η(ν)² [Σᵢ ξ aᵢ²/bᵢ / (1 + (ν/bᵢ)^cᵢ) + Pg exp(−(ν − νmax)² / 2σ²)], with cᵢ = 4, ξ = 2√2/π (below Eq. 2),
the white noise Pn only (Eq. 3's coloured term left out) and η = 1 (Eq. 1's sinc(πν / 2νnq) sampling damping not
applied); maximum likelihood for a χ²₂ spectrum, S = Σ ln M + P/M (Anderson et al. 1990, ApJ 364, 699, Eqs. 9–11),
L-BFGS-B within Kallinger et al.'s §4.4 ranges (νmax ± 10 %, bᵢ in 0.1–0.7 and 0.7–2 νmax, a third in 0.01–0.3,
aᵢ below the rms, Pg below half the highest power, σ in 0.05–0.3 νmax), starting at Table 2's b₁ = 0.317 νmax^0.970,
b₂ = 0.948 νmax^0.992, a = 3382 νmax^−0.609 around `numax`; errors from the inverse Hessian of S (NaN where not
finite): test_background_fit_recovers_a_known_background (within 3σ, b within 10 %),
test_background_fit_of_white_noise_finds_no_component. Step `timeseries.seismology` (2026-12-12,
`timeseries/steps.py:seismology_step`, output `seismology`): the PSD (freq, psd), νmax, Δν, the scaling-relation mass
and radius with the given Teff (left out with a note without it), and `fit_background` (param, on by default; NaN
errors as None); `tests/test_lc_analysis_steps.py::test_seismology_step`. Left: η for spectra near the Nyquist frequency, the échelle diagrams (Δν and period spacing), the
Kepler set.
- **Read first:** Huber et al. 2009 (CoAst 160, 74: νmax and Δν pipeline); Kjeldsen & Bedding 1995 (scaling
  relations); lightkurve's seismology module (method descriptions).
- **Build:** power density spectrum (ppm² µHz⁻¹), smoothing, background fit (Harvey-like terms + white noise),
  νmax from the smoothed excess, Δν from the autocorrelation of the spectrum, the échelle diagram (interactive Δν
  slider), scaling-relation mass and radius with Teff; period spacing ΔΠ for g-mode pulsators (γ Dor) as a
  period-échelle diagram.
- **Accept:** the Kepler solar-like set's published νmax and Δν within 3 %.
- **Files:** `timeseries/seismology.py`, `ui/lightcurves/panels/seismology.py`, `tests/test_seismology.py`

### PER-15. Rotation and activity  (P3)
**partial** — done (2026-11-12): `timeseries/rotation.py`: the ACF on a regular grid with gaps weighted out,
McQuillan et al.'s period from its peaks (a P/2 peak lower than the P one is passed over; only the rotation's own
multiples averaged): 1.7, 3.4 and 6.1 d spotted stars with evolving spots and a gap within 5 %; `flares` (runs of
≥ 3 points above 3σ after a running median, equivalent durations): 27+ of 30 injected flares, ≤ 5 % invented.
Done (2026-12-12): flare energies after Hawley et al. 2014 (ApJ 797, 121, §2.2–2.3, no numbered equations; after
Gershberg 1972): the equivalent duration is "the fractional flux integrated over the flare duration",
ED = ∫ (F − F_q) / F_q dt, and "multiplying it by the quiescent luminosity of the star in the [Kepler] bandpass gives
the [Kepler] flare energy", E = ED × L_q (the band of ED and L_q must be the same; the paper's U-band step is a
measured ratio, not this product). `rotation.equivalent_duration` (trapezoid as Σ w_i F_i / F_q,i, so the error is
√Σ (w_i σ_i / F_q,i)² from independent flux errors, F_q exact), `rotation.flare_energy`; `flares` gives each flare
`ed_err` and, with the caller's `l_quiescent` (erg/s; no bundled value), `energy` / `energy_err` (L_q's error not
propagated). Step `timeseries.flares` (2026-12-12, `timeseries/steps.py:flares_step`, output `flares`, optional
input `flux_err`, params n_sigma, n_points, window, l_quiescent): start, peak, end, amplitude, ED and its error in
seconds (times in days), energy with L_q; `tests/test_lc_analysis_steps.py::test_flares_step`. Tests
`tests/test_rotation.py::test_equivalent_duration_of_a_known_flare` (linear rise + exponential decay within 1 % of
the analytic integral), `::test_equivalent_duration_error_matches_the_scatter` (200 noisy realisations, within
25 %), `::test_flare_energy_is_ed_times_luminosity`.
Left: the quasi-periodic GP, the river plot.
- **Build:** rotation period from ACF (McQuillan) and GLS with harmonic checks; a quasi-periodic Gaussian-process
  fit (celerite2, MIT — dependency checked) for the period posterior; spot-evolution plots (phase–time "river");
  flare finder (upward outliers of ≥ 3 consecutive points above nσ after detrending) with equivalent durations and,
  with a distance and band, energies; a table of flares.
- **Accept:** synthetic spotted-star curves recover the rotation period within 5 % by both methods; injected
  flares above 5σ are found with ≥ 90 % completeness and < 5 % false positives.
- **Files:** `timeseries/{rotation,flares}.py`, `tests/test_rotation.py`

### PER-16. Report  (P1)
**partial** — done (2026-11-12): `timeseries/report.py`: the peaks table (A&A style, value(error) as OC-12's
`paren`), the methods paragraph, the VSX submission sheet (type as a suggestion, period and epoch with errors,
range, rise time or eclipse duration); frequencies through `frequency.to_table`. Done (2026-12-09): the figure set
through `ui/plot/publish` — `ui/period_report.figure_set` / `write_figure_set` (light curve; periodogram with the
significance levels as dashed lines and the spectral window as a short panel under it, since FigureSpec has no inset;
folded curve with the binned mean of `fourier.bin_phase`; amplitude spectrum before / after prewhitening); the W UMa and
δ Scuti checks on synthetic sets (`tests/test_period_report.py::test_w_uma_set_report`, `::test_delta_scuti_set_report`:
every printed number equals the session's value to its last digit, figures written). Left: the AAVSO / JAAVSO and
BAV-style summaries (their format is not written down in the repo). Done (2026-12-09): the interface entry — the
Light curves window's Report stage, "Period report…" (`ui/lightcurve_fold.save_report`) writes the figure set and
report.txt into a chosen folder through `ui/period_report.write_report` / `report_text` (the peaks table, each peak's
period and error from one sinusoid fitted at it, and the methods paragraph; FAP 1 % / 0.1 % levels from Baluev's
bound for Lomb–Scargle-type searches; the Frequencies tab's spectra when analysed). Test
`tests/ui/test_period_report_action.py`. Still left: the AAVSO / JAAVSO and BAV summaries.
- **Ours now:** `ui/export.save_results` (CSV / LaTeX of a results table), the plot toolbar's publication figure.
- **Build:** the figure set through `ui/plot/publish` (light curve, periodogram with significance levels and the
  window inset, folded curve with the binned mean, frequency spectrum before / after prewhitening); tables: peaks,
  frequencies (PER-6.7), ephemeris; the methods text (ARC-11: method, grid, weights, significance test, data
  sources to cite); a VSX submission helper sheet (type suggested by PER-10, period, epoch, range in the band,
  rise time for pulsators / eclipse duration for binaries, the phase plot in VSX's requested form); AAVSO / JAAVSO
  and BAV-style summaries.
- **Accept:** the report of the W UMa set and of the δ Scuti set compile and carry every number at the session's
  precision.
- **Files:** `timeseries/report.py`, `resources/methods/period_*.txt`, `tests/test_period_report.py`

### PER-17. Period search for many stars  (P2)
**partial** — done (2026-11-12): `timeseries/batch.py`: GLS over a list of curves in threads, a row per star (best
period, power, Baluev's FAP, the second peak and its ratio to the first): 20 stars found, a flat one left
insignificant. Folder input and thumbnails done (2026-12-10): `timeseries/curve_files.py` `read_folder` (Load's
readers, one star per file, the file stem as the name, unreadable files listed with the reason) and
`ui/period_many.py` `ManyStarsTab` (Light curves → Many stars: the batch in a thread, a folded-curve picture per row,
drawn only for the rows in view above 200 rows; a double-click opens the star in Period search):
`test_folder_reads_every_star_and_lists_the_unreadable`, `test_many_stars_tab_rows_and_thumbnails`. Left: the class
suggestion column (after PER-10), the GPU batch and its timing.
- **Build:** batch mode behind PHO-30 and for a folder of light-curve files: one GPU / threaded batch across stars,
  a results table (best period, FAP, second peak, class suggestion) with thumbnails; export.
- **Accept:** 2000 curves × 300 points × 20 000 frequencies < 2 min CPU, < 20 s GPU.
- **Files:** `timeseries/batch.py`, `ui/lightcurves/variable_search/`, `tests/test_period_batch.py`

### PER-18. Uncommon methods on request  (P3)
**open**
- **Build:** Bayesian periodicity (Gregory & Loredo 1992), SuperSmoother (Reimann 1994), fast χ² (Palmer 2009),
  Bloomfield, Abbe; each only when a user asks or a comparison needs it — listed so that nothing of Peranso's
  list is missing without a reason.
- **Files:** `timeseries/methods/{gregory_loredo,supersmoother,fastchi2,bloomfield,abbe}.py` (only when built)

## Found while working

(agents add findings here with a proposed priority; the architect moves them into steps)

- (P1, 2026-12-10) `compute/bls.gpu_bls_power` on the macOS CI runner's Metal GPU once gave the half period
  (0.1282 d for 0.2563 d) in `tests/test_period.py::test_bls_keeps_the_users_shortest_period`; the same commit
  passed there in another run, and the CPU and llvmpipe give the right period with twice the power at P as at P/2.
  Not reproduced here (no Metal device). To check: the scratch block per trial against n_bins + 1 for the shortest
  periods (a thread writing past its block would race with its neighbour), and the float32 phases near p_min.

## Done

(history before 2026-11-09: `docs/history/HANDOFF-2026-11.md`)
