# Calibration: plan

Read `PLAN.md` first, all of it, then `plans/architecture.md` "Conventions" and "Definition of done", then
`plans/interface.md` (rules, kit, anatomy, UI-16.2).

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

From raw frames to calibrated frames a measurement can trust: recognising and grouping frames, master bias / dark /
flat, overscan, linearity, defects, cosmic rays, fringes, illumination, error and mask planes, registration and
stacking, the detector's own numbers, and a report that says how good the calibration is. One engine serves the
Calibration window and the optional calibration stage of Photometry and Spectroscopy (PLAN.md §8).

**Goal:** every capability of IRAF `ccdred`, ccdproc, MaxIm DL's calibration, Siril's preprocessing and
AstroImageJ's Data Processor; plus what none of them gives: a plan the user can read and change before anything
runs, a quality report of the masters, and error / mask planes that reach the light curve and the spectrum.

## What the reference programs do

Read (never copied): IRAF `noao/imred/ccdred` (`ccdproc`, `zerocombine`, `darkcombine`, `flatcombine`, `combine`,
`mkfringecor`, `mkillumcor`, `mkillumflat`, `mkskycor`, `mkskyflat`, `ccdmask`, `ccdgroups`, `ccdhedit`,
`setinstrument` with its header translation files) and `images/immatch/imcombine`; ccdproc (Astropy, BSD:
`Combiner`, `subtract_overscan`, `trim_image`, `create_deviation`, `gain_correct`, `cosmicray_lacosmic`, `ccdmask`,
`ImageFileCollection`); Siril (`src/core/preprocess.c`, `src/stacking/`: rejection and normalisation,
`cosmetic correction`); AstroImageJ `Data_Processor.java`; MaxIm DL manual ("Set Calibration", calibration groups,
dark scaling None / Auto-Scale / Auto-Optimize, combine types); the Astropy CCD Data Reduction Guide (Craig & Chambers);
Howell, *Handbook of CCD Astronomy*; Janesick, *Photon Transfer*.

| Topic | IRAF ccdred | ccdproc | MaxIm DL | Siril | AstroImageJ DP | Ours now |
| --- | --- | --- | --- | --- | --- | --- |
| Frame types | `ccdtype` through an instrument translation file | header keyword filter (`ImageFileCollection`) | calibration groups auto-generated from headers | by file sequences the user builds | file-name patterns | header keywords of many capture programs, file name, 0 s = bias; arcs kept apart |
| Overscan / trim | `biassec`, `trimsec`, fit function and order, interactive | `subtract_overscan`, `trim_image` | — | — | — | BIASSEC / TRIMSEC / DATASEC, row-wise fit, ESO prescan; single amplifier only |
| Combine | average / median; reject none, minmax, **ccdclip**, **crreject**, sigclip, **avsigclip**, **pclip**; scale by mode / median / mean / exposure; zero offsets; weights; `nkeep`, `mclip`, `grow` | average / median / sum; minmax, sigma clipping, clip extrema; scaling function | average, median, sigma clip, SD mask | mean with percentile, sigma, MAD, median-sigma, winsorized, **linear-fit**, **GESD** rejection; additive / multiplicative normalisation with scale; weights by noise, FWHM, star count | average / median | clipped mean (median + MAD) for masters; stack: sigma, MAD, winsorized, min-max, percentile; mean / median / sum; noise weights; GPU |
| Dark | scaled by exposure | scaled by exposure | none / auto-scale (exposure) / auto-optimise (least variance) | dark optimisation (least noise), hot-pixel cosmetic correction | scaled by exposure | exposure scaling, optimisation (least variance), nearest temperature within a tolerance |
| Flat | per filter; `mkskyflat`, `mkillumflat` for illumination; `minreplace` | per filter | per filter and rotator angle | per filter; flat-dark | per filter | per filter, nearest in time; dead pixels below 5 % → NaN |
| Fringes | `mkfringecor`, `fringecor` scaled | — | — | — | — | none |
| Defects | `fixpix` with a bad-pixel file, `ccdmask` | `ccdmask`, mask planes | bad-pixel maps, bloom removal | cosmetic correction from the dark | outlier removal | defect map from dark (hot) and flat (dead), repaired by neighbours |
| Cosmic rays | `cosmicrays`, `crmedian`, `lacos_im` | L.A.Cosmic (astroscrappy), median | — | — | threshold outlier removal | L.A.Cosmic (astroscrappy) on request |
| Errors and masks | optional variance in `apall` only | `CCDData` uncertainty and mask carried by every operation | — | — | — | none carried |
| Linearity | — | — | — | — | polynomial correction | polynomial correction when coefficients are given |
| Detector numbers | `findgain` (gain and read noise from two flats and two biases) | — | — | — | — | none |
| Colour sensors | — | — | calibrate Bayer planes | CFA-aware, X-Trans fix, equalise CFA | photometric debayer | superpixel split, CFA repair, DSLR raw |
| Report | log file | — | — | — | log | list of problems and missing frames |

## What we already have (do not redo)

- `calibration/frames.py` (classification), `matching.py` (plan with reasons), `masters.py` (formulas above,
  overscan fit, linearity, dark optimisation, defect map, block-wise reading, GPU combine), `steps.py`
  (`calibration.scan`, `calibration.run`, `stacking.stack`, `stacking.drizzle`), `stacking.py` (FFT and star-pattern
  alignment, rejections, normalisation, weights, coverage), `starmatch.py`, `drizzle.py`, `io/bayer.py`.
- Validated: identical to IRAF `ccdred` on LCO frames (0.000 ADU), 0.92 ADU per pixel from LCO's BANZAI; Palomar LFC
  and thermo-electric MaxIm nights of the Astropy guide reduce.
- Window: `ui/calibrate_page.py` in its area window with menus Frames, Masters, Process, Send.

## Decisions

- Calibrated frames are written as multi-extension FITS: `SCI` (float32), `VAR` (float32, variance in ADU²), `DQ`
  (uint8 flags) — CAL-13. A setting writes plain single-image FITS for other programs (the planes are then dropped
  and the header says so).
- Raw files are never changed. Outputs go to a folder the user sees before the run, with an estimate of the size.
- The plan (which master for which light, and why) is always shown before running and can be edited.
- CMOS guidance is built in: darks are matched by exposure, gain, offset and temperature and not scaled unless the
  user asks; flat-darks are used for flats when present.

## To ask the owner

- Which capture programs and cameras the owner's group uses besides MaxIm DL at TUG (to fill CAL-2's header table
  from real files).

## For the owner to try

- After CAL-W: calibrate one of your nights in the new window; look at the Plan tab before pressing Calibrate and
  say whether its reasons are clear.
- After CAL-9: run "Measure the camera" on two flats and two biases of your camera and compare with the maker's
  sheet.

## Data used

- `data/calibration/palomar-lfc` (overscan, darks in a sub-folder, two filters); the thermo-electric MaxIm night
  (Zenodo 3245296); LCO raw frames with BANZAI products (`data/photometry/qatar1-lco` notes).
- To add: a night with I- or z-band fringing and its fringe frame (CAL-10); a multi-amplifier, multi-extension
  mosaic night (CAL-4); a CMOS night with amp glow, flat-darks and no bias (CAL-3); a flat exposure series for
  linearity and the photon-transfer curve (CAL-9); a DSLR raw night.

## Steps

Order of work: CAL-W, then P1: 1, 2, 3, 13, 8, 5, 6, 12, 4, 14, 23; P2: 7, 9, 10, 11, 15, 16, 17, 19, 21, 22;
P3: 18, 20.

### CAL-W. The Calibration window on the new anatomy  (P1)
**partial** — done (2026-11-28), the extra accept's clicks: a folder dropped on the window is scanned at once
(`main_window._opener` → `calibrate`, Settings → Automatic steps "calibration.scan_on_folder"), the run moves the
rail to Review when it calibrated anything (`stage_boxes.calibration_stages`); drop → Plan rows → toolbar Calibrate
→ Review's before / after in two actions (`tests/ui/walks/test_walk_calibration_three_clicks.py`, en and tr; the
harness's `drop`). Done (2026-11-28), the grey paragraphs: the Frames stage's two `help_line` lines (the folder
layout, the type detection) left `calibrate_page.py`; their text is the guide topic `calibration-1-scan-raw-frames`
(four languages) the Help panel shows on F1 in the stage; no other stage had one
(`tests/test_ui.py::test_the_calibration_window_has_no_grey_paragraph`).
- `plans/interface.md` UI-16.2: stages Frames, Check, Masters, Calibrate, Review, Continue; groups tree with a
  preview; result tabs Plan, Problems, Report, Log.
- **Extra accept:** on the practice night: drop the folder → the plan is shown → one click calibrates → Review
  shows before / after — **three clicks**; every grey paragraph of the old page is gone from the panel and found in
  the Help panel.
- **Depends on:** ARC-4.5, ARC-5, ARC-7, ARC-8, UI-1 … UI-4.
- **Files:** `ui/calibration/{window,controller,state,menus}.py`, `ui/calibration/panels/{frames,check,masters,calibrate,review,continue_,plan,report}.py`, `tests/ui/walks/calibration.py`, guide 04

### CAL-1. Frames stage: groups, previews, any folder layout  (P1)
**partial** — done (2026-11-14), items 1 and 3's engine: `calibration/groups.py` (`group`: by type, filter,
exposure, binning, read-out, temperature within the tolerance and night; `stats`: the central 512 × 512's median,
noise, extremes and saturated share, cached by path and time; `outliers`: level or noise off the group, a flat
outside 20–80 % of saturation, each with its reason). Tests (tests/test_frame_groups.py): a flat folder and typed
sub-folders give the same groups; a 95 % flat and an odd bias are marked; two nights give two nights of groups.
Done (2026-12-10), "Leave out" / "Change type" as session edits: the frame table's right-click menu (Leave out, Use
again, Change type ▸ light / bias / dark / flat / arc lamp; the double-click on a type goes the same way) keeps the
edits on the page by path (`ui/calibrate_edits.py`: `leave_out`, `change_kind`, `with_kinds`, `used`, `grey`),
undoable, kept by a rescan, never written to the files; a left-out row stays, greyed, with "(left out)"; the run,
the plan's warnings and the size estimate get `used`
(`tests/ui/test_calibration_frame_edits.py`). Left: the groups tree with previews and histograms, the threaded
statistics after the headers, the speed target.
- **Reference:** MaxIm DL's calibration groups (type, filter, exposure, binning, temperature, count, auto-generated);
  ccdproc `ImageFileCollection.summary`; IRAF `ccdlist`, `ccdgroups`.
