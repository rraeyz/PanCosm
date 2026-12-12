# Times of minimum and O−C: plan

Read `PLAN.md` first, all of it, then `plans/architecture.md` "Conventions" and "Definition of done", then
`plans/interface.md` (rules, kit, anatomy, UI-16.5).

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

Two things that belong together: **measuring times of minimum (and maximum)** from light curves — one night, or
years of survey and space data — and **analysing them**: ephemerides, O−C diagrams, period changes, third bodies,
apsidal motion, magnetic cycles, with errors a referee accepts and tables ready for a paper.

**Goal:** more complete than OCFit, Peranso's extremum tools, the Czech and Krakow O−C services and the private
codes behind most O−C papers — and the only tool where a minimum measured tonight is on the star's O−C diagram,
with the literature minima, one click later.

## What the reference programs and the literature do

Read (never copied): OCFit (Gajdoš & Parimucha 2019, OEJV 197, 71: classes `FitLinear`, `FitQuad`, `OCFit` with
models LiTE3, LiTE34 (two bodies), LiTE3Quad, AgolInPlanet / AgolExPlanet (TTV), Apsidal; genetic algorithm then
MCMC; no start values needed); Peranso (extremum: Kwee–van Woerden, polynomial; O−C sheet); AVE (Barberá: KvW,
"sliding integrations", bisector chords); Nelson's Minima and O−C spreadsheets; the O−C Gateway / VarAstro (Paschke
& Brát 2006, OEJV 23; database of minima with per-star downloads); Kreiner's Atlas of O−C diagrams (Kreiner 2004,
AcA 54, 207) and TIDAK (Krakow); the BAV Lichtenknecker Database; B.R.N.O.; Zasche et al.'s method papers; the
Kepler / TESS eclipse-timing papers.

| Topic | Method and source | Ours now |
| --- | --- | --- |
| One eclipse, dense data | Kwee & van Woerden 1956 (BAN 12, 327); its error is too small for noisy data (Mikulášek et al. 2014, CoSka 43, 382; Deeg 2021, Galaxies 9, 1: revised error) | `minima.kwee_van_woerden` with bootstrap error (the larger of the two) |
| | polynomial through the bottom | `polynomial_minimum` |
| | phenomenological eclipse model of Mikulášek 2015 (A&A 584, A8): depth, width, kurtosis-like shape parameters, fitted with the time | none |
| | symmetric functions: Gaussian, Lorentzian, their sum (as AVE and many national groups) | none |
| | bisector of chords at several depths ("tracing paper"), with the bisector's slope as a symmetry check | none |
| | trapezoid for flat-bottomed transits and total eclipses | `trapezoid_fit` (with detrending terms) |
| | the full light-curve model shifted in time | PHO-26 (exact transit / sphere model) |
| Sparse survey data | template method: a phase-curve template (from the star's own folded data or a model) fitted to chunks of data in time; one minimum per chunk (Zasche et al. 2014, A&A 572, A71 "AFP") | none |
| Long continuous series | every eclipse timed in its window with a template; odd / even kept apart (Gies et al. 2012; Rappaport et al. 2013; Conroy et al. 2014; Borkovits et al. 2016) | `each_minimum` (window per eclipse, chosen timer) |
| Maxima of pulsators | polynomial / Fourier-template maximum per cycle | `fourier.times_of_maximum` |
| Ephemeris | weighted linear and quadratic least squares; errors scaled by √χ²ᵣ | `ephemeris.fit` |
| Mass transfer, mass loss | dP/dt from the quadratic term; conservative transfer rate Ṁ = M₁M₂ / [3 (M₁ − M₂)] · Ṗ/P; non-conservative forms (Tout & Hall 1991) | Q and dP/dt only |
| Third body | light-travel-time effect (Irwin 1952, ApJ 116, 211; 1959): A, P₃, e₃, ω₃, T₃; mass function; minimum mass; two bodies; with a parabola | `oc_models.fit_ltte` (one body, linear ephemeris, grid in P₃, emcee) |
| Apsidal motion | Giménez & García-Pelayo 1983 (Ap&SS 92, 203) to e⁵ with inclination; Giménez & Bastero 1995; Lacy 1992 (exact, numerical); sidereal vs anomalistic period; internal-structure constant k₂; relativistic term (Giménez 1985) | `fit_apsidal` first order in e, i = 90° |
| Magnetic cycles | Applegate 1992 (ApJ 385, 621); energy test (Völschow et al. 2016, A&A 587, A34) | none |
| Abrupt period changes | segmented linear ephemerides with jump epochs | none |
| Dynamical triples | perturbations on the P₁²/P₂ time scale besides LTTE (Borkovits et al. 2015, 2016) | none |
| Weights without errors | by method, e.g. visual 1, photographic 3, photoelectric / CCD 10 (as in Zasche's and Kreiner's analyses) | a default error for all |
| Time standards | old minima are HJD (UTC, sometimes unknown); modern BJD_TDB (Eastman et al. 2010) | times taken as given |
| Sources of minima | O−C Gateway / VarAstro, Kreiner's atlas, TIDAK, BAV LkDB, B.R.N.O., AAVSO EB section (Nelson's O−C files), IBVS, OEJV, BAVM, JAAVSO, Kepler EB catalogue ETVs | typed or pasted text, file; VSX ephemeris look-up |

## What we already have (do not redo)

- `timeseries/minima.py`, `ephemeris.py`, `oc_models.py` (above), step `timeseries.oc_fit`, minimum step in
  `photometry/steps.py`; the O−C window (`ui/oc_page.py`) with menus Ephemeris, Models, File → Export; minima timed
  in Photometry arrive by themselves; MCMC runs without freezing; checked on KIC 6525196 (801 Kepler minima; P₃ =
  418.3 d against ~418 d) and AI Dra (42 TESS minima).

## Decisions

- Internally every time of minimum is BJD_TDB with a known conversion history; the table shows the original value
  and standard beside it.
- A minimum is a record (OC-1), not a line of text; the text box is replaced by a table.
- Model fits always report: parameters with errors, χ², reduced χ², BIC, the number of minima by kind and method,
  the weights used, and the time standard.

## To ask the owner

- Which databases of minima the owner's group uses most (to order OC-4's importers) and a typical star with a rich
  O−C history for the guide's exercise.

## For the owner to try

- After OC-W and OC-4: type a star's name, fetch its minima, add tonight's, fit; compare with your own O−C plot of
  that star.

## Data used

- KIC 6525196 (Kepler, 801 minima; LTTE), AI Dra TESS sector 24 (42 minima) — from the history.
- To add (each with `SOURCE.md`): literature minima of a classical LTTE system and of an apsidal-motion system with
  published solutions (to reproduce the published parameters); a W UMa star with a parabolic O−C and published
  dP/dt; a TESS two-year series of a short-period binary for ETV.

## Steps

Order of work: OC-W, then P1: 1, 2, 3, 5, 6, 7, 8, 12; P2: 4, 9, 10, 11, 13, 14; P3: 15, 16.

