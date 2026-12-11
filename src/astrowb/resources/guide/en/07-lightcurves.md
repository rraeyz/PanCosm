# Light curves and O−C
Two windows. **Light curves and period** has the tabs **Period search**, **Frequency analysis** and **Variable star search** (its block on the Start page or the Window menu); Edit → Undo / Redo there act on the tab shown. The stages down the left rail follow the tabs: **Data**, **Clean**, **Search**, **Fold** and **Report** for Period search, **Frequencies** and **Variables** for the next two; choosing a stage brings its tab forward. Four more tabs:
- **Many stars:** **Folder…** searches every light-curve file of a folder with Lomb–Scargle over the shortest and longest period set in Period search: a row per star with its folded curve, period, power, FAP, the second peak and its power over the best, and the number of points. Double-click a star to open it in Period search.
- **Occultation:** **Load light curve…** (CSV or `.lc.ecsv`, evenly sampled), then **Fit the occultation**: a square well (a drop with sharp edges, each frame integrated over its exposure) fitted by least squares gives the disappearance time D, the reappearance time R, the duration and the magnitude drop, with bootstrap errors, in the time unit of the light curve.
- **Eclipse times:** times every eclipse of the Period search light curve with the star's own template (**Time all eclipses**) and sends them to O−C (**Send to O−C**).
- **Time–frequency:** **Compute** draws a map under the Period search light curve on the same time axis, with its ridge. **Method:** the weighted wavelet Z-transform (WWZ, Foster 1996; suits uneven data; **Decay constant c**, Foster's 0.0125 by default: smaller is sharper in frequency, blurrier in time) or the sliding GLS periodogram (the points in a **Window (d)** moved along the light curve; 0: a tenth of the time span). **Lowest** and **Highest frequency (c/d)** bound the map. **O−C** is a window of its own (its block or the Window menu): times of minimum timed in Photometry and the maxima of the frequency analysis arrive there by themselves. Light curves has the menus **Data** (delete points, outliers, binning, flux ↔ magnitude, undo), **Search** (period, frequencies, variable stars) and **Send**, and **File → Light curve** (download, save); O−C has **Ephemeris** (look up, linear, quadratic, fit) and **Models** (third body, apsidal motion, MCMC), and in **File** the minima from databases and a saved fit.

![The Light curves and period window](images/en/window-timeseries.jpg)

![The O−C window](images/en/window-oc.jpg)

## Period search {#lightcurves-period-search}
The light curve measured in the Photometry window is used automatically; or **Load CSV / AAVSO / ZTF / ASAS-SN…** (a table of time and brightness).

Choose the **method** for the shape of the variation (hover over the list for a one-line summary of each):

- **Lomb–Scargle (pulsating stars)** — fits a sine wave at every trial period and keeps the one that explains most of the variation. For sine-like variations: pulsating stars, rotation and spots. **Generalised Lomb–Scargle** fits the sine with its own mean level, each point weighted by its error; the **Date-compensated DFT** does the same with functions made orthogonal over the actual observation times.
- **BLS (transits, Algol-type eclipses)** (box least squares) — fits a short, box-shaped dip at every trial period.
- **PDM (any shape)** (phase dispersion minimisation) — assumes no shape: it folds the data on every trial period and keeps the one where the points lie most neatly on top of each other, e.g. eclipsing binaries with two minima. **PDM with covers** counts ten phase bins twice, the second time shifted by half a bin; **Jurkevich** compares the scatter about the mean of ten phase bins with the scatter about the overall mean.
- **ANOVA (multi-harmonic, any smooth shape)** — fits a curve of two harmonics at every trial period and tests it statistically. For smooth non-sinusoidal shapes such as RR Lyrae and Cepheids. **Multi-harmonic AoV** uses eight harmonics, which follow eclipses as narrow as about 1/16 of the cycle.
- **String length (eclipsing binaries, few points)** — the folded points joined in phase order: the shorter the string, the smoother the fold. **Conditional entropy (sparse survey data)** measures how thin the folded curve is; not for Algol-type binaries, where it can pick half the period.
- **Multiband Lomb–Scargle** — several bands searched together (a mean per band, one shared shape); chosen by itself when the light curve has two bands or more.

**Compare methods** (beside **Search**) runs every method over the same period range and tables each one's best period, highest power, false-alarm probability and a note on its best peak, such as an alias (or why the method failed; the multiband search only with two bands or more); double-click a row to see that method's periodogram and fold on its period.

How each method works, with its formulas and references: **Mathematics of the methods** (its own chapter in this guide).

**TESS and Kepler:** type a star name (or TIC / KIC number), choose TESS, Kepler or K2 and press **Download**. The mission's own light curves (PDCSAP flux, corrected for instrumental trends) come from the MAST archive, flagged points are dropped, each sector or quarter is normalised and all are joined, with times in BJD_TDB. They are kept in the settings folder, so a second download is instant. Then search the period as below.

**ZTF and AAVSO:** choose ZTF (the Zwicky Transient Facility's light curves from IRSA, found by the star's position) or AAVSO (the observations in the AAVSO International Database) and press **Download**. Files exported from AAVSO, ZTF or the ASAS-SN Sky Patrol can also be opened with **Load CSV…**. One band is kept (the one with most points), upper limits and flagged points are dropped, magnitudes become relative flux and the times are converted to BJD_TDB, so these data can be joined with TESS or your own.

Set the **shortest** and **longest period** (the longest defaults to half the time span) and press **Search**. The periodogram and the light curve folded on the best period are shown. Check the folded curve: half or double the period is a common alias, especially for eclipsing binaries with equal minima. A ⚠ line under the result says when it cannot be trusted: the light curve is shorter than two cycles of the periods searched (observe longer), the best period is longer than half the time span, or the periodogram is highest at the edge of the range (widen it).

**Editing the light curve** (Clean stage): *Remove outliers (σ)*, *Bin in time (min)*, *Delete points by clicking* (then click a point on the plot), *Flux ↔ magnitude*, *Undo edits*, *High-pass (d⁻¹)* (removes variations slower than the cut-off between gaps; pulsations well above it stay) and, for TESS / Kepler / K2 curves, *Remove flagged (mission quality)* with default flags, hard flags or any flag set. Every step goes into the list under them, in order: untick one to see the curve without it (the later steps run again), tick it to bring it back; nothing is lost. The edited curve is what the period search and the frequency analysis use. *Remove outliers* compares each point with its neighbours in time (and, once a period is found, in the folded curve), so eclipses and pulsations are kept. **Errors:** when the light curve has them (from the Photometry window, TESS / Kepler / ZTF / AAVSO downloads, or a third column in a CSV file), they are drawn as error bars, follow every edit (outliers, binning — the error of each mean —, deleted points, flux ↔ magnitude) and weight the Lomb–Scargle and BLS searches by 1/σ²; **Save** writes them as a third column.

**Fold** stage: **Phase bins** draws the mean curve over the folded points; **Refine period** fits a mean and harmonics (as many as the BIC asks for) with the period free and gives the refined period with its error, and for an eclipsing binary the phases of both minima; **Next peak** / **Previous peak** (Ctrl+→ / Ctrl+←) fold on the neighbouring peaks of the periodogram; the **Period** slider fine-tunes the folding period; **Colour by** set / band or cycle number; **T0** sets phase 0 (faintest point, time of minimum or maximum, or typed); **P or 2P?** folds on twice the period and compares the odd and even minima (beyond 3 σ the orbital period is 2P; **Use 2P** folds on it). **Report** stage: **Save light curve (CSV)…**, **Copy the peak table** and **Period report…** (the report's figures and text — peaks table, methods — written into a folder).

## Frequency analysis {#lightcurves-frequency-analysis}
For pulsating stars with several modes (δ Scuti, γ Dor, β Cep), as Period04 does. Set the **highest frequency** (cycles per day) and press **Analyse frequencies**:

1. The amplitude spectrum (Deeming's Fourier transform for uneven sampling) is computed.
2. Its highest peak is fitted as a sinusoid, removed (**prewhitening**), and the residuals are searched again.
3. Every new frequency is fitted together with the earlier ones (frequencies, amplitudes, phases all free).
4. It stops when the next peak's **S/N** (its amplitude over the mean residual amplitude within ±1 c/d) is below the limit; Breger's criterion is 4.

The table gives each frequency, period, amplitude and phase with their errors (Montgomery & O'Donoghue 1999) and S/N. The plots show the original spectrum, the residual spectrum with the S/N limit, and the **spectral window**: a peak of the window at 1 c/d means the daily gaps create aliases at ±1 c/d of every true frequency, so check a frequency against its alias before believing it. Tick **Also show the CLEANed spectrum** to see the spectrum with those aliases removed (CLEAN, Roberts, Lehár & Dreher 1987): a true frequency stays, its aliases fall away.

**Times of maximum** are measured for every cycle the data cover (a parabola around each maximum of the fitted curve); tick *Values are magnitudes* if the light curve is in magnitudes. **Send maxima to the O-C diagram** adds them to the O-C list.

## O-C diagram (the O−C window) {#lightcurves-o-c-diagram-o}
O-C (observed minus calculated) shows how the times of minimum depart from a constant period.

The window's stages run down the left rail: **Minima**, **Ephemeris**, **Model**, **Uncertainty** and **Fit and report**.

1. **Minima:** type or paste the **minimum times**, one per line: `time [error] [I/II] [source]` — e.g. `2459876.43215 0.00021 I TESS`. Or **Load file…**. A file it cannot read by itself opens **Columns of** *file*: its first lines split into columns; say what each column holds (time of minimum, error (d), type (I / II), source, method, or ignore), the **Time standard** of its times (HJD_UTC, HJD_TT, HJD unknown, BJD_TDB, BJD_UTC, JD_UTC, JD geocentric) and the **Separator** (spaces, tab, comma, semicolon), then **Read the file**. The last choice is remembered. Times in BJD or HJD; do not mix them. The table under the text shows every minimum read, with a **Use** box, its weight and its method (CCD, pe, pg, vis); **Paste** replaces the minima with text copied from elsewhere, such as a table from a paper, and **Weight by method** multiplies the weights of visual, photographic and electronic minima by 1, 3 and 10.
   **From databases…** lists the services of published minima with their citations: **Fetch** gets the minima of the *Villanova Kepler EB catalogue* (by KIC number) and the *BAV Lichtenknecker-Database* (by the star's name); for the others (VarAstro, B. Nelson's O−C files at the AAVSO, Kreiner's elements, TIDAK) **Open the page** opens their web page. Fetched minima are added with their source; one already in the list (same kind, within 0.002 d) is not added again. When your list is in BJD_TDB, HJD times are converted with the star's coordinates (press **Look up** first); a minimum that cannot be converted is not added, and the line says why.
2. **Ephemeris:** give a **Reference T0** and **Period (d)**: the epoch of every minimum is computed from them.
   Or type the star's name in **Star** and press **Look up**: T0 and the period come from AAVSO VSX. An empty T0 is the first primary minimum. **What changed since the catalogue ephemeris?** compares the newest minima with the looked-up ephemeris and says whether it is still good for planning.
3. **Model:** choose **Linear ephemeris** or **Quadratic (period change)** (or a model of the next section), then press **Fit and draw O-C** in **Fit and report**. **Export results (CSV / LaTeX)…** writes the fitted values with 1σ errors, rounded as in a paper, and a caption naming the model; **Minima table…** lists every minimum of the last fit with its epoch, O−C and residual.

The result gives the new T0 and P with errors; the quadratic fit also gives the rate of period change dP/dt in seconds per year, and the reduced χ². Primary minima are drawn as circles and secondary minima as squares; the lower plot shows the residuals. **Leave out the selected** takes the minima chosen in the table or on the diagram out of the fit (drawn hollow); **Bring back the selected** puts them back.

After a linear or quadratic fit:
- **Send the ephemeris to Planning** makes the star a Planning target with the fitted ephemeris, moved to the latest epoch (with a quadratic fit, the period of that moment).
- **Next minima at my site** lists the minima of the next 30 nights that are observable from the site of your profile (Settings → Profiles; altitude limit: the profile's horizon, else 20°), with their time in UTC, altitude and uncertainty from the fit; it needs **Look up** for the star's coordinates. Right-click the table to copy or export it.

**File → Open a saved fit…** shows a third-body or apsidal fit kept in the project's log again, with its corner plot, without sampling again.

## Third body and apsidal motion {#lightcurves-third-body-apsidal-motion}
- **Third body (light-travel time):** the eclipsing pair orbits the centre of mass with a third star, so its eclipses come early and late along an orbit (Irwin 1952). No starting values are needed: the orbit, eccentric ones included, is searched over third-body periods from twice the median spacing of the minima (at least 1/50 of their time span) to three times their time span, then refined by least squares. The fit gives the third body's period P3 (years), the semi-amplitude A (minutes), eccentricity e, argument ω, and the mass function f(m3), the lower limit on the third star's mass. It needs at least 8 minima spread over more than one P3.
- **Apsidal motion:** in an eccentric orbit the line of apsides turns, so primary and secondary minima swing in opposite directions. Give both kinds (I and II), at least three of each; the fit gives e, ω at epoch 0, dω/dE (degrees per cycle) and the apsidal period U (years). The times of minimum are computed exactly for any eccentricity (Lacy 1992), with the orbit seen edge-on (i = 90°: the window has no inclination field).
- **MCMC uncertainties:** for these two models, tick the box to run a Markov chain (differential-evolution chains) after the fit: 68 % intervals of every parameter, e and ω included, and of f(m3) and U, honest when the parameters depend on each other (as in OCFit). It takes a few seconds; more steps give steadier errors. The linear and quadratic ephemerides are linear problems, so their least-squares errors are already exact and the box is off. The **Uncertainty** stage also has a table of **priors**, one row per parameter of the chosen model in the units shown: *Flat* (the default: none), *Uniform* between the limits typed in **Lower / mean** and **Upper / σ**, or *Gaussian* with its mean and σ in those columns.
- **The third body on the diagram:** under the plot, **Show** draws the model alone or with its parts (the polynomial ephemeris and the light-time term, which sum to the model); **Extend by** (0–50 yr) draws it past the last minimum, dashed as a prediction. After an MCMC the 1σ band of the posterior's models is drawn too; without one the line says so.
- **Compare models** (Model stage): the linear, quadratic and cubic ephemerides, the segmented one (one period jump), and a sinusoid and a damped sinusoid on the linear ephemeris, side by side in the **Models** tab with χ², χ²ᵣ, BIC, AIC and ΔBIC. Below the table: which model the BIC prefers, the F-test of the parabola, dP/dt in s/yr and in d/Myr (the unit for pulsating stars' O−C of maxima) and the updated ephemeris as observers write it. Weights come from the errors or by method (visual 1, photographic 3, electronic 10); a robust fit (Huber or 3σ rejection) keeps outliers from pulling the ephemerides. A damped sinusoid that beats the plain one says the modulation is not strictly periodic: a magnetic cycle rather than a third body.
- **Periodogram** tab: after every fit, the periodogram of its residuals and its highest peak with the false-alarm probability. **Fit the highest peak as LTTE** fits a third body with its period searched around that peak.
- **Magnetic cycle (Applegate)…**: could the active star's magnetic cycle make the wave instead (Applegate 1992)? Type its mass, radius, temperature and luminosity and the binary's separation; from the third body's (or the sinusoid's) semi-amplitude and period it gives the energy needed against what the star radiates in one cycle (Tian et al. 2009; the two-zone model of Völschow et al. 2016) and says whether it is energetically feasible.

## Reading an O-C diagram {#lightcurves-reading-o-c-diagram}
- A straight sloping line: the period is slightly wrong — the fit corrects it.
- A parabola: the period changes (mass transfer, magnetic activity, angular-momentum loss).
- A wave: light-travel time effect of a third body, or apsidal motion (primary and secondary minima moving opposite to each other in eccentric systems).
- Errors matter: minima without errors are given equal weight.

## Try it (practice data) {#lightcurves-try-it-practice}
**Help → Practice data for a first night…** also writes two files for this chapter into the folder you choose:

1. `pulsator.csv` — 27 days of a star that pulsates at two frequencies. Open it in Light curves → Frequency
   analysis and run it: the first frequency found is **8.123 c/d** (amplitude 10 mmag), the second **11.470 c/d**.
2. `minima.txt` — 12 years of primary minima of an eclipsing binary with period 0.8123456 d. Load it in the O−C
   window with T0 = 2455000.1234 and that period, choose Third body and fit: the third body's period comes out
   near **2900 days** and the light-travel-time amplitude near **0.005 d** (7 minutes). Or keep Linear ephemeris and
   fit: the **Periodogram** tab's highest peak lies near 2900 days; **Fit the highest peak as LTTE** gives the same
   third body.

If you find these numbers, the steps work as they should on your machine.