- **Ours now:** `calibration.scan` returns frames and problems; a flat table of files.
- **Build:**
  1. `calibration/groups.py`: frames grouped by (type, filter, exposure, binning, read-out settings, temperature
     rounded to the tolerance, sub-frame, camera, night); night = local noon-to-noon date from the site profile or
     the header longitude; each group has count, time span, median level and noise from a fast read of the central
     512 × 512 (thread pool, cached by path + mtime).
  2. Any layout works: one folder, type sub-folders (`Bias/`, `Dark_60s/`, `Flat_V/`, `Light/`), date sub-folders,
     several nights at once; pictures (JPEG / PNG / TIFF / raw) follow the existing rules; compressed FITS (`.fz`,
     `.gz`, `.Z`) as today.
  3. Groups tree (kit `TableView` in tree mode): tick boxes for use; a click previews the group's first frame, a
     click on a file its own frame, with median, noise, minimum, maximum, saturated fraction and a histogram;
     outliers inside a group (level or noise beyond 5 robust σ of the group, flats outside 20–80 % of saturation,
     lights mis-typed as flats) get an amber mark with the reason and "Leave out" / "Change type".
  4. Changing a frame's or a group's type, filter or exposure is an edit of the session (undoable), never of the
     file; "Write these corrections into copies…" is offered (CAL-23).
  5. Scan speed: headers only first (the table appears), statistics after, 16 threads for I/O.
- **Accept:** the four layouts above of the same night give the same groups (test builds them from the practice
  night); 2000 files appear in the table in < 3 s and their statistics within 30 s; a flat that is 95 % saturated
  is marked with its reason; a mixed two-night folder gives two nights of groups.
- **Files:** `calibration/groups.py`, `calibration/steps.py`, UI frames panel, tests.

### CAL-2. Header conventions as data, and the user's own rules  (P1)
**partial** — done (2026-11-14), items 3 and 4's engine: `calibration.scan` takes `rules` ([{key, value, kind}],
over the built-in conventions) and `filter_aliases` (names that mean one filter); `frames.why` says in words what
decided a frame's kind (a user rule, a keyword, the file name, no exposure, nothing). Test
(tests/test_header_rules.py). Left: the conventions table as data with stored headers of every program, the
Settings → Files "Header rules" panel kept in the equipment profile, "Why is this frame a …?" in the Inspector.
- **Reference:** IRAF `setinstrument` translation files (`subsets`, `imagetyp` mapping per instrument); ccdproc
  keyword filters; N.I.N.A., SharpCap, KStars / Ekos, MaxIm DL, SGP, Voyager, APT, ASIAIR, CCDCiel, Prism, TheSkyX
  header habits; ESO, LCO, NOT, TUG observatory conventions.
- **Ours now:** keyword lists inside `frames.py` and `hdr.py`.
- **Build:**
  1. `resources/headers/conventions.toml`: for each concept (type, filter, exposure, temperature, set point,
     binning, gain, offset, read-out mode, date / time, object, coordinates, site, pier side, rotator angle, focus
     position, airmass, sub-frame, Bayer pattern, amplifier sections) the keywords in order of trust and the value
     maps (`"Dark Frame" → dark`, `"zero" → bias`, `"comp" → arc`, `"skyflat" → flat` …), per writing program where
     they differ (`SWCREATE` / `PROGRAM` / `CREATOR` / `ORIGIN` detected first).
  2. `calibration/frames.py` reads the table instead of in-code lists; a test replays a stored header of every
     program listed (collected from public sample files, each noted in `data/reference/headers/SOURCE.md`).
  3. Settings → Files → "Header rules": the user adds a rule for their instrument ("keyword `OBSTYPE` value `SKY` is
     a flat"; "filter names `Clear, L, Lum` are the same filter"); rules are stored in the equipment profile
     (ARC-16) and exported / imported.
  4. "Why is this frame a …?" in the Inspector: the keyword and rule that decided.
- **Accept:** every stored header classifies as its `SOURCE.md` says; a user rule changes the classification and
  survives a restart; removing the rule restores it (undo).
- **Files:** `resources/headers/conventions.toml`, `calibration/frames.py`, `hdr.py`, settings panel, tests.

### CAL-3. CMOS-correct matching: flat-darks, no forced bias, no blind dark scaling  (P1)
**partial** — done (2026-11-14), item 3: `quality.amp_glow` (the brightest corner of a master dark against its
centre) is in every dark's report, and `calibration.run` returns "scaled_glow" — darks with glow whose exposure
differs from the lights' (scaling them leaves the glow wrong); the Calibration window says which and offers the
choice in words. Test (test_cal_quality: a 300 s dark with a glowing corner and 60 s lights). Done (2026-12-11),
items 4 and 1 but the sensor table: the camera profile's `sensor` ("unknown", "CCD", "CMOS"; set by the user in
Settings → Profiles, passed by the Calibration window); `calibration.run`'s `sensor` and `scale_darks` ("auto": off
for CMOS, on otherwise; "on" / "off" as asked — `matching.scales`); flats take a flat-dark, a dark within 10 % of
their exposure taken raw (`matching.flat_dark`, `FLAT_DARK_RTOL`, `masters.dark_for`'s `rtol`), else bias and a
scaled dark as before; `make_plan` asks for no bias when the light's dark has its exposure and its flat has a
flat-dark (`_no_bias_needed`); a raw dark is not in "scaled_glow". The constant offset from the header OFFSET is not
done: the code reads OFFSET only as a read-out setting, not as a level in ADU, so a night without bias and flat-darks
still takes the flats raw and says the bias is missing. Tests (tests/test_cal_cmos.py: a CMOS night without bias,
glow growing as t^1.6, < 0.2σ residual; no flat-darks → the bias still asked for; 300 s darks: left out for CMOS,
scaled for CCD and when forced on, with the glow warning and the predicted corner residual; test_ui
`test_settings_profile_filled_from_a_header`: the sensor kept per profile). Done (2026-12-11): the Calibration
window's check box "Scale darks to the lights' exposure" (`ui/calibrate_dark_scaling.py`: `add_dark_scaling`,
ticked unless the profile's sensor is CMOS; `scale_params` sends `scale_darks` "on" / "off"). Left: item 2 (the
matching score: its penalty weights are not written down), the sensor guessed from INSTRUME (no maker's page found
that states one sensor kind for a whole camera line — zwoastro.com's pages name CMOS per model only — so no row of the
table is verified) and `resources/cameras.toml` (no model data in the repo).
- **Why:** most new amateur and many observatory cameras are CMOS: bias frames are unstable at the shortest
  exposure, amplifier glow does not scale with time, gain and offset change the pattern.