### OC-W. The O−C window on the new anatomy  (P1)
**done** — (2026-11-28) the extra accept holds: star name → minima file → linear ephemeris fitted → third-body (LTTE) fit → results exported in six clicks (Load file, Look up, Fit, Third body, Fit, Export results; typing the name is not a click; the look-up answered in the test, not VSX); `tests/ui/walks/test_walk_oc_six_clicks.py`: `test_star_to_exported_ltte_table_in_six_clicks` (exported A within 3σ of the injected one), `test_symbols_differ_for_primary_and_secondary_and_by_method` (`ui/oc_symbols.point_series`); a click on an O−C point selects (and scrolls to) its minima-table row, and a selected row rings its point (`ui/oc_point_select.py`; the points are pickable with the minimum's time as id, so sorting or unticking rows does not matter; `point_series(times=)`; `test_a_click_on_a_point_selects_its_row_and_a_row_rings_its_point`). Leaving points out and back (2026-11-28, `ui/oc_leave_out.py`): click or lasso selects table rows by time, Delete or "Leave out the selected" unticks their Use cells as one undo step (OCPage is now Undoable; `undo_state` = Use by time), "Bring back the selected" reticks them; a fit made is repeated; left-out minima are grey pickable points (series "left out"); `tests/ui/test_oc_leave_out.py`: `test_leave_out_and_bring_back_two_selected_points`, `test_delete_key_leaves_the_selected_out`. Left: nothing of OC-W's list.
- `plans/interface.md` UI-16.5: stages Minima, Ephemeris, Models, Uncertainty, Report; O−C diagram with residuals;
  result tabs Minima table, Parameters, Correlations.
- **Extra accept:** star name → minima fetched (OC-4, or a file for now) → ephemeris fitted → LTTE fitted → table
  exported in **six clicks**; symbols distinguish primary / secondary and the method; a click on a point selects its
  table row and the reverse; points can be left out and brought back (undo).
- **Depends on:** ARC-4.6, ARC-5, ARC-6, ARC-8, UI-1 … UI-4, OC-1.
- **Files:** `ui/oc/{window,controller,state,menus}.py`, `ui/oc/panels/{minima,ephemeris,models,uncertainty,report,parameters}.py`, `tests/ui/walks/oc.py`, guide 07

### OC-1. A minimum is a record  (P1)
**partial** — done (2026-11-12): `timeseries/minima_table.py`: rows with every column of item 1 and a stable id;
`parse_text` reads a time anywhere on the line (grouped `2 451 234.5678`, an implied 2 400 000 or 2 450 000,
footnote marks), its error (plain, `±`, `(3)` in units of the last digits), the kind (I/II, p/s, pri/sec, 1/2), the
method (CCD, pe, pg, vis, DSLR, TESS / Kepler → space) and a filter; default errors by method with `error_assumed`;
`add_bjd` (core.units): every standard to BJD_TDB, "HJD unknown" read as HJD_UTC with TT − UTC at its date added in
quadrature and noted; `mark_duplicates`, `mark_epoch_conflicts`; ECSV (exact round trip), CSV, LaTeX. Tests: ten
texts in the common styles, HJD_UTC → BJD_TDB against Astropy within 0.1 s for 1900–2030. (2026-12-10) The
column-mapping dialog: `minima_table.read_with_mapping(text, mapping)` (a role per column of `ROLES`: time, error,
kind, source, method, ignore; a standard of `STANDARDS`; a separator of `SEPARATORS`; a header before the first time
skipped, a later unreadable line, no time column or no line read → ValueError, templates in `ui/oc_messages.py`);
`ui/oc_columns.py`: Load file opens it when `parse_minima` finds no minimum or stops (`needs_mapping`): the first ten
lines as a table, a combo per column, the time standard and the separator; Read the file merges the records
(`oc_databases.merged`, `# times:` line written); the last mapping kept (`dialog.oc_columns.mapping`);
`tests/test_oc_columns.py` (`test_a_four_column_hjd_file_reads_as_the_typed_records_in_bjd_tdb`,
`test_a_mapping_without_a_time_column_or_with_text_for_a_number_raises`,
`test_the_dialog_loads_the_file_with_the_chosen_columns`). Left: the services' layouts (OC-4), the OEJV / IBVS /
BAV / B.R.N.O. writers, the O−C window on these records.
- **Ours now:** `ephemeris.Minimum(time, error, kind, source)`; `parse_minima(text)`.
- **Build:**
  1. `timeseries/minima_table.py`: columns `time_original`, `standard_original` (HJD_UTC | HJD_TT | HJD unknown |
     BJD_TDB | BJD_UTC | JD_UTC | JD geocentric), `bjd_tdb`, `error`, `error_assumed` (bool), `kind` (I | II),
     `method` (ccd | pe | pg | vis | dslr | space | unknown), `filter`, `timing` (kvw | poly | model | template |
     other), `observer`, `source` (reference text or bibcode), `weight`, `use`, `note`; a stable id per row.
  2. Conversion of every time to BJD_TDB with the star's coordinates (ARC-15); "HJD unknown" is treated as HJD_UTC and
     the possible error (TT − UTC, up to 69 s) is added in quadrature to the row's error and said in a banner.
  3. Readers that detect the layout: our own ECSV / CSV; free text with columns in any order (a column-mapping
     dialog when the detection is unsure: preview of the first rows, pick what each column is); the layouts of the
     services in OC-4; clipboard paste of a table from a paper (PDF copy: handles `2 4xx xxx.xxxx`, `xxxxx.xxxx` with
     an implied 2 400 000, `±` errors, `(3)` errors in units of the last digit, `p` / `s` / `pri` / `sec` / `I` /
     `II`, footnote marks).
  4. Default errors by method when none is given (editable in the Minima stage): visual 0.004 d, photographic
     0.003 d, photoelectric 0.0010 d, CCD 0.0005 d, space 0.0001 d; rows using a default have `error_assumed`.
  5. Duplicates (same eclipse reported twice, within 0.002 d and the same kind) are marked and one is unticked with
     the reason; half-integer / integer epoch conflicts with the declared kind are marked (a primary that falls at
     phase 0.5 of the reference ephemeris).
  6. Writers: ECSV; CSV; LaTeX table (BJD_TDB, error, epoch, O−C, kind, method, reference) for a paper; the plain
     layouts of OEJV / IBVS-style lists and of the BAV and B.R.N.O. submission forms (read their current
     instructions; write the exact column list under this step).
- **Accept:** each of ten stored example texts (papers' tables in the common styles, each service's export) parses
  to the expected records; HJD_UTC → BJD_TDB equals the Astropy computation within 0.1 s for 1900–2030; round trip
  through ECSV is exact; a pasted table with `(3)` errors and implied 2 400 000 reads right.
- **Files:** `timeseries/minima_table.py`, `timeseries/ephemeris.py`, UI minima panel, tests.

### OC-2. Timing one eclipse: every method, honest errors, a verdict on symmetry  (P1)
**partial** — done (2026-11-12): `timeseries/timing_methods.py`: `time_minimum(t, y, err, method)` → TimingResult
(time, the largest of the analytic, bootstrap and prayer-bead errors, all three, branch coverage, depth S/N, notes)
for kvw, mikulasek (Mikulášek 2015), polynomial (order 2–8 by BIC, Newton on the derivative, error propagated to
the root), gaussian, lorentzian, bisector (7 levels), trapezoid; methods without a model of their own resample
about the better of a Gaussian and a Mikulášek fit (the mirror-symmetric curve, smoothed, when neither fits);
`compare_methods`: every method, their error-weighted χ²ᵣ ("disagree" above 9: a shape that does not suit reports a
large error and weighs little) and the bisector's tilt from 20 % to 80 % of the depth with its error ("asymmetric"
beyond 3 σ); `timeseries.minimum` takes every method (recipes, command line). Tests: at S/N 50 with one branch covered
to 60 %, 60 realisations, each suited method unbiased within 0.3 × its error and its error 0.7–1.7 × the scatter.
**Found:** Mikulášek's model is biased by 0.5–0.8 σ with one branch covered to 60 % (its shape against a Gaussian
or a trapezoid, with a free baseline slope): KvW stays the default; the bisector's error is 4 × too large on a flat
bottom; the bisector's tilt from a 2 % spot asymmetry (8 s at depth 0.3) is below its error at S/N 100 with 160
points (10 s) — the acceptance's 2 % holds only for denser or better data (5 % at S/N 600 with 400 points is found).
(2026-12-10) The "Compare methods" table in Photometry's Timing stage (`ui/photometry_minimum_methods.py`:
`show_comparison` in a house `DataTable`: method, time (6 decimals), error in s and in d, difference from KvW, the
method's notes; a method that fails on the data shows its translated message in its row (`compare_methods` keeps
it in "failed"); the spread and the bisector tilt with its symmetric / asymmetric verdict under it; no row is chosen
for the user: "Use this time" sends the picked row through `area_actions.time_minimum` where Time of minimum's
result goes, O−C list included; the step `photometry.compare_minimum_methods` runs on the engine's worker);
`tests/ui/test_photometry_minimum_methods.py` (`test_compare_methods_gives_a_row_per_method_within_errors`,
`test_a_method_that_fails_shows_its_message_in_its_row`, `test_use_this_time_goes_where_time_of_minimum_goes`).
(2026-12-12) Deeg's revised KvW error (Deeg 2021, Galaxies 9, 1, sect. 3; arXiv:2011.09231 read): KvW's eq. 4
σ² = (4ac − b²)/(4a²(Z − 1)) fails or collapses when the fitted S's minimum c − b²/4a (eq. 2) nears or drops below
zero; with µ the mean error of one point, a symmetric eclipse has χ²(T₀) = S(T₀)/2µ² = Z − 1 (eqs. 5–7), so c is
reset to (Z − 1) 2µ² + b²/4a (eq. 8) and eq. 4 becomes **σ²_T₀ = 2µ²/a (eq. 9)**, a the quadratic coefficient of the
parabola fitted to S summed over the pairs; µ preferably measured from the series (his sect. 5: the point-to-point
rms), else from eq. 7 at the lowest S; the time itself is KvW's (sect. 6). Done: `minima.kwee_van_woerden(...,
noise=None, classic=False)`: its S is the mean over the interpolated pairs, so the sum over the n = N/2 pairs has
curvature n·a and σ² = 2µ²/(n a); µ = `noise`, else the rms of y's second differences / √6 (eq. 7 at the lowest S
gave 0.82 × the true error here: the linear interpolation lowers the noise in S); `classic=True` gives eq. 4 as
before (Z = N/4); `time_minimum` passes the mean of `err` as µ, so "kvw"'s analytic error (and `compare_methods`'s)
is Deeg's; citation `deeg2021`. `tests/test_minima.py` (`test_deeg_error_on_a_tiny_v_shaped_eclipse_is_eq_9`,
`test_deeg_error_matches_the_scatter_and_kvws_own_does_not`: 200 realisations, S/N 30, 120 points: Deeg's error
1.08 × the scatter with 1.5 % spread between realisations (the paper: 5–10 % with five folds, ~1 %); KvW's own
1.24 × with 10 % spread).
Left: the automatic window and the trend fitted with the model, the table in the Light
curves and O−C windows (they time minima only in batches by an ephemeris), the 500-realisation acceptance with the
W UMa shape, the speed check.
- **Ours now:** `minima.kwee_van_woerden` (with bootstrap error), `polynomial_minimum`, `trapezoid_fit` (with covariates), `each_minimum`.
- **Read first:** Kwee & van Woerden 1956; Mikulášek et al. 2014 (KvW: to use or not to use); Deeg 2021; Mikulášek
  2015 §2–3 (the model functions and their use for timing); the AVE manual's description of its methods.
- **Build:**
  1. `timeseries/timing_methods.py` (one interface: `time_minimum(t, y, err, method, **options) → TimingResult(t_min,
     error, error_kind, quality, model_curve, notes)`): `kvw` (have; add Deeg's revised error as the analytic
     error), `polynomial` (order 2–8 chosen by BIC, error from the fit covariance and bootstrap), `gaussian`,
     `lorentzian`, `gauss+lorentz`, `mikulasek` (the 2015 model with depth, width, shape exponent and a linear
     trend; the default for V-shaped and for flat-bottomed eclipses alike), `bisector` (chords at 6–10 depths; the
     mean and the slope of the bisector), `trapezoid` (have), `model` (PHO-26), `template` (OC-3).
  2. A common pre-step: choose the window (automatic: from the half-depth width × 1.5 around the deepest smoothed
     point, shown as a draggable range), remove a linear or quadratic trend fitted outside the eclipse **together**
     with the model where the method allows.
  3. Errors: analytic, bootstrap of residuals (default 500 samples), and the "prayer-bead" (residual shift) estimate
     for correlated noise; the reported error is the largest, and the Inspector shows all three.
  4. "Compare methods": runs all applicable methods and shows a table and the spread; when the spread exceeds 3 ×
     the reported error a banner says the eclipse is asymmetric or badly covered (with the bisector slope and the
     coverage of each branch in per cent).
  5. Quality flags: branch coverage (< 30 % on one side → "one branch only: time unreliable"), points in eclipse,
     depth / noise, a gap at the bottom.
  6. Used by: Photometry's Timing stage, the Light curves window (Minima job), `each_minimum`, recipes.
- **Accept:**
  1. Synthetic eclipses (detached V-shaped, total flat-bottomed, W UMa-like, transit) × S/N 20 / 50 / 200 × full
     and 60 % one-sided coverage, 500 realisations each: for every method the bias is < 0.3 × its reported error and
     the reported error is within 0.8–1.3 × the actual scatter (the existing "honest errors" test extended to all
     methods).
  2. The asymmetry banner fires on an eclipse with a spot-induced asymmetry of 2 % and not on symmetric ones.
  3. One minimum with bootstrap < 0.3 s; "Compare methods" < 2 s.
- **Files:** `timeseries/timing_methods.py`, `minima.py`, steps, UI timing panel, tests, guide 07 and 13.

### OC-3. Many minima from long or sparse series  (P1)
**partial** — (2026-12-11) `template_from_fold` zeroes the template at its own minimum (Kwee–van Woerden), so the
times no longer carry the error of the T0 they were folded on (WASP-12 b TESS: 17 min off before; with it
dP/dt −33 ± 13 ms/yr from TESS alone), test `test_etv.py::test_times_do_not_carry_the_error_of_the_t0_given`.
Done (2026-11-12): `timeseries/etv.py`: `template_from_fold` (the folded curve around each kind of
minimum, binned median, smoothed; or folded on given per-eclipse times), `time_by_template` (shift, depth scale and
a straight baseline by least squares, error from the covariance scaled by χ²ᵣ), `eclipse_times` (dense data: every
eclipse, the template rebuilt once from the first pass's times) and `chunk_times` (sparse data: the in-eclipse
points cut into chunks of ≥ 10 in time order, each moved to its middle cycle). Tests: two TESS sectors at 2 min with
a 30 s wave: 84 eclipses in 0.5 s, the scatter about the wave equal to the reported errors; 1200 survey points over
8 years with a 0.01 d, 1500 d light-travel-time wave: amplitude and P₃ within 2 σ. **Changed from the plan:** with
300 points (the plan's figure) only ten chunks come out and the seven-parameter LTTE fit aliases its period
(measured on six seeds); 1200 points are the test. (2026-12-10) Odd/even averaging (Borkovits et al. 2016):
`etv.odd_even_average(cycles, times, errors, kinds)`: cycles 2n and 2n+1 of one kind as one point, the
inverse-variance mean of the two times at the same weighted cycle (2n+½ for equal errors), error
1/√(1/e₁²+1/e₂²), a cycle without its partner dropped and counted; engine only (no UI path feeds `eclipse_times`
yet). Test: `test_odd_even_average_cancels_an_alternating_shift` (±30 s alternating shift + 5 s noise: gone after
averaging). (2026-12-10) The Light curves window job: `etv.all_eclipses` (mode dense / sparse / auto: dense when the median spacing is below 1/50 of P; cycle whole for I, + ½ for II; odd/even optional, its dropped count), step `timeseries.eclipse_times` (inputs time, flux; params t0, period, mode, window, odd_even, magnitudes; output `eclipses`); `ui/eclipse_times_tab.py` (`EclipseTimesTab`, tab "Eclipse times": T0 and P from the Period search tab's result or typed, the mode, odd/even, Run off the interface thread, a DataTable of cycle, BJD, error (s), kind; "Send to O−C" through `oc_page.add_minimum`, not for odd/even averages: their half cycles would be counted P/2 off). Tests: `tests/test_eclipse_times_job.py` (`test_dense_light_curve_every_primary_within_three_sigma`, `test_sparse_survey_uses_sparse_mode_on_auto`, `test_the_tab_fills_the_table_and_sends_to_oc`). Left: cadence integration of the template for 30-min data, KIC 6525196 against the stored solution, a thumbnail of each fit and unticking bad ones, the light curve's time scale (the Period search tab does not keep it).
- **Reference:** Zasche et al. 2014 (template fitted to data chunks); Gies et al. 2012 and Conroy et al. 2014
  (Kepler eclipse timing with a template per star); Borkovits et al. 2016 (odd / even averaging to suppress spots).
- **Ours now:** `minima.each_minimum(t, y, t0, period, timer, window)`.
- **Build:**
  1. `timeseries/etv.py`: `template_from_fold(t, y, period, t0)` (the folded curve smoothed: binned median with a
     penalised spline, primary and secondary separately, each with its own half-width); `time_by_template(chunk)`:
     shift (and optionally depth scale and a local polynomial baseline) fitted by least squares, error from χ²
     curvature and bootstrap.
  2. Dense continuous data (TESS, Kepler): one minimum per eclipse window; cadence integration of the template for
     30-minute data; eclipses with gaps or flagged cadences are skipped with the reason; the template is rebuilt
     once after a first pass with the first-pass times (iteration converges the period).
  3. Sparse data (ASAS-SN, ZTF, SuperWASP, Hipparcos, NSVS): chunks of N nights / M points chosen so that each
     chunk has ≥ 10 points in each eclipse; one primary and one secondary time per chunk at the chunk's mean epoch.
  4. Light curves window job "Minima of the whole series": choose data sets, period and T0 (from PER or VSX), run;
     results table with a thumbnail of each fit (click to inspect, untick bad ones); "Send to O−C".
  5. Native / vectorised speed: all eclipses of a sector in one batch.
- **Accept:** KIC 6525196: the LTTE solution from our own timings equals the stored one (P₃ within its error) and
  the scatter of the residuals is not larger than with the current code; 801 minima in < 20 s (was 125 s);
  synthetic ASAS-like sparse series (300 points over 8 years, LTTE of amplitude 0.01 d injected): the amplitude and
  P₃ recovered within 2σ; TESS two-year series of the set to add gives the published ETV amplitude.
- **Files:** `timeseries/etv.py`, `minima.py`, steps, UI (Light curves window job), tests.
- **Depends on:** OC-2.

### OC-4. Literature minima from the services  (P2)
**partial** — (2026-11-28: the services read, see below). (2026-11-28) Villanova by program: `services/minima_villanova.py` (`parse`: observed = BJD + O−C + 2 400 000 in BJD_TDB, eclipse 1 → I, 2 → II, 0 (whole-phase fit) left out, each (time, eclipse) once, method space, the file's error; `fetch`: cached, a 500 answer → "no eclipse timing variations for KIC … in the Villanova catalogue"; `CITATION` for OC-12's `methods_text(sources=)`), step `timeseries.villanova_minima` (input `kic`); `tests/test_minima_villanova.py` (`test_the_recorded_file_reads_as_primaries_and_secondaries`: 302 rows of the recorded 460, `test_a_500_answer_says_there_are_no_etvs`). (2026-11-28) BAV LkDB by program: `services/minima_bav.py` (`parse(text, star)`: the shared file's `#` header must name the star, else "the BAV answer was for another star; try again"; HJD read as "HJD unknown", no error (the method's default, `error_assumed`), epoch .5 → II, Photom. C/E/P/V → ccd/pe/pg/vis, F/K/? → unknown, filter, observer, source + "BAV LkDB"; `fetch`: the form POSTed (`http.post`, redirect followed), Latin-1, checked before it is cached; `CITATION`), step `timeseries.bav_minima` (input `name`); `tests/test_minima_bav.py` (synthetic text only, the terms forbid keeping an answer: `test_the_list_reads_as_primaries_and_secondaries`, `test_a_list_for_another_star_is_refused`, `test_another_stars_answer_is_not_cached`). (2026-11-28) The dialog and the merge: `ui/oc_databases.py` ("From databases…" beside Load file in the Minima stage and in the O−C window's File menu; `open_dialog`: Villanova (Fetch by KIC, prefilled from a star named "KIC nnnn") and BAV LkDB (Fetch by the star's name; the row says the data are for the user's own use) run their steps through `run_step_for`; VarAstro, Nelson's O−C files, Kreiner (elements only) and TIDAK: Open the page only (no importer: VarAstro's export starts with an ID column and Nelson's files are .xlsx, which Load file does not read); each row its citation line; `merge`: rows appended to the minima text with their source and method, a minimum already there (same kind, within 0.002 d, OC-1.5) not added again; "n minima added from …" or the translated error; time standards never mixed (`merged`, `table_standard`): an empty table takes the service's standard (a `# times: …` line); rows of another standard go into a BJD_TDB table only converted by `minima_table.add_bjd` with the coordinates of the star's Look up (HJD unknown: TT − UTC added to the errors), otherwise they are refused and the reason said); `tests/test_oc_databases.py` (`test_villanova_fetch_adds_rows_with_source_and_not_twice`, `test_a_failed_fetch_shows_the_translated_message`, `test_bav_row_carries_the_terms_and_fetches_by_name`, `test_the_button_sits_beside_load_file_and_in_the_file_menu`, `test_hjd_rows_into_a_bjd_table_are_refused_without_coordinates`, `test_hjd_rows_into_a_bjd_table_are_converted_with_coordinates`). Left: importers for VarAstro's and Nelson's files, TIDAK when its site answers, the accept's three-star check.
- **Services (read 2026-11-28):**
  - *VarAstro* (`https://var.astro.cz`; the O−C Gateway's old URLs `var2.astro.cz/ocgate/…` now redirect to a 404).
    Star page `/en/Stars/<id>` (AI Dra = 13702); its "Minima times" table is filled by the page's script from
    `/api/OcGate/Stars/<id>?ocDataPageId=&ocDataPageSize=`, which answers 401 without the session token the page sets
    as a cookie, and `robots.txt` disallows `/api/` — so **not by program**; the table's own Copy / Excel buttons
    give the file the user imports. Columns shown: ID, HJD, Error (+/−), UTC, Epoch, O−C (d), P/S, Phot. band,
    Observer, Publication, Note, Instrument (HJD by default; the site has a user time-standard setting with BJD_TDB).
    Terms (`/en/Home/DataUsage`): free for scientific use with credit; no licence named. Cite: Hykel J., Brát L.,
    Dub M., Přibík V., *VarAstro portal*, Variable Star and Exoplanet Section of the Czech Astronomical Society,
    https://var.astro.cz; plus each minimum's "Publication" reference; minima from VarAstro's own observations
    (code "C"): the observer by name. No file saved (no minima reachable).
  - *Kreiner, Kraków* (`https://www.as.up.krakow.pl/ephem/`): **elements only, by program**: plain files
    `ephem/ephem.txt` (436 kB, one line per star: `DRA AI    PRI 2452500.935 (2)    1.1988196    (4)    16 …`, i.e.
    constellation, name, ALL/PRI/SEC, M0 (HJD) (error in last digits), P (error), number of minima all / pri / sec /
    e / ccd / v / pg / p, years, date) and `ephem/allstars-cat.txt` (two lines per star, "up-to-date: 2020-iii");
    per-star `minicalc/<CON><NAME>.HTM` pages are predictions only. No minima lists here. The page asks: "Please
    include a citation" — Kreiner J. M., 2004, Acta Astron. 54, 207. The 2001 atlas pages (`/o-c/`) are kept "for
    historical reference only". Nothing saved (whole-catalogue files, no single-star response).
  - *TIDAK* — the Kraków **Timing Database at Kraków** (Mt. Suhora; not a Turkish service), the successor of the
    above: `https://www.as.up.krakow.pl/tidak/` answered **503** on 2026-11-28 (no archived copy found). Per Ogloza
    W., Stachowski G., Zakrzewski B., Żejmo M., 2022, PTA Proc. 12, 216 (cite it): 8054 stars, 254 000 minima, search
    by name / coordinates (SIMBAD) or constellation, users "download lists of minima and O−C values". Format, URL
    pattern and terms **not read** — to be read when the site answers.
  - *BAV LkDB* (`https://www.bav-astro.eu/index.php/veroeffentlichungen/service-for-scientists/lkdb-engl`, the
    app is `https://bav-astro.eu/LkDB/index_joomla.php`): **by program**: POST to `index_joomla.php` with
    `kenn=liste_min_text, stern=<name>, lang=en, sprache_dial=de, quelle=GCVS|Kreiner|user, e0_user, p_user,
    ccd=NEIN|JA, quali=NEIN|JA, date_first, date_last, user_data` answers 302 to the **one shared file**
    `LkDB/liste_min.lst` (overwritten by every user's request: check its header names the star). Format: `#`
    header (star, GCVS no., elements used, options), then tab-separated, CRLF, Latin-1: Minimum [HJD], Minimum [UT],
    Epoch, (O−C) [d], Photom. (C = CCD, E = photoelectric, F = series of exposures, P = photoplate, V = visual,
    K = wedge photometer, ? = unknown), Filt. (legend in the footer), Observer, Source (e.g. `BAVM 244 (=IBVS
    6196)`). No error column, no I/II column: the epoch's .5 (from the chosen elements, not the source) marks a
    secondary. AI Dra: 927 minima, 64 kB. Terms (LkDB-Doku-en.pdf, Rev. 5.2, 2015): rights stay with the observers
    and authors; "commercial use and/or the passing of the database to any third party are expressively
    prohibited" — so fetched on the user's request only, nothing stored in the repo. Cite: "Lichtenknecker-Database
    of the BAV".
  - *AAVSO, B. Nelson's O−C files*: `www.aavso.org/bob-nelsons-o-c-files` answers 403 (a JavaScript challenge) to
    a plain client; the same page on `mintaka.aavso.org` reads (last update July 31, 2026; 5800+ files; admin
    R. Jenkins). The files are on Google Drive (folder `15iZPgqY-2Ct6YP61c-s4ahY1RjL-VUui`, names
    `<Con>_<Star>.xlsx`, e.g. `And_AB.xlsx`; one file by `drive.google.com/uc?export=download&id=<file id>`; the
    folder page lists only its first 50 files without JavaScript, so finding a star's id needs the Drive API or a
    hand download) — **by program only partly**; treat as "import the file". Format (And_AB.xlsx, 12 MB, 20 sheets,
    the first `Active VSX`): rows 1–19 elements and fits, row 20 the header `Source | Typ (I / II) | ToM
    (HJD − 2 400 000) | error (days, or the method text when none: pg, vis) | n' | n | O−C`, then the O−C again
    under one of the method columns pg, vis, PE, CCD. No terms and no citation asked on the page. Nothing saved
    (12 MB).
  - *Villanova Kepler EB catalogue* (`https://keplerebs.villanova.edu`): **by program**:
    `/data/?k=<KIC>.00&cadence=lc&data=etv` gives a tab-separated file (`<KIC>.00.lc.etv.data`): `# BJD | O-C (days) | Error
    (days) | Eclipse`, where BJD (− 2 400 000) is the *computed* time from the linear ephemeris (observed =
    BJD + O−C) and Eclipse is 1 primary, 2 secondary, 0 whole-phase fit (the site's About page). ETVs exist for
    the short-period catalogue only (Conroy et al. 2014); long-period stars (KIC 12644769, 8572936) answer 500.
    No licence stated; the site lists the papers: Kirk et al. 2016, AJ 151, 68 (catalogue) and Conroy et al. 2014,
    AJ 147, 45 (ETVs). Saved: `tests/data/minima_services/villanova_kic7938468.etv.data` (15 kB, 460 rows,
    fetched 2026-11-28; `SOURCE.md` beside it).
- **Read first:** each service's current way to get one star's minima (VarAstro portal — successor of the O−C
  Gateway — "Minimas" pages and exports; Kreiner's atlas pages; TIDAK; BAV LkDB download; AAVSO's O−C files by B.
  Nelson; the Villanova Kepler EB catalogue ETV files) and its terms of use; write under this step what is
  reachable by program, in which format, and how each asks to be cited.
- **Build:** `services/minima_*.py` (ARC-14): one module per service that can be queried by program; for the others
  an importer of the file the user downloads by hand (the Minima stage's "From databases…" dialog lists every
  service with either "Fetch" or "Open the page / import the file" and the citation line); merged into the table
  with source, duplicates marked (OC-1.5); cached; the project records what was fetched and when.
- **Accept:** for three well-observed stars the merged table has no duplicate ticked twice and every row carries its
  source; recorded responses make the tests run offline; the report (OC-12) lists the services to cite.
- **Files:** `services/minima_*.py`, UI dialog, tests.

### OC-5. Ephemeris: linear, quadratic, higher order, segmented; significance  (P1)
**partial** — done (2026-11-12), the engine: `timeseries/ephemeris_models.py`: `fit` (any polynomial order, period
changes after break epochs with a continuous O−C, an optional offset of the secondaries; weights from errors or
`weights_by_method` (1 / 3 / 10, editable); robust "huber" or iterative "clip" with the rejected rows marked;
fitted around the middle epoch, returned in the caller's numbering with the covariance; χ², χ²ᵣ, BIC, AIC);
`segmented` (1–2 breaks on a full grid, more by moving one at a time; the periods and ΔP/P); `f_test`, `compare`
(with the one-line verdict), `dp_dt` (s/yr and P/Ṗ), `ecosw` from the secondary offset, `mass_transfer`
(conservative), `ambiguous` (|O−C| > P/4), `updated` (T0 and P at the middle or the latest epoch) and
`observer_form` ("Min I = BJD_TDB 2459000.12346(12) + 0.365123451(31) E"). Tests: dP/dt inside 1σ in 60–76 % and
2σ in ≥ 92 % of 200 realisations; the F-test rejects a parabola on linear data in ≤ 2 % at the 1 % level; a period
jump located within 300 cycles in 45 of 50. Left: the W UMa published dP/dt check (no published set is stored). (2026-11-27) Sending the
updated ephemeris to Planning: `ui/oc_to_planning.py` (`add_button`, `target_from_fit`; the "Send the ephemeris to
Planning" button of the Fit and report stage, enabled by a linear or quadratic fit): `ephemeris_models.updated(…,
at="latest")` of the fit (T0 and the instantaneous P at the latest epoch), source "O−C fit", secondary when a minimum is
II; the name is the Star field or the file's stem, the coordinates come from `MainWindow.send_to_planning` (the
`planning.resolve` step), then the Planning window is raised; errors in the result line;
`tests/ui/test_oc_to_planning.py`. (2026-11-28) The interface panel: `ui/oc_compare.py` (`add_compare`, `run`, `fits`,
`summary`): in the Model stage the weights (from the errors, or by method 1 / 3 / 10 scaled to the median error) and
least squares / Huber / 3σ rejection, "Compare models"; the "Models" results tab: linear, quadratic, cubic, segmented
(one jump), linear + sinusoid, linear + damped sinusoid with k, χ², χ²ᵣ, BIC, AIC, ΔBIC, and below the verdict, the
F-test of the parabola, dP/dt in s/yr and d/Myr and the updated ephemeris in observer form; `OCPage.reference`;
`tests/ui/test_oc_models_tabs.py`: `test_the_models_tab_ranks_a_parabola_first_and_gives_its_dp_dt`,
`test_too_few_minima_for_the_comparison_are_said`.
- **Ours now:** `ephemeris.fit` (linear / quadratic, weighted, centred epochs).
- **Build:**
  1. Weights: from errors; or by method (a table of relative weights the user can edit; default 1 / 3 / 10 for
     visual / photographic / electronic) — the choice is shown and written in the report; robust option (Huber loss,
     and iterative 3σ rejection with the rejected rows unticked visibly).
  2. Models: linear; quadratic with dP/dt in d/yr and s/century and P/Ṗ in years; cubic; **segmented linear** with K
     break epochs (K = 1…4; breaks fitted on a grid; each segment's period with error; ΔP/P of each jump) for abrupt
     period changes.
  3. Model comparison: χ², reduced χ², BIC, AIC for each; an F-test for the quadratic against the linear
     ephemeris with its probability; a one-line verdict ("the parabola is preferred: ΔBIC = −41").
  4. Epoch handling: epoch numbers from the reference ephemeris with a warning when the cycle count is ambiguous
     (O−C beyond ± 0.25 P at long gaps); secondary minima at half-integer epochs, with an optional fitted offset
     of the secondary from 0.5 (eccentric orbits) reported as e cos ω ≈ (π/2)(φ₂ − 0.5).
  5. Mass-transfer estimates when masses are known (typed or from MOD): conservative rate and its direction, the
     non-conservative forms as options; time scales.
  6. "Update the ephemeris": the new T0 (chosen near the middle or at the latest minimum) and P with errors, in the
     form observers use (`Min I = BJD_TDB 24xxxxx.xxxxx(x) + 0.xxxxxxxx(x) E`), sent to Planning on request.
- **Accept:** synthetic minima with a known dP/dt (W UMa-like) and with a period jump: parameters within 1σ in 95 %
  of 200 realisations; the F-test rejects a parabola on linear data at the 1 % level in ≤ 2 % of realisations; the
  published dP/dt of the W UMa set is reproduced within its error.
- **Files:** `timeseries/ephemeris.py`, UI ephemeris panel, tests.

### OC-6. Light-travel-time effect: complete  (P1)
**partial** — done (2026-11-12), the engine: `timeseries/ltte.py`: one or two orbits on a linear or quadratic
ephemeris; `search` without start values (differential evolution over P₃, the phase of T₃, √e cos ω, √e sin ω with
T0, P, Q and the A's solved linearly for the whole population at once; orbits found one at a time, each earlier
one searched again with the later held — a joint 8-parameter search fell into two orbits of nearly one period);
`fit` (least squares of everything, errors from the covariance, ω turned by 180° for a negative A); `posterior`
(the shared inference engine); `derived` (a₁₂ sin i₃, f(m₃), m₃ minimum / at 60° / 30°, the systemic-velocity
amplitude, cycles covered with a warning below 1.5); `stable` (Mardling & Aarseth 2001). Tests: e₃ = 0.4 over 2.3
cycles found in 30 of 30 realisations, each parameter within 1.5σ in ≥ 22 of 30; with a parabola; two orbits
(800 d and 3000 d); 300 minima searched in 1.6 s; `residual_periodogram` (GLS of the residuals after the
polynomial with Baluev's false-alarm probability). **done** (2026-12-10): the periodogram tab (built under OC-11,
`ui/oc_periodogram.py`) in years on a log axis, the highest peak in years, days and cycles with its false-alarm
probability (`refresh`, `page.peak_fap`); test `tests/ui/test_oc_models_tabs.py`:
`test_the_residual_periodogram_finds_an_8_year_wave_in_years_with_a_small_fap`. No 1 % / 0.1 % levels drawn (the
engine has no level-to-power conversion); no separate "Use as P3 start" (the page has no P3 start field: "Fit the
highest peak as LTTE" seeds the P3 search). **done** (2026-12-10), item 5 without Planning: `ltte.parts` (model,
polynomial and light-time O−C of a parameter row; they sum to the model), `ltte.band` (16th–84th percentiles over at
most 300 posterior rows), `ltte.posterior` returns its rows as "samples"; under the O−C plot (`ui/oc_ltte_view.py`)
"Show" (Model / Model, polynomial and LTTE parts), "Extend by" 0–50 yr (the future part dashed, the band continued)
and the 1σ band from the fit's MCMC chain, or the note "No posterior yet" without one. Tests: `tests/test_ltte_band.py`
(the band is the 16th–84th percentile of the posterior's models, wider beyond the data; its coverage of the truth is not asserted from one realisation),
`tests/ui/test_oc_ltte_view.py`. **done** (2026-12-11): the O−C page's third-body fit is the engine:
`oc_models.fit_ltte` (same signature and `LTTEFit`) runs `ltte.search` (no P₃ grid, no eccentric starts any more) and
takes the errors of T0, P, A, P₃, T₃, e and ω from its covariance (`_ltte_errors`; scaled by χ²ᵣ when no minimum
states an error; NaN when singular); the MCMC with priors is `_posterior` started at that solution
(`_ltte_posterior`). Test `tests/test_oc_models.py`:
`test_the_page_s_ltte_fit_recovers_an_eccentric_orbit_within_3_sigma` (e = 0.4, every error finite). Left: the Gaia
parallax and magnitude checks, the published system's check.
- **Read first:** Irwin 1952 and 1959; Mayer 1990 (BAICz 41, 231: practical formulas, mass function); OCFit's model
  list (which combinations exist); Zasche & Wolf 2007 (combination with astrometry).
- **Ours now:** `oc_models.fit_ltte` = `ltte.search` (one body + linear ephemeris) + the shared MCMC with priors.
- **Build:**
  1. Models: LTTE; LTTE + quadratic; two LTTE orbits (third and fourth body); two LTTE + quadratic. Parameters per
     orbit: P₃, T₃, e₃, ω₃, A = a₁₂ sin i₃ / c (days), with e sampled as √e cos ω, √e sin ω.
  2. Global search before the local fit: differential evolution (SciPy) over P₃ ∈ [0.5 × the data span / N_min, 3 ×
     span], with the linear parameters solved analytically inside — no start values needed (as OCFit's genetic
     step); then Levenberg–Marquardt; then MCMC (EXO-5's sampler with the convergence test, shared).
  3. A periodogram of the O−C residuals after the polynomial (GLS, PER engine) with false-alarm levels, shown as a
     tab, to justify a periodic term before fitting it.
  4. Derived with errors (from the posterior): a₁₂ sin i₃ (AU), mass function f(m₃), minimum third mass and the mass
     for i₃ = 60° and 30° given M₁ + M₂ (typed or from MOD), a₃, the semi-amplitude of the systemic-velocity
     variation, the angular separation at a given distance (Gaia parallax fetched) and the expected magnitude
     difference of a main-sequence third star of that mass (a rough check against third light in MOD — said to be
     rough); orbit coverage (number of cycles observed) with a warning below 1.5 cycles; stability of the hierarchy
     (period ratio; Mardling & Aarseth 2001 criterion when masses are known).
  5. The diagram draws the model, the polynomial part and the LTTE part separately on request, with the 1σ band
     from the posterior, and extends them into the future (prediction with its band) — and to Planning ("next
     minimum of the LTTE orbit's extremes").
- **Accept:** synthetic LTTE (e₃ = 0.4, 2.3 cycles covered, CCD-like errors) and LTTE + parabola: all parameters
  within 1.5σ in 90 % of 100 realisations without start values; the classical LTTE system's published P₃, A, e₃
  reproduced within the published errors; two-body synthetic case recovered; global + local fit of 300 minima
  < 10 s; MCMC 20 000 steps < 30 s.
- **Files:** `timeseries/oc_models.py`, UI models panel, tests, guide 07.

### OC-7. Apsidal motion: complete  (P1)
**partial** — done (2026-11-12), the engine: `timeseries/apsidal.py`: exact times of minima (the least projected
separation for any e and i, Kepler's equation, the mean anomaly followed continuously; agrees with the first-order
displacement (P/π) e cos ω (1 + cosec² i) to e²); `fit` (a grid over e, ω̇ and ω₀ with T0 and Pₛ solved linearly,
vectorised over ω₀, the χ² map of the e–ω̇ valley kept; then least squares of all five); `derived` (Pₐ, U, ω̇ per
year), `relativistic` (Giménez 1985), `k2_observed` (Kopal's c₂ᵢ with pseudo-synchronous rotation by default).
Tests: e = 0.25, U = 80 yr, i = 85° recovered within 2σ; 500 minima in 1.2 ms per evaluation (NumPy). Left: the
Giménez series twin, a prior on e from the light curve, apsidal + LTTE, the diagram's branches, the published
system's check. **done** (2026-12-11): the O−C page's apsidal fit is the engine: `oc_models.fit_apsidal` (same
signature and `ApsidalFit`) runs `apsidal.fit` (exact times at i = 90°: the window has no inclination field) with the
errors of T0, Pₛ, e, ω₀, ω̇ and U from its covariance (NaN when singular: `apsidal.fit` no longer raises there);
`ApsidalFit.model_o_minus_c` draws `apsidal.times` (new `secondary=` for a curve over continuous epochs); the first-order
`_apsidal` is gone (its tests now simulate exact times). Test `tests/test_oc_models.py`:
`test_the_page_s_apsidal_fit_recovers_e_omega0_and_the_rate_within_3_sigma`.
- **Read first:** Giménez & García-Pelayo 1983 (equations 15–21: the series to e⁵ with the inclination terms);
  Giménez & Bastero 1995 (Ap&SS 226, 99: weighted fitting, use of both minima); Lacy 1992 (AJ 104, 2213: the exact
  method: times of conjunction from Kepler's equation); Giménez 1985 (ApJ 297, 405: relativistic term); Claret &
  Giménez 2010 and Claret 2019 (theoretical k₂).
- **Ours now:** `fit_apsidal` = `apsidal.fit` at i = 90°.
- **Build:**
  1. The exact numerical model (Lacy): for given Pₛ, T0, e, ω₀, ω̇ and i, the times of primary and secondary
     conjunction of each epoch by solving for the true anomaly of minimum projected separation; this is the default.
     The Giménez series kept as a fast twin and a check (test: they agree to 1e-6 d for e < 0.3).
  2. Fit of T0, Pₛ, e, ω₀, ω̇ (deg / cycle) with i fixed (typed or from MOD); grid over e and ω̇ for the global
     minimum (the well-known e–ω̇ degeneracy is shown as a χ² map), then LM and MCMC; a prior on e from the light
     curve (MOD: e cos ω from the secondary's phase, e sin ω from the durations) can be added.
  3. Derived: anomalistic period Pₐ = Pₛ / (1 − ω̇/360°), apsidal period U (years) with error, ω̇ in deg/yr; with
     masses and radii (typed or MOD): the relativistic term ω̇_rel and its share, the classical term, the observed
     mean internal-structure constant log k̄₂,obs, to compare with tabulated models (the user types the theoretical
     value; a note says where such tables are published).
  4. Combined model apsidal motion + LTTE (hierarchical triples with eccentric inner orbits).
  5. Diagram: primary and secondary branches drawn separately with the model curves.
- **Accept:** synthetic eccentric system (e = 0.25, U = 80 yr, i = 85°) from exact conjunction times: parameters
  within 1.5σ; the published apsidal-motion system's ω̇ and e reproduced within the published errors; exact model
  for 500 minima < 5 ms per evaluation (native Kepler solver).
- **Files:** `timeseries/oc_models.py`, UI, tests.

### OC-8. Uncertainties and correlations  (P1)
**done** — (2026-11-12): `timeseries/oc_uncertainty.py`: `bootstrap` (model + residuals drawn with
replacement, refitted in threads), `jitter` / `with_jitter` (a term in quadrature fitted with the model until χ²ᵣ
= 1), `correlation` (the matrix and the pairs with |ρ| > 0.9); the MCMC is the shared engine (ltte.posterior;
oc_models through core/inference). Tests: the covariance intervals of the LTTE and apsidal fits contain the truth in
62–74 % of 300 realisations for every parameter; the bootstrap's spreads agree with them; a 2× underestimate of the
errors is found as the jitter. Found on the way: the apsidal fit compared absolute JDs, whose rounding drowned the
Jacobian's finite differences (intervals 1.6× too narrow); it now works in relative time. **done** (2026-12-09):
priors per parameter (Flat / Uniform bounds / Gaussian, in the physical units shown) — `ui/oc_priors.add_priors` /
`read` in the Uncertainty stage, `oc_models._priors` multiplied into the chains' target (`fit_ltte` / `fit_apsidal`
`priors=`, step `timeseries.oc_fit` param `priors`); the Corner results tab — `ui/oc_corner.show_corner` (the shared
`ui/corner.draw_corner`); the chain saved with the run: `_posterior` keeps a thinned copy (`CHAIN_KEPT` = 1000 random
draws of the physical parameters, ~100 kB JSON) and the step returns `oc_models.to_dict` (the fit object was not
JSON, so the run stayed "running" in the project log), `from_dict` rebuilds it and the corner redraws without
sampling; a run that did not converge says so with R̂ and ESS and calls its intervals provisional (result text and
table caption). Tests `tests/test_oc_priors.py`. **done** (2026-12-09): a logged run reopens without resampling —
File → "Open a saved fit…" (`ui/oc_saved_fit.saved_fit_action` / `open_saved` / `reopen`, wired in
`ui/area_menus.oc`; the app's project page only shows a run as text) lists the project's done `timeseries.oc_fit`
runs, fills the minima, T0, P and model from the run's inputs and draws the O−C, Parameters and Corner from
`oc_models.from_dict` of its outputs. Tests `tests/ui/test_oc_saved_fit.py` (the sampler patched to fail: not
called; a failed run is not offered; no saved fit is said).
- **Build:** for every model: errors from the covariance (scaled), bootstrap of residuals, and MCMC (the shared
  sampler, EXO-5: affine-invariant ensemble or differential-evolution MCMC, Gelman–Rubin R̂ < 1.01 and ≥ 1000
  effective samples before it stops, or a warning with the reached values); priors per parameter (uniform bounds,
  Gaussian); a corner plot and a correlation table; an "error inflation" option that adds a jitter term in
  quadrature fitted with the model (when minima errors are underestimated) and reports it; the chain is saved with
  the session (compressed) so that plots reopen without resampling.
- **Accept:** on synthetic data the 68 % intervals contain the truth in 62–74 % of 300 realisations for each
  parameter of the LTTE and the apsidal model; a non-converged run says so and does not print intervals as final.
- **Files:** `timeseries/oc_uncertainty.py`, `core/inference/` (EXO-5), `timeseries/oc_models.py` (old `_posterior` removed after migration), `tests/errorbars/test_oc_coverage.py`

### OC-9. Magnetic cycles (Applegate) as a tested alternative  (P2)
**done** — (2026-11-12): `timeseries/applegate.py` from Völschow et al. 2016: ΔP/P = 4π K / P_mod, E_sec =
P_mod L, Tian et al. 2009's estimate and the two-zone energy (k₁ = 0.133, k₂ = 3.42) with the critical condition
(the Applegate parameter A ≤ 1) and the verdict. Tests: HW Vir, NN Ser, QS Vir, UZ For, V471 Tau, BX Dra (Tian and
two-zone within 5 %) and AW Her, HR 1099 (no solution) as in their tables. Their tables disagree with themselves for
BX Dra (ΔP/P half of 4π K / P_mod), V471 Tau (E_sec not P_mod L) and RU Cnc / SZ Psc (table 4 not from table 1):
the energies follow their printed inputs. **done** (2026-11-28): the damped sinusoid amplitude · exp(−(E − E_first)/τ)
· sin(…) is `ephemeris_models.fit(damping=τ)` (τ one more parameter in χ²ᵣ, BIC, AIC) and `damped_cycle` (period and
τ from find_cycle's period), weighed against the plain sinusoid by `compare` in the O−C window's Models tab
(`ui/oc_compare.py`); the panel: "Magnetic cycle (Applegate)…" in the Model stage (`ui/oc_applegate.py`: K and P_mod of
the third-body fit or of the comparison's sinusoid, the active star's M, R, T, L and the separation typed, Tian and
two-zone ratios, A and the verdict). Tests: `tests/test_oc_cyclic.py`:
`test_a_damped_cyclic_term_is_preferred_by_bic_and_its_decay_measured` (τ within 25 %),
`test_a_steady_cyclic_term_is_not_taken_for_a_damped_one`; `tests/ui/test_oc_models_tabs.py`:
`test_the_applegate_check_uses_the_third_body_term`.
- **Read first:** Applegate 1992; Lanza 2006 (MNRAS 369, 1773); Völschow et al. 2016 (the two-zone energy
  criterion and its fitting formulas).
- **Build:** for a cyclic term of period P_mod and amplitude A: ΔP/P = 2π A / P_mod; with the active star's mass,
  radius, temperature and luminosity (typed or MOD): the required change of the quadrupole moment, the angular
  momentum transfer, the energy ΔE and the ratio ΔE / (L P_mod) by Applegate's formulas and by Völschow's
  criterion; a verdict "energetically feasible / not feasible" with the numbers; cyclic but not strictly periodic
  modulations can be modelled with a damped / quasi-periodic sinusoid as an alternative to LTTE and compared by BIC.
- **Accept:** the worked examples of Völschow et al. (their table values for well-known systems) are reproduced
  within 5 %.
- **Files:** `timeseries/applegate.py`, `ui/oc/panels/models.py`, `tests/test_applegate.py`

### OC-10. Short-period triples: dynamical delays  (P3)
**partial** — done (2026-11-14): `timeseries/oc_dynamical.py` (`amplitudes`: the quadrupole dynamical amplitude
(1/2π)(m_C/m_ABC)(P₁²/P₂)(1−e₂²)^−3/2 and the light-time amplitude; `check`; `for_ltte_fit`: the third mass from the
fit's mass function with M₁ + M₂ = 2 M☉); the O−C window's third-body result adds a warning when the dynamical delay
reaches a tenth of the light-time one. Tests (tests/test_oc_dynamical.py): the warning fires for P₂/P₁ = 30, not
for 3000; amplitudes by hand. Left: the full dynamical term with the mutual inclination added to the LTTE model,
and its check against a published compact triple.
- **Read first:** Borkovits et al. 2015 (MNRAS 448, 946) and 2016 (MNRAS 455, 4136): the analytic dynamical term
  for hierarchical triples, its amplitude ∝ P₁²/P₂.
- **Build:** the quadrupole-order dynamical delay added to LTTE for P₂ / P₁ < ~100 with the mutual inclination as a
  parameter; a warning in OC-6 when the fitted P₃ makes the dynamical term comparable to LTTE (estimated
  amplitude ratio shown).
- **Accept:** the term reproduces the published curve of a known compact triple from its published parameters
  within the plot's accuracy; the warning fires for P₃ / P₁ = 30 and not for 3000.
- **Files:** `timeseries/oc_dynamical.py`, `tests/test_oc_dynamical.py`

### OC-11. Cyclic and general terms; periodogram of residuals  (P2)
**done** — (2026-11-12): `ephemeris_models.fit(cycles=…)` (sinusoids of given periods in cycles with the
polynomial, linear), `find_cycle` (χ² over a period grid, refined at its minimum), `cyclic_terms` (semi-amplitude,
error, phase), `dp_dt_days_per_myr`; the residual periodogram is `ltte.residual_periodogram`. Tests: an RR Lyrae's
0.3 d/Myr within 1σ in 60–78 % of 100 realisations; a 7000-cycle term found within 2 %. **done** (2026-11-28): the "Periodogram" results tab (`ui/oc_periodogram.py`:
`ltte.residual_periodogram` of every fit's residuals, the highest peak and its false-alarm probability) and "Fit the
highest peak as LTTE" (`fit_peak`: the third-body fit with P3 searched in peak / 1.25 … peak × 1.25; `run_fit(p3_range=)`,
the `timeseries.oc_fit` step's `p3_min` / `p3_max` for the MCMC task); the guide's case (guide 07, en and tr: the
practice minima's peak near 2900 d, then the button). Tests (`tests/ui/test_oc_models_tabs.py`):
`test_the_highest_residual_peak_seeds_a_third_body_fit_that_recovers_its_period` (an injected e = 0.3, 3000 d orbit),
`test_the_guides_case_the_practice_minima_peak_near_2900_days`.
- **Build:** sinusoid(s) + polynomial as a quick model (for first looks and for pulsators' O−C); the residual
  periodogram tab (OC-6.3) for every model; "Fit the highest peak as LTTE" one click; O−C of maxima for pulsating
  stars with the same tools (period change rates of RR Lyrae / δ Scuti / Cepheids in d/Myr; the Blazhko-like
  modulation via the periodogram).
- **Accept:** a synthetic RR Lyrae O−C with dP/dt = 0.3 d/Myr is recovered within 1σ; the guide shows the case.
- **Files:** `timeseries/oc_models.py` (cyclic terms), `timeseries/methods/gls.py` (residual periodogram), `tests/test_oc_cyclic.py`

### OC-12. Report: tables and figures for a paper, and for observers  (P1)
**partial** — done (2026-11-12): `timeseries/oc_report.py`: `paren` / `plusminus` (the error's two significant
digits), `parameter_table` (every model side by side, a dash where a model lacks a parameter; AASTeX deluxetable or
A&A table; the A&A text stored in the test), `next_minima` (primaries and secondaries in a window, from the linear
ephemeris or any model's prediction), `methods_text`. (2026-12-10) The two-panel figure: the O−C diagram's spec
(`OCPage._draw_oc`: O−C with the model curve(s), residuals below, shared epoch axis, years on top by `oc_years`)
written by the plot toolbar's "Publication figure…" through `ui/plot/publish`; symbols by kind and method
(`ui/oc_symbols.py` `point_series`: primary filled, secondary open via the new `SeriesSpec.hollow`, one palette colour
per method, one legend entry per (kind, method)); no figure before a fit; `tests/ui/test_oc_figure.py`
(`test_the_publication_figure_has_two_panels_years_on_top_and_a_legend_per_kind_and_method`,
`test_the_window_writes_the_figure_after_a_fit`). (2026-12-10) Predictions to Planning: "Send the ephemeris to
Planning" (OC-5, `ui/oc_to_planning`) adds the star as a Planning target with the fitted ephemeris, whose minima
Planning's own eclipse events show; "Next minima at my site" (OC-14, `ui/oc_minima_ahead`) now keeps the minima above
Planning's own altitude limit (the site profile's horizon, else 20°) in the astronomical night and lists them in a
house table (`table_rows`: kind, epoch, time in the minima's standard, UTC, altitude, σ from the fit's covariance;
its menu copies and exports CSV / LaTeX); `tests/ui/test_oc_minima_ahead.py`
(`test_the_table_keeps_the_observable_minima_above_planning_s_limit`,
`test_send_adds_the_star_to_planning_with_the_fitted_ephemeris`). Left: compiling the tables in both classes on CI,
the observers' submission layouts, the interface.
- **Ours now:** `ui/oc_page.py` → Export results (CSV / LaTeX through `ui/export.save_results`), the O−C plot's publication figure.
- **Build:** the minima table (OC-1.6 writers); the parameters table with errors in the journal style (value(err)
  and ± forms), for every fitted model side by side; the O−C figure through `ui/plot/publish` (two-panel: O−C with
  model, residuals; top axis in years; symbols by kind and method with a legend); the new ephemeris line; the
  methods text (ARC-11: which timing method, weights, time standard, models, sampler settings, references to cite,
  services used); "new minima of this work" as a separate table ready for IBVS / OEJV / BAVM-style lists and the
  B.R.N.O. / BAV submission layouts; predictions of the next minima for the coming month at the site (to Planning).
- **Accept:** the LaTeX tables compile in AASTeX and A&A classes (stored expected text); the figure passes the
  publication checks of ARC-6; every number in the table equals the session's value at the printed precision.
- **Files:** `timeseries/oc_report.py`, `timeseries/minima_table.py` (writers), `resources/methods/oc_*.txt`, `tests/test_oc_report.py`

### OC-13. Exoplanet transit timing in the same window  (P2)
**partial** — done (2026-11-12): `timeseries/transit_timing.py` on ephemeris_models: `decay` (linear against
quadratic: Ṗ in ms/yr, ΔBIC, the F-test), `drift` (the 1σ of future transits from T0, P and their covariance),
`tidal_q` (Q′★ as Patra et al. 2017: WASP-12's parameters give 1.8 × 10⁵ as Yee et al. 2020); periodic TTVs use
OC-11's `find_cycle`. Tests: a −30 ms/yr decay measured; a linear system gives a significant term in ≤ 4 % of 100.
Left: WASP-12 b from the published mid-times list (the list is not stored yet), the ExoClock export, the mode.
- **Build:** a "Transits" mode: mid-times (from PHO-26, EXO, ExoClock / ETD / literature lists) against a linear
  ephemeris; fit of a refined ephemeris with the covariance between T0 and P and the propagated uncertainty of
  future transits (the "ephemeris drift" plot); tests for a quadratic term (orbital decay: dP/dt in ms/yr with the
  tidal quality factor estimate) and periodic TTVs (periodogram with false-alarm level; sinusoid fit); export in the
  ExoClock / literature table style. Shares all machinery of OC-5, OC-8, OC-11.
- **Accept:** the published decay rate of WASP-12 b is reproduced from the published mid-times list within its
  error; a linear-only system gives no significant term.
- **Files:** `timeseries/transit_timing.py`, `ui/oc/panels/` (Transits mode), `tests/test_transit_timing.py`

### OC-14. From the literature's ephemerides to tonight  (P2)
**partial** (2026-11-28: "What changed since the catalogue ephemeris?" done — `timeseries/catalogue_check.against`, `ui/oc_catalogue_check.add_catalogue_check`, wired in `ui/oc_stages`; tests `tests/test_catalogue_check.py`, `tests/ui/test_oc_catalogue_check.py`. 2026-12-09: the next minima of the fitted linear / quadratic ephemeris with σ from its covariance (J C Jᵀ) and their observability by Planning's own `visibility.night` / `events` night by night — `timeseries/minima_ahead.predicted` / `tangent` / `at_site`, `ui/oc_minima_ahead.add_minima_ahead` ("Next minima at my site", 30 nights, needs Look up and the site profile; Send to Planning as before, now through `oc_to_planning.ephemeris_of_fit` + `tangent`); the star context line from the VSX look-up (name, type, maximum, period) — `ui/oc_catalogue_check.context`; tests `tests/test_minima_ahead.py`, `tests/ui/test_oc_minima_ahead.py`, `tests/ui/test_oc_catalogue_check.py::test_look_up_fills_the_star_context_line`. Open: GCVS / Kreiner ephemerides, the VSX range (MinMag is not read), Gaia distance, multiplicity notes, services' minima counts, recorded-response tests; Planning's target table keeps no σ, so the fit's errors are not sent.)
- **Ours now:** `planning/ephemerides.vsx` (VSX ephemeris look-up) used by the O−C window's Look up button.
- **Build:** the Minima stage's "Star" field resolves the star (services), shows the VSX / GCVS / Kreiner ephemeris
  and type, the Gaia distance, known multiplicity notes (WDS / literature flags when in SIMBAD), and how many minima
  each service has; "What changed since the catalogue ephemeris?" shows the O−C of the newest minima against it —
  the quickest answer to "is the ephemeris still good for planning?".
- **Accept:** for three stars the panel fills from recorded responses; offline it shows what the cache has.
- **Files:** `timeseries/star_context.py`, `services/{vsx,gcvs,simbad,gaia}.py`, `ui/oc/panels/minima.py`, tests with recorded responses

### OC-15. Joint analysis with the light and velocity curves  (P3)
**open**
- **Build:** links to MOD: e and ω from apsidal analysis as priors for the light-curve model and the reverse; LTTE
  orbit + third light + systemic-velocity drift checked for consistency in one summary table; a combined fit is out
  of scope until MOD supports timing as a data set (MOD-17).
- **Accept:** the summary table for a synthetic triple shows consistent third-body evidence from the three sides.
- **Files:** `timeseries/oc_consistency.py`, `models/` (links), tests

### OC-16. Speed and scale  (P3)
**open**
- **Build:** 10 000 minima (Kepler short-period binaries) plot and fit interactively: vectorised models, native
  Kepler solver, decimated drawing through `PlotView`; MCMC on 10 000 minima < 60 s.
- **Accept:** the budgets written here are met on the reference machine.
- **Files:** `tools/speed.py` cases, `timeseries/oc_models.py`, `native/` (Kepler solver use)

## Found while working

(agents add findings here with a proposed priority; the architect moves them into steps)

## Done

(history before 2026-11-09: `docs/history/HANDOFF-2026-11.md`; O−C window as interface I6d (4))