- **Reference:** Siril's and PixInsight's guidance for CMOS (darks at the lights' exposure, gain, offset and
  temperature; "dark flats" at the flats' exposure instead of bias); MaxIm DL group properties; camera makers'
  notes on amp glow (Sony IMX sensors).
- **Ours now:** matching by size, binning, read-out settings; temperature tolerance; dark scaling when exposures
  differ; flats take bias and scaled dark.
- **Build:**
  1. Sensor kind per camera profile (CCD / CMOS / unknown; guessed from `INSTRUME` and the sensor table
     `resources/cameras.toml` with common models) drives defaults: CMOS → `dark_scaling = off`, flats calibrated
     with flat-darks (darks of the flats' exposure ± 10 %) when present, else with bias, else with a constant
     offset from the header `OFFSET` / pedestal with a warning.
  2. Matching score made explicit and shown: each candidate master gets penalties for exposure ratio, temperature
     difference, gain / offset mismatch, age in days, and the plan shows the chosen one with its penalties and the
     runner-up.
  3. Amp-glow check: the master dark's corners against its centre; when glow is seen and the plan would scale a
     dark, the plan warns ("this dark has amplifier glow: scaling it from 300 s to 60 s leaves the glow wrong; take
     60 s darks or accept the residual") — the user decides.
  4. A night without bias runs without complaint when darks match the lights' exposure (raw-dark path) and flats
     have flat-darks.
- **Accept:** synthetic CMOS night (glow that grows non-linearly with time): the default plan uses matched darks
  and flat-darks and leaves < 0.2σ residual; forcing scaling leaves the predicted residual and the warning was
  shown; the CCD validations stay identical to IRAF.
- **Files:** `calibration/matching.py`, `masters.py`, `resources/cameras.toml`, UI plan tab, messages, tests.

### CAL-4. Several amplifiers and multi-extension mosaics  (P1)
**partial** — done (2026-11-14), the amplifiers: `calibration/amplifiers.py` (`layout` from DATASECn / BIASSECn /
DETSECn / GAINn; `join`: each amplifier's own overscan fit removed, scaled to the first's gain, placed by DETSEC).
Test (tests/test_amplifiers.py): two amplifiers with different bias levels and gains join with a step below 0.1σ.
Done (2026-12-10), the run: a frame whose header names several amplifiers is read
through `amplifiers.Joined` (row blocks, each amplifier's overscan fitted once) by `masters._layout` / `_rows` /
`load`, for lights and masters alike, its header from `amplifiers.joined_header` (DATASECn / BIASSECn removed, GAIN of
amplifier 1); a night whose lights hold several image extensions runs once per extension (`masters.extension`,
`masters.image_hdu`; `calibration/extensions.py` `run`, masters per extension in `<EXTNAME>/masters`) and every light
is written back with the same extensions and names (`extensions.write_back`, one extension at a time). Tests
(tests/test_calibration_extensions.py): a two-amplifier night equals each amplifier calibrated by hand with a step
below 0.1σ; a two-extension night equals each chip calibrated as a single-image night, the output keeping CCD1 /
CCD2. Left: joining a mosaic's extensions by DETSEC on request; VAR / DQ planes, the masters library and colour
splitting on a multi-extension night; the Palomar LFC reference (needs stored data); crosstalk (no coefficients in
the repo); Photometry / Images opening a chosen extension.
- **Reference:** IRAF `mscred` (`ccdproc` per extension, `AMPSEC`, `DETSEC`, `CCDSEC`, crosstalk), ccdproc examples
  for multi-amp frames, ESO and LCO multi-amp headers, Palomar LFC (six chips).
- **Ours now:** one BIASSEC / TRIMSEC per frame; the first image HDU is used.
- **Build:** per-amplifier sections from `BIASSECn` / `DATASECn` / `AMPSECn` / `DETSECn` or `BIASSEC` per extension;
  overscan fitted per amplifier; gains per amplifier (`GAINn`) normalised so that the joined frame is in one unit;
  extensions processed independently with the same plan and written back as a MEF with the same structure, or
  joined into one image by `DETSEC` on request (gaps as NaN with the DQ no-data bit); every later tool (Photometry,
  Images) opens a chosen extension or the joined frame.
- **Accept:** a synthetic two-amplifier frame with different bias levels and gains calibrates to a seamless sky
  (step at the boundary < 0.1σ); the six-chip Palomar LFC set calibrates chip by chip with results equal to ccdproc
  run per extension (reference stored); memory stays block-wise.
- **Files:** `calibration/masters.py` (`_layout`), `io/fits.py`, tests.

### CAL-5. Combine and rejection: every method of the reference programs  (P1)
**partial** — done (2026-11-14), item 1's missing methods: `calibration/combine.py` (`minmax`, `ccdclip`,
`crreject`, `avsigclip`, `pclip`, `linear_fit`, `gesd`, with `nkeep`, mean or median, and the frames kept per
pixel). Tests (tests/test_combine_methods.py): minmax, ccdclip, crreject, pclip and the generalised ESD equal a slow
per-pixel statement of their definitions exactly; a cosmic ray in one of five darks removed by ccdclip, crreject,
avsigclip and gesd; linear fit keeps a sky drifting through 25 frames and drops the hit. Done (2026-11-28), the rest
of item 1's engine: `combine()` keywords `grow` (disc radius, same frame, before nkeep), `scale` / `zero` (none / mode /
median / mean / exposure / per-frame header values; `scale_and_zero`, statistics over `region`; mode is Pearson's
3 median - 2 mean; factors normalised to the first frame: our choice, the repo does not state IRAF's) and `weights`
(none / exposure / noise 1/sigma^2 from the MAD / header values; mean only). Tests (tests/test_combine_methods.py):
`test_grow_rejects_the_neighbours_within_the_radius_in_the_same_frame`, `test_scale_zero_and_exposure`,
`test_noise_weights_equal_the_direct_formula`. Done (2026-11-28), item 2 for the masters: `calibration/master_method.py` (`choose`, `pick`, `combine_block`;
`combine.sigclip`, MAD scale with per-side limits) and the run param `master_combine` (auto | as before | one
rejection for all; Settings `calibration.master_combine`; default auto): bias avsigclip (< 10 frames) else sigclip,
dark sigclip high side only, ccdclip high side only when the gain (EGAIN, not the often-meant-as-setting GAIN) and
read noise are known, flat (each frame scaled by its median) minmax (< 5) else sigclip; fewer than 3 frames: none;
"as before" is the old clipped mean bit for bit; the method is in each master's COMBINE and the run's
`master_methods`. Tests (tests/test_master_method.py): `test_the_chooser_follows_the_rule`,
`test_a_cosmic_ray_in_a_dark_stack_is_removed_on_the_high_side_only`,
`test_flats_of_different_levels_are_scaled_and_a_star_is_rejected`,
`test_as_before_equals_the_old_clipped_mean_and_the_header_says_so`. Done (2026-12-12), item 2 for the stacks:
`master_method.choose_stack` (Siril's advice: winsorized < 15 frames, linear_fit 15–50, gesd > 50) behind the new
`stacking.stack` rejection "auto" (the default stays "sigma": no result changes silently); linear_fit and gesd in
`stacking.reject` by pixels of equal coverage (`_by_coverage`, CPU only); the rejection used is in STACKMTH and the
step's new output "rejection". Done (2026-12-12), item 3's rejection maps: `combine.rejection_maps` (kept, low, high
per pixel, int16; the side is the value's against the pixel's median, so minmax counts to the side it dropped and
high-only methods fill only the high map), `combine(return_maps=True)`, the step parameter `rejection_maps` (off by
default; `stacking.save_maps`: <stack>_kept / _low / _high next to the stack, output "rejection_maps"; the
stack itself is unchanged by them). Tests (tests/test_stack_defaults.py): `test_the_stack_chooser_follows_the_rule`,
`test_auto_on_twenty_frames_is_linear_fit_and_says_so`, `test_a_cosmic_ray_shows_in_the_high_map`,
`test_the_step_writes_the_maps_and_the_stack_is_unchanged`, `test_linear_fit_in_a_stack_with_partly_covered_pixels`.
Left: GPU twins, the IRAF imcombine reference images, the Masters stage's choice.
- **Reference:** IRAF `imcombine` help (the definitive description; its parameter file: `combine = average |
  median | lmedian | sum | quadrature | nmodel`, `reject = none | minmax | ccdclip | crreject | sigclip | avsigclip |
  pclip`, `nkeep 1`, `mclip yes`, `grow 0`, `sigscale 0.1`): `minmax` (nlow, nhigh), `ccdclip` (σ from the
  noise model: read noise, gain, sensitivity noise), `crreject` (ccdclip rejecting only high), `sigclip`,
  `avsigclip` (σ ∝ √signal with the proportionality estimated per line — for few frames), `pclip` (percentile),
  `nkeep`, `mclip` (median vs mean as centre), `grow`; scaling and zero offsets by mode / median / mean / exposure;
  weights. Siril: winsorized σ, linear-fit clipping (a line through the sorted pixel stack; robust to gradients
  between frames), generalised ESD test (Rosner 1983) for large stacks. ccdproc `Combiner`.
- **Ours now:** masters: clipped mean about the median with MAD scale; stacks: sigma (IRAF sigclip), MAD,
  winsorized, min-max, percentile; normalisation none / additive / multiplicative; noise weights.
- **Build:**
  1. `calibration/combine.py` (one module for masters and stacks): rejections `none`, `minmax`, `sigclip`,
     `avsigclip`, `ccdclip`, `crreject`, `pclip`, `mad`, `winsorized`, `linear_fit`, `gesd`; `nkeep`, `mclip`,
     `grow` radius (reject neighbours of a rejected pixel in the same frame); centre mean / median; combination
     mean / median / sum; scale and zero by none / mode / median / mean / exposure / a header keyword; weights none
     / exposure / 1/noise² / a header keyword; the statistics region (whole frame or a section).
  2. Defaults that are right without thought: bias → `avsigclip` (< 10 frames) or `sigclip`; darks → `sigclip`
     high-only 3σ (cosmic rays), `ccdclip` when gain and read noise are known; flats → scale by mode (median),
     `sigclip` 3σ both sides (stars in twilight flats), `minmax` for < 5 frames; science stacks → `winsorized`
     (< 15 frames), `linear_fit` (15–50), `gesd` (> 50), as Siril advises.
  3. Outputs besides the combined image: the number of frames kept per pixel, and low / high rejection maps on
     request (as Siril).
  4. GPU twins (`compute/stack.py`) for the new methods where they are per-pixel (`avsigclip`, `ccdclip`,
     `linear_fit`); `gesd` CPU only unless measured worthwhile.
  5. Masters stage: one "Method" choice per master type with the default named "Automatic (sigclip: 20 frames)";
     the options are folded.
- **Accept:** for each method a test against a direct, slow NumPy statement of the IRAF / Siril definition;
  `sigclip`, `avsigclip`, `ccdclip`, `minmax` equal IRAF `imcombine` on 10 real bias and 10 dark frames within 1e-4
  ADU (reference images' statistics and 1000 sampled pixels stored); GPU equals CPU within 1e-5 relative; a cosmic
  ray in one of five darks is removed by the default.
- **Files:** `calibration/combine.py`, `masters.py`, `stacking.py`, `compute/stack.py`, tests.

### CAL-6. The quality report of the masters and of the calibration  (P1)
**partial** — done (2026-11-14), item 1 and its place in the run: `calibration/quality.py` (`level_noise` with the
excess over σ/√N, `banding`, `hot_pixels`, `dark_current`, `flat_levels`, `dust` (binned for large flats: a 4k
flat in 1.6 s), `flat_noise`, `report` per kind with ok / amber); `calibration.run` returns each master's report
("quality"), and the Calibration window lists every amber check in its problems box. Tests
(tests/test_cal_quality.py): banding 2 ADU, 500 hot pixels, 0.1 e⁻/s, a flat at 95 % of full well and a 3 % mote
each reported within 10–15 %; a clean bias all green; a run on frames with a 6 % mote says so. Done (2026-12-10),
item 2 and item 5's `QC*` keywords: `quality.leave_one_out` (the first input calibrated by `masters.calibrate` with
the master the run's own `_master` makes from the others; flats and darks of ≥ 3 frames, in `steps._quality`),
`quality.large_scale_rms` (RMS of the normalised residual's medians in blocks of 1/32 of the shorter side, ≥ 8 px;
amber ≥ 0.3 %), the dark's residual counted with `hot_pixels`' 10 σ; `quality.qc_header` writes every value as a
`QC*` keyword (QCLEVEL, QCNOISE, QCBAND, QCGLOW, QCHOT, QCDARK, QCFLATLV, QCDUST, QCRESFLT, QCRESHOT) in
`steps._save_master`. Tests (tests/test_cal_quality.py): a ±1 % tilted flat 0.58 % and amber, clean flats green;
50 hot pixels of one dark counted within 10 %; a run's masters carry the QC keywords of their report. Done
(2026-12-10), item 4: `calibration/lights_report.py` (`add`, `left_out`, `summary`): per group of lights (filter,
exposure, binning) the median sky and robust σ of the raw and calibrated frames (every 4th pixel), the pixels the
defect repair changed, the cosmic rays (connected groups of the cosmic-ray mask), the lights the run could not read
(`steps._read_light`: left out with the reason instead of stopping the night); `calibration.run` returns it as
`lights_report`, the review tab says one line per group (`calibration_checks.lights_lines`). Tests
(tests/test_cal_lights_report.py): sky before / after within 1 % through bias + dark + a vignetted flat and the
noise lower; 35 cosmic rays counted within 10 %; an unreadable light listed as left out. Done (2026-12-12), item 3
and the input flats' levels in the run: `quality.compare_masters` (bias: change of level and noise; dark: change of
level / exposure of bias-subtracted darks; flat: correlation of the normalised flats binned 4×, motes of one with none
of the other within 5 px), `library_use.earlier_checks` (the library's latest master of the set-up dated before the
new one, `Library.best(before=True)`), added to each master's report in `steps._quality`; our own marks, a design
choice and not a published limit (`quality.LIBRARY_LIMITS`): amber when the bias level moved > 3 ADU, the dark
current > 20 %, the correlation < 0.98 or any mote moved. `steps._flat_inputs`: each input flat's median
(`groups.stats`) against its SATURATE / DATAMAX, else the run's saturation (camera profile); the flats outside 20–80 %
named (`flat_levels`' "frames", a line in the review tab), none known: the median in ADU and "saturation level
unknown" (`flat_input_level`, QCFLATAD); `calibration_checks.quality_lines` (moved from the page). Tests
(tests/test_cal_quality_library.py): a bias moved by 5 ADU amber, by 1 ADU not; a dark current +30 % amber; a moved
mote amber, the same flat not; a run with flats at 90 % of SATURATE names them and compares its bias with the
library's; a run without SATURATE says unknown. Left: item 5 (the report tab with pictures and PDF), the real LCO
masters.
- **Ours now:** the Problems list after a run (groups that failed, missing frames); no statistics of the masters.
- **Why:** no reference program tells the user whether the calibration is good. A bad flat ruins a night silently.
- **Reference:** LCO BANZAI and ESO pipeline QC parameters (bias level and noise, structure, flat levels, number
  of saturated pixels); CCD Inspector's flat-field views; Howell ch. 4.
- **Build:**
  1. `calibration/quality.py`, per master: level, noise of the master against the expected `σ_single / √N`, and
     the excess (pattern noise); row / column structure (medians along both axes, RMS of each; banding flag);
     a low-resolution image of the master (for a "surface" picture); count of hot, cold and unstable pixels (pixels
     whose scatter across the input frames is > 5 × the median scatter); for darks: dark current in e⁻/px/s (with
     the gain) and its doubling temperature when darks at several temperatures exist; for flats: vignetting profile
     (radial median), strongest dust motes (location, depth), illumination tilt, the level of each input flat (range
     20–80 % of full well advised), the flat's own noise against photon noise ("this master flat adds 0.12 % noise
     per pixel; stars measured over 80 pixels gain 0.013 %").
  2. Residual test: one input flat calibrated with the master made from the others → RMS of the result's large-scale
     structure (should be < 0.3 %); one dark calibrated with the master from the others → hot-pixel residual.
  3. Comparison with the library (CAL-7): change of bias level, dark current, flat pattern (correlation of the
     normalised flats; dust that moved) since the last masters of the same set-up.
  4. After the run: for every group of lights the sky level and noise before and after, the count of repaired
     pixels, cosmic rays found, frames left out and why.
  5. Report tab: a table per master with green / amber marks and one-line explanations; pictures of each master;
     "Save the report (PDF / HTML)" for the night's log; values also in the masters' headers (`QC*` keywords).
- **Accept:** synthetic masters with a known defect of each kind (banding 2 ADU, a flat taken at 95 % full well,
  dust mote of 3 %, 500 hot pixels, dark current of 0.1 e⁻/s) are each reported with the right number within 10 %;
  the real LCO masters produce a report with no red mark; report of 30 masters < 5 s.
- **Files:** `calibration/quality.py`, steps (outputs), UI report tab, `ui/plot/publish` use, tests, guide 04.

### CAL-7. A library of masters across nights  (P2)
**partial** — done (2026-11-14), the engine: `calibration/library.py` (`Library`: masters copied in and indexed from
their headers — kind, size, binning, read-out, temperature, exposure, filter, date; `best` for a light: same size /
binning / read-out, a dark of the exposure and temperature, a flat of the filter, the nearest in date, with its
age and validity (bias 90 d, dark 90 d, flat 7 d; an older one offered marked); `retire`; `compare`: the ratio of
two masters and the dust shadows that moved). Tests (tests/test_master_library.py). Done (2026-11-28): Settings →
Files `calibration.library_folder` (default `masters` in the settings folder) and `calibration.add_to_library` (on);
`calibration/library_use.py` (`fill`: for what the night lacks, `Library.best` per kind — within validity it is used and
marked "from the library, 12 days old", outside it only listed in amber with what is done instead; the night's own
masters always win; each library master read once; `add_masters`: the run's masters filed, not twice, "n masters added
to the library"; `shown_plan` for the Calibrate page's notes and Plan tab); step param `library_folder`, output
`library_used`. Tests (tests/test_calibration_library_use.py). Done (2026-12-10): the Library dialog — Calibration →
Process → "Library of masters…" (`ui/library_dialog.py`, `LibraryDialog`): the masters in a house table (kind, filter,
exposure, temperature, binning, read-out, date, age in days, valid by the library's own `valid` days, retired, file);
"Compare two…" (two of the same kind and size, off the window's thread) shows the ratio image and its mean / median /
std and the dust shadows that moved (`compare` now returns `ratio` and `ratio_mean`); "Retire"; "Delete…" after a
question naming the files (`Library.delete`: the file and its index entry); a folder without a library shows an empty
table and a note. Tests (tests/test_library_dialog.py). Left: QC values in the index (left out), a camera rotation
(`ROTATANG`) ending a flat's validity.
- **Reference:** MaxIm DL keeps calibration groups between sessions; N.I.N.A.'s flat and dark libraries; observatory
  pipelines select masters by date validity.
- **Build:** `calibration/library.py`: a folder (Settings → Files) with masters filed by camera / binning / gain /
  offset / temperature / exposure / filter / date, an index (SQLite) with their QC values; after every run "Add
  these masters to the library" (default on); the plan uses library masters when the night has none or too few
  (marked "from the library, 12 days old") within validity rules per type (bias 90 days, dark 90 days, flat 7 days
  or until the camera was rotated — `ROTATANG` / a profile note; all editable); a Library dialog to browse, compare
  two masters (ratio image, difference statistics), retire or delete.
- **Accept:** a night with lights only calibrates from the library with the reasons shown; a flat older than its
  validity is offered with an amber mark, not used silently; two masters' comparison of a moved dust mote shows it.
- **Files:** `calibration/library.py`, `calibration/matching.py`, `ui/calibration/dialogs/library.py`, `tests/test_master_library.py`

### CAL-8. Bad-pixel masks as files, cosmetic correction choices  (P1)
**partial** — done (2026-11-14), the engine: `calibration/badpix.py` (`bad_lines`: whole bad columns and rows;
`from_masters`: the masters' defect map with them; `read` / `write`: a FITS mask image or IRAF text regions
"x1 x2 y1 y2", round trip exact; `repair`: none / neighbours / along the rows). Tests (tests/test_badpix.py): a
bad column, 300 hot pixels and a dead cluster all masked with hardly anything else; both formats round trip;
repairs within the noise on a smooth sky; "none" leaves the data. Done (2026-12-10), the run's choice and the DQ
plane: step param `defect_repair` (neighbours, as before / rows / none: flag only), `steps._repair` (per colour on a
mosaic), `planes_out.frame` (DQ BAD when flagged, REPAIRED when repaired, never both; CALDEF's comment says which),
the Calibrate page's choice (`ui/calibrate_defects.py`). Tests (tests/test_calibration_defect_repair.py):
neighbours equals the old repair exactly, rows mends a hot column within the noise, none leaves the data and sets
BAD only, the page passes the choice. Left: Siril lists and DS9 regions, the ccdmask method on two flats, the
library per camera and binning.
- **Reference:** IRAF `fixpix` and its bad-pixel file formats (text regions; mask images `.pl`), `ccdmask` (from a
  flat ratio); ccdproc `ccdmask` (after IRAF); Siril cosmetic correction (hot / cold sigma from the dark, or a list
  file); MaxIm DL bad-pixel maps and column repair.
- **Ours now:** `masters.defect_map` (hot from dark, dead from flat), `repair` by neighbour medians.
- **Build:** `calibration/badpix.py`: mask sources combined by OR: from the master dark (hot: > median + n σ;
  unstable), from the flat (dead / low: < x of the median; `ccdmask` method on the ratio of two flats of different
  level for non-linear pixels), from a user file (FITS mask image of the same geometry, IRAF text regions `x1 x2 y1
  y2`, Siril list, DS9 region file), bad columns and rows detected as runs; saved as a FITS mask with provenance
  and added to the library per camera and binning; repair modes: none (flag only — the right choice for photometry,
  which then flags apertures: PHO-36), interpolate along rows for columns, median of good neighbours, for CFA
  frames the same-colour neighbours; the DQ plane records flagged and repaired pixels separately.
- **Accept:** a synthetic frame with a bad column, 300 hot pixels and a dead cluster: all masked from dark + flat;
  each file format reads and writes back identically; repaired values within 1σ of the truth on a smooth sky;
  unrepaired mode leaves data untouched and flags set.
- **Files:** `calibration/badpix.py`, `masters.py`, steps, UI masters panel, tests.

### CAL-9. Measure the camera: gain, read noise, linearity, full well, dark current, shutter  (P2)
**partial** — done (2026-11-14), the engine: `calibration/detector.py` (`gain_read_noise`: Janesick's two flats and
two biases in 100 px boxes, median and scatter; `photon_transfer`: the gain from the straight part and the full
well where the variance turns over; `linearity`: the correction in masters.linearity's form and the 1 % limit;
`shutter_offset`). Tests (tests/test_detector.py): a synthetic camera — gain 1.8 and read noise 6.5 within 3 %,
full well within 6 %, the 2 % non-linearity at 50 000 ADU corrected within 0.3 %, the shutter's 12 ms within 2 ms.
Calibration → Process → "Measure the camera…" (two flats, two biases → gain and read noise → "Save to the camera
profile"; test). Done (2026-12-10), the photon-transfer and linearity plots in that tool: an optional "Flat
series…" (a folder or files, two flats at each EXPTIME, with the two biases) → `ui/camera_series.py`
(`pairs_by_exposure`, `measure_series`: `photon_transfer` then `linearity` on its means, one pair in memory at a
time; `ptc_figure`: variance against mean log–log, the line of slope 1 / gain, the full-well point;
`linearity_figure`: the deviation in percent against exposure, the ±1 % band, the 1 % limit) as two house plots;
`photon_transfer` asks for 3 pairs at least, and a saturated pair's variance is 0, not NaN (tests/
test_camera_series.py). Left: dark current against temperature, the shutter map, amplifiers, the real flat series.
- **Reference:** IRAF `findgain` (Janesick's two-flats-two-biases method: `g = [(F̄1 + F̄2) − (B̄1 + B̄2)] /
  [σ²(F1 − F2) − σ²(B1 − B2)]`, `RN = g σ(B1 − B2) / √2`); the photon-transfer curve (variance against mean over a
  series of flat pairs; Janesick 2007); linearity from an exposure series with a monitor of lamp stability;
  SharpCap "Sensor Analysis"; shutter-timing correction maps for iris shutters (short flats against long flats);
  AstroImageJ's linearity polynomial.
- **Build:** Tools → "Measure the camera…" (also in Calibration's Tools menu) with tasks: (a) gain and read noise
  from two flats + two biases (in boxes of 100 × 100 px over the frame, median and scatter of the estimates,
  per amplifier); (b) photon-transfer curve from flat pairs at many levels → gain from the slope, full well and the
  onset of non-linearity where the curve bends, fixed-pattern noise; (c) linearity: mean signal against exposure
  time, with the lamp drift removed by repeated reference exposures; polynomial of the correction (the form
  `masters.linearity` uses), the level where the deviation exceeds 1 %, residual plot; (d) dark current against
  temperature from dark sets; (e) shutter map from short / long flats and the effective exposure offset. Each task
  explains which frames to take (and can send a sequence to Observing), shows the plot (`PlotView`), and offers
  "Save to the camera profile" (ARC-16: gain, read noise, linearity limit and coefficients, saturation).
- **Accept:** synthetic camera (gain 1.8 e⁻/ADU, read noise 6.5 e⁻, 2 % non-linearity at 50 000 ADU, full well
  61 000 ADU, shutter offset 12 ms): each recovered within 3 % (gain, read noise), 0.3 % (linearity at 50 000 ADU),
  2 ms (shutter); on a real flat series (data to add) gain agrees with the header's value within 5 %.
- **Files:** `calibration/detector.py`, steps `calibration.detector_*`, UI tool, tests, guide 04.

### CAL-10. Fringe correction  (P2)
**partial** — done (2026-11-14), the engine: `calibration/fringe.py` (`make_fringe_frame`: dithered frames, stars
cut out, over their sky, median-combined, the smooth background removed, lightly smoothed so that its noise neither
biases the amplitude nor goes into the lights; `fit_amplitude`; `remove`). Test (tests/test_fringe.py): fringes of
3 % of the sky, 20 px apart, on dithered star fields — the frame's amplitude found within 0.05, the residual below
0.3 %, the stars' fluxes unbiased within 0.2 %. Left: control-pair amplitudes, detecting fringes in the plan, the
library per filter, the real I-band set.
- **Reference:** IRAF `mkfringecor` (object-masked combination of sky frames, sky level subtracted) and `ccdproc
  fringecor` with a scale; Snodgrass & Carry 2013 (The Messenger 152, 14: the fringe amplitude measured from
  control pairs of bright and dark fringe positions); thinned CCDs in I, z, narrow bands.
- **Build:** `calibration/fringe.py`: `make_fringe_frame(lights)` from ≥ 5 dithered science or sky frames of one
  filter: calibrate, mask objects (segmentation above 2σ, dilated), scale to a common sky, median-combine, subtract
  the smooth background (large median filter) → the fringe pattern in units of sky; `fit_amplitude(light, fringe)`
  by least squares on unmasked pixels or by control pairs; `calibrated −= amplitude × fringe`; the plan adds a
  fringe column for filters where a pattern is detected in the combined sky (power at the fringe scale above a
  threshold) or where the user asks; library storage per filter and camera.
- **Accept:** synthetic fringes of 3 % of sky on dithered star fields: residual < 0.3 % after correction and star
  fluxes unbiased (< 0.2 %); on the real I-band set the fringe RMS falls by ≥ 5 × (number stored).
- **Files:** `calibration/fringe.py`, plan and steps, UI, tests.

### CAL-11. Illumination correction and flats from the night sky  (P2)
**partial** — done (2026-11-14), the engine: `calibration/skyflat.py` (`check_dithers` refuses with advice when the
frames moved less than twice a star's size; `super_sky`: the median of the dithered lights, each over its sky, stars
cut out; `illumination`: the smooth sky / flat ratio). Test (tests/test_skyflat.py): a dome flat lighting one side
3 % more leaves a star walking across the field 1.2 % off; corrected with the night sky, within 0.3 %.
Done (2026-12-10), the step: `calibration/skyflat_step.py` (`calibration.illumination`: the calibrated lights of one
filter times their master flat (CALF) → `super_sky` with the offsets from `align_offsets`, its dither refusal kept →
`illumination`; writes `<flat>_sky.fits` and `<flat>_illum.fits` beside the master with HISTORY, re-flat-fields the
lights (SCI / illum, VAR / illum², ILLUMCOR; a second pass or another flat refused); outputs paths and the range in %).
The plan has no per-group column (it is a list of lines), so it is an action: `ui/calibrate_skyflat.py`, "Correct the
flat with the night sky" after a run (Continue stage), one step per master flat. Tests (tests/test_skyflat_step.py):
`test_the_step_writes_the_corrected_flat_and_flat_fields_again` (bit for bit), `test_undithered_lights_are_refused_with_the_advice`,
`test_another_flat_is_refused`, `test_the_calibration_window_button_runs_it`. Left: a run option that does it inside
calibration.run, colour-split lights (half-size, the flat is not split), twilight flats with star rejection, the
check picture.
- **Reference:** IRAF `mkskyflat`, `mkillumflat`, `mkskycor`, `mkillumcor` (large-scale difference between dome /
  twilight flats and the dark-sky response); super-sky flats from dithered science frames; twilight flats with
  changing level and stars (scale by mode, reject high).
- **Build:** `calibration/skyflat.py`: super-sky flat from N dithered, object-masked, normalised lights (needs
  dithers larger than the objects; the tool checks the dither pattern from the offsets and refuses with advice
  when stars would print through); illumination correction = smoothed (super-sky / flat), applied to the flat;
  twilight-flat processing with star rejection across dithered sky flats; a check picture of the corrected flat
  field's large-scale residual.
- **Accept:** synthetic night whose dome flat has a 3 % illumination gradient the sky does not have: the corrected
  photometry of a star dithered across the field is constant within 0.3 % (was 3 %).
- **Files:** `calibration/skyflat.py`, `calibration/matching.py` (plan column), steps, `tests/test_skyflat.py`

### CAL-12. Cosmic rays and trails: preview, masks, the right parameters  (P1)
**partial** — done (2026-11-14): the cosmic-ray cleaning is astroscrappy's result 2–2.5× faster
(`calibration/cosmics.py`, UF-12); `calibration/trails.py` finds trails (`find`: stars cut out and pixels held
within ±3σ, binned 4 × 4, projected on every direction with the angle refined to 0.05°; a second look at the map
of bright pixels for bright trails; `band`: the trail's mask). Tests (tests/test_trails.py): a 2σ-per-pixel trail
across a 2k frame found within 0.3° at two angles, a bright one too, none on a frame of 400 stars. Left: the
presets and the preview, the real frame with a trail, the trail search in follow mode (`live.py` writes no CAL-12 flags yet).
Done (2026-11-28): the run option `find_trails` (step parameter, default off; Calibrate checkbox with the 2–3 s per
2k frame tooltip; `calibration/trails_run.search`, `planes_out.save(trail=)` sets the TRAIL bit on `trails.band`), output
`trails` per light, listed in the Problems (`ui/calibrate_light_checks.trail_lines`). Tests (tests/test_calibration_planes.py):
`test_trails_found_listed_and_flagged_in_dq` (file listed, TRAIL bits on the line and none far from it, clean light none),
`test_option_off_never_searches`.
Done (2026-12-10): the presets and the preview. `ui/calibrate_cosmics.py`: a preset beside the cosmic-ray option
(Imaging sigclip 4.5 / sigfrac 0.3 / objlim 5, the cleaning's defaults; Under-sampled stars objlim 15, its tooltip warns
that star cores may be touched; Spectra sigclip 5 / sigfrac 0.3) filling the limits in a "Cosmic-ray limits" section;
step parameters `cosmic_sigclip`, `cosmic_sigfrac`, `cosmic_objlim` (`steps.cosmic_limits`); "Preview on one frame"
(the selected frame, else the first light) cleans off the window's thread and blinks original / cleaned / mask in a
small dialog with the count flagged, nothing written. Gain and read noise (`steps.cosmic_noise`): the header's
(EGAIN/GAIN, RDNOISE/READNOIS/READNOISE), else the run's / camera profile's, else refused (it guessed gain 1 and
read noise 10 before; `read_noise` now defaults to 0, automations get the profile's values). Tests
(tests/ui/test_calibration_cosmics.py): `test_each_preset_puts_its_values_in_the_run`,
`test_preview_flags_the_hits_and_writes_nothing`, `test_no_gain_or_read_noise_is_refused_not_guessed`. Left: the
spectra preset's dispersion-direction variant, the real frame with a trail, the trail search in follow mode.
- **Reference:** van Dokkum 2001 (PASP 113, 1420: L.A.Cosmic; `sigclip`, `sigfrac`, `objlim`, iterations; separate
  recipes for imaging and spectra); astroscrappy (BSD; in use); satellite trails: Hough / Radon detection (Nir,
  Zackay & Ofek 2018, AJ 156, 229; the ACS `satdet` approach; ASTRiDE, Kim 2016).
- **Ours now:** `_remove_cosmic_rays` with astroscrappy on request.
- **Build:** parameters exposed with presets (imaging: sigclip 4.5, objlim 5; under-sampled stars: objlim 10–20 and
  a warning that star cores may be touched; spectra: sigclip 5, sigfrac 0.3, with the dispersion-direction
  variant); gain and read noise from the profile / header (wrong values are the main cause of bad results — the
  step refuses to guess silently); a **preview on one frame** before the run (blink: original / cleaned / mask) in
  the Calibrate stage; the mask goes to the DQ plane (cosmic-ray bit; repaired or not); trail detection:
  `calibration/trails.py` (edge map → Radon / Hough peaks → a band mask of the fitted width), DQ trail bit, a list of
  frames with trails in the Problems tab; trails are **not** repaired, only flagged (PHO-36 then flags points).
- **Accept:** synthetic frames with 200 cosmic rays and stars of FWHM 2 px: ≥ 95 % found, no star core flagged at
  the imaging preset; a faint (2σ per pixel) trail across a 2k frame is found with its angle within 0.3°; a real
  frame with a trail (data to add) is flagged.
- **Files:** `calibration/cosmic.py`, `calibration/trails.py`, steps, UI, tests.

### CAL-13. Variance and mask planes  (P1)
**partial** — done (2026-11-14), items 1–3's core: `core/planes.py` (`Frame` with SCI / VAR / DQ and the DQ bits;
`from_raw` (photon + read noise, saturated and non-linear flagged), `master` (σ²/N), `calibrate` (bias, k·dark and
flat with their variances and the flat's relative error, DQ OR-ed), `shift` (bilinear, the variance with squared
weights and VARCORR in the header, DQ of every contributing pixel, NODATA at the edges), `write` / `read` (a plain
FITS reads without planes)). Tests (tests/test_planes.py): over 30 repeated lights the scatter equals the frames'
own variance plane within 3 % on the sky (10 % over 49 star pixels); a saturated core, a hot pixel and a cosmic ray
stay flagged through calibration and a 0.4 px shift; the file round trip. The calibration run writes them (2026-11-28: masters too carry their VAR extension, `planes_out.save_master`; 2026-11-27:
`calibration/planes_out.py` (`frame`, `save`, `used_masters`), `masters.combine_files(var_out=)` (σ²/N of the kept
frames per master), setting `calibration.write_planes` (Settings → Files, default on; step parameter `write_planes`,
`gain`, `saturation`), `planes.write` puts the header in the primary HDU and in SCI so every reader of the image
sees it); gain and read noise from the header (EGAIN/GAIN, RDNOISE) then the profile, no gain: DQ only and a HISTORY
line; saturated, bad-pixel (BAD+REPAIRED) and cosmic-ray (COSMIC+REPAIRED) bits; colour-split frames and the setting
off: plain FITS with a HISTORY line. Tests (tests/test_calibration_planes.py): the VAR on the sky equals the scatter
of 30 repeated frames within 1 %, a saturated pixel flagged, setting off, no gain, Photometry and `read_image` open the
output, an old plain file reads. Done (2026-12-10), item 3's stacks: the stack carries the planes (CAL-16's
`calibration/stack_planes.py`: VAR resampled with the squared shift weights, DQ nearest-pixel, bits common to every
kept frame, NODATA where none; the median's VAR (π/2)·mean, said in VARMTH); `stack_planes.choose` (a mix of frames
with and without VAR stacks SCI as before, writes no VAR and says so in HISTORY), inverse-variance weights
(`stack(weighting="inverse_variance")`, per pixel 1 / VAR via `stack_planes.var_block` / `ivar_weights`, VAR of
the stack 1 / Σw; without VAR in every frame equal weights and a HISTORY line; the step's and the window's Weights
choice). Tests (tests/test_stack_planes.py): five shifted frames' VAR is σ²/5 within 5 % and the stack's scatter
√VAR within 10 %, DQ through the shifts, plain frames bit-identical to the old path, the mix, inverse-variance VAR
and lower noise. Left: the live calibration, non-linear bits and planes of split colour frames, masters' variance
saved in their files, overscan errors, the check tool. Photometry uses VAR and DQ (2026-11-27, PHO-36: `photometry/planes_use.py`, `aperture.measure(var=)`, test_photometry_planes).
- **Why:** AD-8.
- **Reference:** Astropy `CCDData` (data, `StdDevUncertainty` / `VarianceUncertainty`, mask, flags), ccdproc's
  propagation through `subtract_bias`, `subtract_dark`, `flat_correct`; ESO pipelines' ERR and DQ extensions; HST
  DQ flags.
- **Build:**
  1. `core/planes.py`: `Frame(sci, var, dq, header)`; DQ bits: 1 bad pixel, 2 saturated, 4 non-linear, 8 cosmic
     ray, 16 trail, 32 no data (outside the detector, gap, off the edge after registration), 64 repaired
     (interpolated value), 128 user mask. Readers return a `Frame` for our MEF files and for plain FITS (var and dq
     then `None` / built on request from the gain and read noise).
  2. Propagation in `masters.calibrate`: `var_raw = max(sci_raw − bias, 0) / g + (RN / g)²` (ADU²) + overscan-fit
     error; minus bias: `+ var_bias`; minus dark × k: `+ k² var_dark`; divided by flat: `var / flat² + sci²
     var_flat / flat⁴`; masters carry their own variance from the combine (`σ² / N_kept` per pixel). Saturation and
     linearity limits (profile / header) set bits on the raw frame before anything else.
  3. Registration and stacking carry variance (resampling correlates pixels: the variance plane is resampled with
     the squared kernel weights and the header notes the correlation factor) and OR the DQ of contributing pixels;
     stacks weight by inverse variance when asked.
  4. Output format as decided above (float32, RICE-compressed MEF optional); `io/fits.read_image` unchanged for
     callers that want only the image.
  5. A check tool: the variance plane against the empirical variance of a stack of repeated frames.
- **Accept:** for 30 synthetic repeated lights the per-pixel empirical variance equals the mean variance plane
  within 3 % over the sky and over a bright star; flags of a saturated star, a hot pixel and a cosmic ray survive
  calibration and a 0.4 px shift; reading a 0.3.4 calibrated file still works everywhere.
- **Files:** `core/planes.py`, `calibration/masters.py`, `stacking.py`, `io/fits.py`, tests.

### CAL-14. What is written, where, and how much disk it needs  (P1)
**done** — done (2026-11-14): `calibration/output.py` (`estimate`: the bytes a run writes — lights as float32,
split colours, one master per group, FITS headers and blocks; `check_space`: refuses with both numbers when the disk
cannot hold it with 10 % spare); `calibration.run` checks before writing anything and returns its estimate. Tests
(tests/test_calibration_output.py): the estimate equals the written size within 10 % (exactly on the test night),
a disk too small refuses. Done (2026-11-28): atomic writes: `core/atomic.py` `write_fits` (writes `<name>.part`
beside the file, `os.replace` when complete, a leftover `.part` removed first and on failure) at every calibration
FITS write (`masters.save`, `core/planes.write`, `badpix.write`, `headers`, `stacking.save_stack`, drizzle); the
estimate shown before Run: `ui/calibrate_estimate.py` ("This run writes about N files, X GB, to <folder>; free space
Y GB", refreshed with frames, folder and colour split; `refused` stops the run with the disk message), with
`output.count_files` / `free_bytes`. Tests: tests/test_atomic_write.py (interrupted write leaves nothing, a failed
overwrite keeps the old file, bytes equal a plain write), tests/ui/test_calibration_estimate.py (line, refusal).
Done (2026-12-10): the IRAF keywords: `calibration/iraf_keys.py` (`write` from `steps._record_masters`: CALSTAT
'BDF' / 'BD' / … of what was applied, ZEROCOR / DARKCOR / FLATCOR = the master's file name with its BLAKE2
`provenance.checksum` in the comment, a long name kept by its tail; LINCOR = the coefficients), TRIM (the kept
section) in `masters._corrected_header`, CRCOR (pixels replaced) beside CRCLEAN; nothing for a skipped correction.
`steps._save_master` records the master's provenance itself, so the step's later marking no longer rewrites it
and the checksums stay true. OVERSCAN (level, section in its comment) and ILLUMCOR (`skyflat_step`) kept as they
were; FRINGCOR waits for a fringe correction in the run. Tests: tests/test_calibration_iraf_keys.py.
Done (2026-12-10): the naming pattern: `calibration/naming.py` (`check`, `file_name`, `path`; tokens {name}
{object} {filter} {date} {night} {exptime} {n} {type}, "/" makes sub-folders, a missing value "unknown", unsafe
characters "_", an unknown token refused before anything is written, a repeated name gets _2, _3 …), step
parameter `name_pattern` of `calibration.run` (default "{name}": the names of before, so no one's files move; the
colour suffix appended as before; `extensions.write_back` keeps the folders), Settings → Files "Name of calibrated
files" (`calibration.name_pattern`, passed by `CalibratePage._camera_params`). Tests:
tests/test_calibration_naming.py. Done (2026-12-10): compression and 16-bit choices: `calibration/data_type.py`
(`save` from `planes_out.save`'s plain branch: "float32" the file of before byte for byte; "float32_rice" an empty
primary and a RICE_1 `CompImageHDU`, quantize_level 16, dither seed from the data's checksum; "int16" BITPIX 16,
BSCALE / BZERO spanning the finite range on -32767…32767, NaN → BLANK -32768, HISTORY "16-bit: values rounded to
<BSCALE> ADU"; `rounding` → the result's `rounded_adu`, shown as an amber line by
`calibrate_light_checks.rounding_lines`), step parameter `data_type` of `calibration.run`, Settings → Files
"Calibrated files written as" (`calibration.data_type`, passed by `CalibratePage._camera_params`); masters, planes
files and multi-extension merges (`extensions.write_back`) stay float32; `output.estimate` counts 2 bytes a pixel
for 16-bit, the float32 size for RICE ("at most" in the estimate line). The readers (`masters.load`,
`io.fits.read_image`, the stack's and photometry's) already take the first image HDU: none changed. Tests:
tests/test_calibration_data_type.py. Done (2026-12-10): resuming: `calibration/resume.py` (`kept`: before a light
is calibrated, its files under the name pattern — colour suffixes included — are kept when each is a whole FITS file,
no `.part` beside it, whose PROCHASH equals the hash this run would write, the masters' checksums and the parameters
included; `same`, `hashed`: "resume" left out of the recorded parameters), step parameter `resume` of
`calibration.run` (default off), output `kept` (also listed in `calibrated` / `arcs`); `steps._save_master` keeps a
master file whose PROCHASH equals the new record's (the master is still combined in memory; rewriting it would change
its checksum and so every light's hash); Calibrate page "Resume" check box in the run options and "N frames already
done, kept." in the result note (`calibrate_estimate.add_resume`, `kept_line`). Tests:
tests/test_calibration_resume.py (two deleted lights rewritten, the others kept and identical, masters kept; the flat
off keeps nothing; a cut file and a file with a `.part` beside it written again).
- **Ours now:** `masters.save`, calibrated files written next to a chosen output folder as float32 FITS with HISTORY lines.
- **Build:** output naming pattern (Settings → Files; default `<output>/<night>/<type>/<original name>_cal.fits`
  with tokens for object, filter, date, sequence number); data type choices: float32 (default), float32 RICE /
  fpack tile compression (lossless for integers, quantised q = 16 for floats — the choice explained), 16-bit scaled
  integers for other programs (with BZERO / BSCALE chosen from the data range and a warning about the loss); before
  a run: the estimated size and the free space; headers: every calibration fact as keywords (`CALSTAT = 'BDF'` as
  MaxIm DL writes, `ZEROCOR`, `DARKCOR`, `FLATCOR`, `FRINGCOR`, `ILLUMCOR`, `LINCOR`, `OVERSCAN`, `TRIM`, `CRCOR`
  with the master's file name and checksum each, as IRAF does) plus provenance (ARC-11); atomic writes; a run can be
  resumed (frames already written with the same provenance hash are skipped).
- **Accept:** a calibrated file opens in DS9, AstroImageJ and IRAF (`imstat` equal); an interrupted run resumed
  writes only the missing frames; the estimate is within 10 % of the real size.
- **Files:** `calibration/output.py`, `calibration/masters.py` (`save`), `calibration/steps.py`, `ui/shell/settings/files.py`, `tests/test_calibration_output.py`

### CAL-15. Registration: more than shifts  (P2)
**partial** — done (2026-11-14), the engine: `calibration/registration.py` (`fit`: shift, similarity, affine,
homography, poly2, poly3 from matched stars — "auto" takes the simplest within 10 % of the best residual;
`resample`: nearest / bilinear / bicubic / clamped Lanczos-3, times the transform's Jacobian so that a star keeps its
counts; outside the frame NaN). Tests (tests/test_registration.py): a frame turned 0.7°, scaled 1.002 and with barrel
distortion registers with its isolated stars within 0.05 px and their flux within 0.2 % (bicubic and Lanczos); a
pure shift is fitted as one. Left: WCS reprojection, aligning on a moving object, the DQ edges, the registration
table shared with Photometry, a meridian-flipped night, wiring it into the stacks.
- **Reference:** IRAF `imalign` / `geomap` / `geotran` (polynomial transforms), Siril registration (global star
  alignment with homography, 1–2–3 star, image pattern, comet), AstroImageJ Stack Aligner (apertures or WCS),
  `astroalign` (MIT; triangle matching — the method we already have), `reproject` (BSD) for WCS resampling; kernels
  bilinear / bicubic / Lanczos-3 with clamping against ringing; flux conservation (Jacobian).
- **Ours now:** FFT shifts accumulated; star-pattern similarity (rotation, scale, shift); bilinear.
- **Build:** transforms: shift, similarity (have), affine, homography, low-order polynomial distortion — chosen by
  the residuals (reported per frame in px RMS); by WCS when frames are solved (`reproject` interp and exact
  flux-conserving modes, optional dependency checked for licence and wheels); align on a moving object (track from
  AST / Horizons); kernels nearest / bilinear / bicubic / Lanczos-3 (clamped); surface-brightness or flux
  conservation; edges and gaps flagged in DQ; the registration table (shifts, rotation, scale, residual, matched
  stars) saved with the session and reused by Photometry (no second registration).
- **Accept:** synthetic frames with rotation 0.7°, scale 1.002 and barrel distortion: star positions after
  registration within 0.05 px RMS; total flux of stars conserved within 0.2 % (Lanczos) and 0.05 % (exact); a
  meridian-flipped half night aligns.
- **Files:** `calibration/registration.py` (from `stacking.py` and `starmatch.py`), `calibration/resample.py`, `tests/test_registration.py`

### CAL-16. Stacking: parity with Siril and MaxIm DL  (P2)
**partial** — done (2026-11-14): `calibration/mosaic.py` (`select`: the frames worth stacking by FWHM, background,
star count — thresholds and the best share; `weights` by noise, FWHM or stars; `join`: tiles at their offsets with
each one's background solved from the overlaps, then averaged). Tests (tests/test_stack_choices.py): selection and
weights; a 2 × 2 mosaic whose skies differ by up to 111 ADU joins with seams below 0.3σ. Done (2026-11-28): VAR / DQ in the output — `calibration/stack_planes.py`
(`available`, `warp`, `combine`), `stack(with_planes=True)`, `save_stack(planes=)` writing SCI / VAR / DQ / COVERAGE
through `core/planes.write`, the stack step's `write_planes`. VAR of the mean exact (Σw²Var/(Σw)² over the kept
frames, squared kernel weights for shifts); approximate for rotation / scale (variance interpolated with the data's
kernel) and for the median ((π/2)·Var of the mean), both said in the VARMTH card and the status line; DQ = NODATA
where no frame was kept, else the bits common to every kept frame. Tests (tests/test_stack_planes.py): Var/5, Var/4
with a rejected cosmic, NODATA, common bits, squared weights, plain frames keep the single-HDU file. Left: the
selection table in the window, WCS mosaics (reproject), comet two-pass stacks, live stack preview, the Qatar-1
1/√N and satellite-trail checks.
- **Ours now:** `calibration/stacking.py` (rejections, normalisation, weights, coverage), `calibration/drizzle.py`, `compute/stack.py`.
- **Build:** on CAL-5 and CAL-15: frame selection by quality (FWHM, roundness, background, star count: best x % or
  thresholds, with the table of values); normalisation options; weights by noise / FWHM / star count; rejection
  maps; drizzle (have) with CFA drizzle; mosaics of adjacent fields by WCS with background matching (`reproject`);
  comet-and-stars two-pass stacks; a preview of the stack growing (live stacking for the Observing window, OBS);
  output with VAR and DQ and the coverage map.
- **Accept:** 50 frames of the Qatar-1 field: stack noise falls as 1/√N within 5 %; a satellite trail in one frame
  leaves no trace above 0.5σ with the default rejection; a 2 × 2 mosaic of synthetic fields joins with seams below
  0.3σ.
- **Files:** `calibration/stacking.py`, `calibration/mosaic.py`, `calibration/drizzle.py`, steps `stacking.*`, `tests/test_stacking.py`

### CAL-17. Colour sensors  (P2)
**partial** — done (2026-11-14): `calibration/cfa.py` (`equalise`: each colour of a mosaic flat to one median —
Siril's "equalise CFA"; `debayer`: a bilinear picture for looking at, apart from the photometric superpixel path).
Tests (tests/test_cfa.py): a reddish-green flat panel's cast removed (grey within 1 %), the picture keeps each
colour, the superpixel green equals the mono truth within the noise. Done (2026-12-11): equalise as a flat option
of the run — `calibration.run` parameter `equalise_cfa` (off by default, advanced; `calibration/steps.py` `_flat`): a
colour light's master flat (pattern from the light's BAYERPAT; master headers do not keep it) equalised once per flat,
its variance scaled alike, a HISTORY line in the light. Tests (tests/test_cal_equalise_cfa.py): a reddish panel keeps
the light's colour ratios within 1 % with the vignetting removed, off is bit-identical to before, a mono night is not
changed. Done (2026-12-11): a colour whose flat median is 0 or not finite is not divided by — `cfa.equalise` returns
None, `_flat` uses the flat unequalised (once per flat) and the run's new output "warnings" says so (shown under
Problems: `calibrate_light_checks.run_lines`). Tests (test_cfa `test_a_colour_without_signal_is_not_divided_by`,
test_cal_equalise_cfa `test_a_flat_with_a_colour_without_signal_is_used_as_it_is`). Left: X-Trans, Malvar–He–Cutler
debayering, DSLR black / white levels and ISO, CFA drizzle.
- **Ours now:** `io/bayer.py`: superpixel split, CFA-aware repair, DSLR raw through rawpy.
- **Build:** per-channel statistics and flats (colour flats normalised per channel: "equalise CFA" as Siril);
  X-Trans handling (6 × 6 pattern) for classification and repair; debayering for pictures only (bilinear, and a
  gradient-corrected method written from Malvar, He & Cutler 2004), clearly separated from the photometric
  superpixel path; DSLR specifics: ISO in matching, black level and white level from the raw metadata into the
  saturation / linearity limits, sensor temperature from EXIF when present; CFA drizzle.
- **Accept:** a synthetic Bayer night: superpixel photometry of the green channel equals the mono truth within
  noise; equalised flats remove a colour cast of the flat panel; an X-Trans raw classifies and calibrates.
- **Files:** `io/bayer.py`, `calibration/cfa.py`, `images/debayer.py`, `tests/test_bayer.py`

### CAL-18. Spectroscopic calibration hooks  (P3; the science is in `plans/spectroscopy.md`)
**open**
- **Build:** the plan's "data kind = spectra" defaults: arcs bias / dark only; flats normalised along the
  dispersion (SPE does it) instead of divided as they are; cosmic-ray preset for spectra; no dark scaling for long
  exposures unless optimised; lamp frames grouped by lamp name; twilight / dome flats distinguished from lamp
  flats.
- **Accept:** the EFOSC2 and TOFES nights group correctly and hand the right frames to SPE.
- **Files:** `calibration/matching.py` (data kind = spectra), `calibration/frames.py`, `tests/test_calibration_spectra.py`

### CAL-19. Many nights at once  (P2)
**partial** — done (2026-11-14), the engine: `calibration/nights.py` (`split`: frames by their evening's date, a
frame after midnight UTC in the night it belongs to; `run`: each night into its own folder with its own masters, a
kind it lacks borrowed from the nearest night and said; one summary). Test (tests/test_calibration_nights.py): three
nights in one folder tree, the middle one without flats borrows the nearest night's. Left: the step and its
background run, the nights level in the frames panel, resuming, the library's masters, recipe export.
- **Build:** a queue of nights (the groups tree with nights at the top level): one plan per night, library masters
  where a night lacks them, one run in the background with a summary table per night (frames, masters used,
  problems, QC marks), resumable (CAL-14); recipe export (ARC-12).
- **Accept:** three nights in one folder tree calibrate in one run with per-night outputs and one report.
- **Files:** `calibration/steps.py` (`calibration.nights`), `calibration/groups.py`, UI frames panel (nights level), `tests/test_calibration_nights.py`

### CAL-20. Speed  (P3)
**open**
- **Build:** benchmark cases (100 frames 4k²; 30-frame masters 6k × 4k); profile; I/O read-ahead and write-behind
  threads; native CPU kernels for combine (ARC-9) if NumPy partition-based code is the hot spot; GPU thresholds from
  ARC-10; peak memory cap respected (block size from available memory).
- **Accept:** architecture budgets met; results bit-identical to before for the default methods.
- **Files:** `tools/speed.py` cases, `calibration/{masters,combine}.py`, `native/src/combine.rs` (only if profiling asks)

### CAL-21. Validation set for calibration  (P2)
**open**
- **Build:** tests under `tests/validation/` with stored reference statistics: IRAF `ccdproc` + `imcombine` runs for
  CAL-5's methods; ccdproc library run for variance propagation (CAL-13) on the same frames; BANZAI comparison
  (have, as a test); fringe (CAL-10) and mosaic (CAL-4) sets. The IRAF scripts used are kept in
  `tests/validation/scripts/` so that any agent can regenerate the references.
- **Accept:** `pytest -m validation` covers every calibration capability with a real set.
- **Files:** `tests/validation/test_calibration_*.py`, `tests/validation/scripts/iraf/ccdred_*.cl`, `tests/validation/scripts/ccdproc/*.py`, `tests/validation/data/calibration/`

### CAL-22. Calibrate frames as they arrive  (P2)
**partial** — done (2026-11-14), the engine: `calibration/live.py` `LiveCalibrator` (the night's masters read once;
`process` calibrates one light with the batch run's calls and writes its CALB / CALD / CALF; `poll` takes every
new file of a folder, oldest first). Test (tests/test_calibration_live.py): a night replayed frame by frame equals
the batch run bit for bit. Done (2026-11-27), the stage: `ui/calibrate_follow.py` `add_follow_button` ("Follow a
folder…" on the Calibrate page; the masters of the last run, else "Make or choose the masters first"; the line
"Following <folder>: n frames calibrated, last <name>" with a per-frame error under it, following goes on);
`ui/image_follow.py` `FolderFollower(page, on_new)` shared with the Images strip; `LiveCalibrator` now writes through
`planes_out.save` (SCI / VAR / DQ, `calibration.write_planes`) like the batch run (its VAR counts the masters'
variance as 0). Test (tests/ui/test_calibration_follow.py): a replayed night's SCI planes equal the batch's, a bad
file shows its error and following continues, the button refuses without masters. Done (2026-11-27): the box "Send each calibrated
frame to Photometry" (`calibrate_follow._send`, `MainWindow.feed_photometry_live`, `ui/photometry_feed.py`): the
frames join Photometry's live poll; not measuring yet, the Photometry window opens, the frames wait and the line says
so. Test (tests/ui/test_calibration_to_photometry.py `test_calibrated_frames_reach_live_photometry_and_equal_the_batch`).
Done (2026-11-28): the masters' variance in the live VAR plane: with `calibration.write_planes` on the batch run
writes each master with its variance as a VAR extension (`planes_out.save_master`, `steps._save_master`; the variance
is kept as float32 in memory too), `LiveCalibrator` reads it (`photometry/planes_use.read`) and passes it to
`planes_out.save` like the batch run. Tests (tests/test_calibration_live.py
`test_live_var_plane_counts_the_masters_variance_like_the_batch`, `test_masters_stay_single_image_when_planes_are_off`).
Done (2026-11-28): the library's masters: `LiveCalibrator(library=…)` supplies the kinds the last run gave no master
of from the library (`library_use.for_light`, each read once); a light that would get no master at all is skipped with
the translated line "no master in the library fits this frame: no valid bias, dark, flat" and following goes on; the
button is allowed without masters when a library exists. Test (tests/test_calibration_library_use.py
`test_follow_with_an_empty_run_uses_the_library_and_skips_a_light_with_no_match`).
Done (2026-11-28): the batch's cosmic-ray and trail options in the live frame: `LiveCalibrator(cosmic_rays=…,
params={"find_trails": …})` call `steps._remove_cosmic_rays` and `trails_run.search` like `steps._run` (DQ COSMIC / REPAIRED /
TRAIL via `planes_out.save`); `live.trails` are the records, shown by `calibrate_follow._show` with the batch's trail
line; `calibrate_follow` passes the ticked options. Tests (tests/test_calibration_live.py
`test_live_cosmic_rays_equal_the_batch`, `test_live_trails_equal_the_batch`, `test_live_options_off_do_no_extra_work`).
Left: the live stack, the
Observing window's switch.
- **Reference:** AstroImageJ Data Processor polling; MaxIm DL auto-calibrate on acquire.
- **Build:** "Follow a folder" in the Calibrate stage with the night's masters (or the library's): each new light is
  calibrated on arrival and handed to whoever follows (Photometry PHO-19, live stack, Images); the Observing window
  can switch it on for its sequence.
- **Accept:** a replayed night gives the same calibrated files as the batch run (bit-identical).
- **Files:** `calibration/live.py`, `photometry/live.py` (`load_masters` moved here), `calibration/steps.py`, UI calibrate panel, `tests/test_calibration_live.py`

### CAL-23. Header tools  (P1)
**partial** — done (2026-11-14): `calibration/headers.py` (`new_values`, `preview`, `apply`: set / rename / delete,
the computed DATE-AVG, JD_UTC, HJD_UTC, BJD_TDB, AIRMASS, ALT, AZ from the time (with a clock correction), the
target and the site; copies by default, HISTORY noted) and Calibration → Process → "Edit the headers of many
files…" (object, position, clock, the keywords to compute, a preview table, copies or — after a question naming
the count — the files themselves). Tests (tests/test_headers.py): 48 frames with the wrong OBJECT get the right
one and BJD_TDB within 1 ms of `timing`, the originals untouched; rename, delete, the clock, the guard, the dialog.
Done (2026-12-10): resolving a name (the dialog's "Resolve": `HeadersDialog.resolve` through `planning.targets.Resolver`
off the window's thread, the position and its source in the note, a failure said there) and the time convention
(`new_values` rules `time_stamp` "start" / "middle" / "end" read through `timing.mid_time`'s ref; `correct_date_obs`
rewrites DATE-OBS to the start in the header's TIMESYS, the old value in HISTORY — `_start_fix`). Tests
(tests/test_headers.py: test_the_time_stamp_shifts_the_mid_time_by_the_right_amount,
test_correcting_date_obs_writes_the_start_and_a_history_line, test_the_resolve_button_fills_the_position_and_says_failures).
Left: UTC-offset fixes, plate-solving many files, the project step, undo.
- **Ours now:** header editing of one file in the Images window (`io/fits.save_as` with set / delete cards); nothing for many files.
- **Reference:** IRAF `ccdhedit`, `hedit`, `asthedit`, `setairmass`, `setjd`; AstroImageJ DP "FITS header updates"
  (target coordinates, observatory, airmass, JD, HJD, BJD written to the header); MaxIm DL batch header edit.
- **Build:** Tools → "Edit headers of many files…": set / rename / delete keywords by rule over a selection, with a
  preview table (old → new) and writing **copies** by default (in place only after an explicit confirmation naming
  the count of files); computed keywords: mid-exposure `DATE-AVG`, `JD_UTC`, `HJD_UTC`, `BJD_TDB`, `AIRMASS`,
  `ALT`, `AZ`, `HA`, `MOONSEP` from the site and target (name resolved or coordinates); time fixes: clock offset,
  UTC offset mistakes, exposure-start vs end conventions; plate-solve many files and write the WCS (AST); each run is
  a project step with provenance; undo restores the previous copies list.
- **Accept:** a set of 48 frames with OBJECT wrong and no coordinates gets the right OBJECT, RA / Dec and BJD_TDB
  (equal to `timing` values within 1 ms); originals untouched; the Photometry window then needs no typed
  coordinates.
- **Files:** `calibration/headers.py`, step `calibration.headers`, UI tool, tests.

## Found while working

(agents add findings here with a proposed priority; the architect moves them into steps)

## Done

(history of the calibration engine before 2026-11-09: `docs/history/HANDOFF-2026-11.md`)
