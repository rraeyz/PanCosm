# timeseries

Python: `from astrowb import api; api.timeseries.<step>(…)`; command line: `astrowb-cli run timeseries.<step> key=value …`.

## timeseries.bav_minima

```text
timeseries.bav_minima  (Minima from the BAV database (LkDB))

Minima of a star from the BAV's Lichtenknecker-Database (needs the internet once; cached; the database's
terms forbid passing its data on).

inputs:      name
outputs:     minima
  name  (text)  Name
  minima  (object)  Times of minimum
```

## timeseries.detection_limits

```text
timeseries.detection_limits  (Detection limits)

What could have been detected (PER-12): the recovered fraction of injected signals over periods × amplitudes.

inputs:      time, flux
outputs:     limits
  time  (object)  Times
  flux  (object)  Flux
  limits  (object)  Recovered fraction over periods and amplitudes
parameters (default):
  shape = "sinusoid"  (choice, one of sinusoid, transit, eclipse)  Signal shape: Sinusoids are searched with Lomb–Scargle, transits and eclipses with box least squares
  size = 10  (int, >= 2, <= 50)  Grid size: Periods and amplitudes tried, each
  injections = 10  (int, >= 1, <= 200)  Injections per cell: Signals injected at each period and amplitude, at random phases
  duration = 0.05  (float, >= 0.001, <= 0.4)  Dip duration: Transit or eclipse duration as a fraction of the period
```

## timeseries.eclipse_times

```text
timeseries.eclipse_times  (Times of all eclipses)

Times of every eclipse by the star's own template (OC-3, etv.all_eclipses), in the unit of the times.

inputs:      time, flux
outputs:     eclipses
  time  (object)  Times
  flux  (object)  Flux
  eclipses  (object)  Times of the eclipses (cycle, time, error, kind)
parameters (default):
  t0 = 0.0  (time, d)  Reference T0: Time of a primary minimum of the ephemeris
  period = 1.0  (float, d, >= 0.0)  Period: Period of the ephemeris that places each eclipse
  mode = "auto"  (choice, one of auto, dense, sparse)  Data: Dense: one time per eclipse; sparse: one per chunk of points; automatic: dense when the points are closer than 1/50 of the period
  window = 0.08  (float, >= 0.01, <= 0.25)  Window (phase): Half-width of each eclipse's window, as a fraction of the period
  odd_even = false  (bool)  Average odd and even cycles: Cycles 2n and 2n+1 as one point, so a spot's alternating shift cancels
  magnitudes = false  (bool)  Magnitudes: The values are magnitudes (an eclipse makes them larger)
```

## timeseries.flares

```text
timeseries.flares  (Find flares)

Flares (PER-15): each one's start, peak and end (in the unit of the times, days), amplitude, equivalent
duration and its error in seconds, and with the quiescent luminosity its energy (erg, Hawley et al. 2014).

inputs:      time, flux
optional:    flux_err
outputs:     flares
  time  (object)  Times
  flux  (object)  Flux
  flux_err  (object)  Flux errors
  flares  (object)  Flares (start, peak, end, equivalent duration, energy)
parameters (default):
  n_sigma = 3.0  (float, >= 0.0)  Threshold (σ): A point is raised above the running median by more than this many robust standard deviations
  n_points = 3  (int, >= 1)  Fewest points: A flare is at least this many consecutive raised points
  window = null  (float, d, >= 0.0)  Running median window: The running median that removes the rotation; empty: 60 times the cadence
  l_quiescent = null  (float, erg/s, >= 0.0)  Quiescent luminosity: The star's luminosity in the observed band: each flare's energy is its equivalent duration times this; empty: no energies
```

## timeseries.fourier_shape

```text
timeseries.fourier_shape  (Fourier parameters of the curve's shape)

The folded curve's shape (PER-10), magnitudes: the Fourier series' order, A₀ and amplitudes, R_k1 and φ_k1
with errors, rise time, skewness, and Jurcsik & Kovács 1996's [Fe/H] — meaningful only for an RRab star
observed in V, and valid only where its compatibility condition holds.

inputs:      time, flux
outputs:     fourier_shape
  time  (object)  Times
  flux  (object)  Flux
  fourier_shape  (object)  Fourier parameters, rise time, skewness and [Fe/H] (valid only for RRab stars in V)
parameters (default):
  period = null  (float, d, >= 0.0)  Period: The period the curve is folded with
  max_order = 10  (int, >= 1, <= 30)  Highest order: The Fourier series' order is chosen by BIC up to this one
```

## timeseries.frequencies

```text
timeseries.frequencies  (Frequency analysis)

Amplitude spectrum, spectral window, prewhitened multi-frequency fit and times of maximum.

inputs:      time, flux
outputs:     frequencies, grid, spectrum, residual_spectrum, window, maxima, rms, t_ref, zero_point, clean_spectrum
  time  (object)  Times
  flux  (object)  Flux
  frequencies  (object)  Frequencies
  grid  (folder)  Folder of model spectra
  spectrum  (file)  Spectrum
  residual_spectrum  (object)  Residual frequency spectrum
  window  (object)  Spectral window
  maxima  (object)  Times of maximum
  rms  (object)  Scatter of the residuals
  t_ref  (object)  Reference time
  zero_point  (object)  Zero point
  clean_spectrum  (object)  Cleaned frequency spectrum
parameters (default):
  f_max = 50.0  (float, c/d, >= 0.0)  Highest frequency: The spectrum is computed from 0 up to this frequency
  n_max = 10  (int, >= 1, <= 200)  Most frequencies: Prewhitening stops after this many frequencies
  snr_min = 4.0  (float, >= 0.0)  Smallest S/N: A peak below this signal-to-noise ends the prewhitening (Breger 1993: 4)
  magnitudes = false  (bool)  Magnitudes: The values are magnitudes (brighter is smaller), for the times of maximum
  clean = false  (bool)  CLEAN spectrum: Also a spectrum with the aliases of the sampling removed (Roberts et al. 1987)
```

## timeseries.minimum

```text
timeseries.minimum  (Time of minimum)

Time of minimum of a light curve; with t0 and period also epoch and O-C (days). detrend_with: quantities
(airmass, fwhm, sky, x, y) fitted together with the trapezoid, on the light curve before any detrending
(plans/photometry.md item 16).

inputs:      light_curve
outputs:     minimum
  light_curve  (file)  Light curve
  minimum  (object)  Time of minimum
parameters (default):
  method = "kvw"  (choice, one of kvw, trapezoid, mikulasek, gaussian, lorentzian, bisector, polynomial)  Method: Kwee–van Woerden for eclipses, a trapezoid for transits; or Mikulášek's eclipse model, a Gaussian, a Lorentzian, the bisector or a polynomial (each with its three errors)
  t0 = null  (time, d)  Reference T0: With the period: every eclipse in the curve gets its own time
  period = null  (float, d, >= 0.0)  Period: Period of the ephemeris used to count the cycles
  detrend_with = []  (table)  Detrend against: Airmass, sky, position… fitted with the transit (trapezoid only)
```

## timeseries.mission_lc

```text
timeseries.mission_lc  (Download a mission light curve)

TESS / Kepler / K2 pipeline light curves of a target from MAST, each divided by its median and joined (needs
the internet); products: the obs_ids chosen from timeseries.mission_products, else the usual pipeline.

inputs:      target, folder
outputs:     light_curve
  target  (text)  Target
  folder  (new_folder)  Folder the light curves are saved in
  light_curve  (file)  Light curve
parameters (default):
  mission = "TESS"  (choice, one of TESS, Kepler, K2)  Mission: The space telescope whose light curves are fetched
  flux = "PDCSAP"  (choice, one of PDCSAP, SAP)  Flux: PDCSAP: corrected for the spacecraft; SAP: as measured
  quality = "default"  (choice, one of default, hard, none)  Flagged points left out: default: points the pipeline marks as useless; hard: also those that may be good; none: keep all
  products = null  (object)  Products: The archive's light curves chosen per sector; empty: the usual pipeline
```

## timeseries.mission_products

```text
timeseries.mission_products  (List a mission's light curves)

The light curves MAST has of a target (author, exposure, sector), to choose one per sector (PER-7).

inputs:      target
outputs:     products
  target  (text)  Target
  products  (object)  Light curves in the archive
parameters (default):
  mission = "TESS"  (choice, one of TESS, Kepler, K2)  Mission: The space telescope whose light curves are listed
```

## timeseries.oc_fit

```text
timeseries.oc_fit  (Fit the O−C diagram)

Third-body or apsidal-motion fit to "time [error] [I/II]" lines, with MCMC errors when mcmc_steps > 0: a task,
so the page stays usable during the chain and it can be cancelled. The fit is oc_models.to_dict's (JSON for the
project log, the thinned chain included: a corner plot reopens from it without sampling again).

inputs:      minima
outputs:     fit
  minima  (object)  Times of minimum
  fit  (object)  O−C fit
parameters (default):
  model = "ltte"  (choice, one of ltte, apsidal)  Model: Third body (light-travel time) or apsidal motion
  t0 = 0.0  (time, d)  Reference T0: Epoch zero of the ephemeris
  period = 1.0  (float, d, >= 0.0)  Period: Period of the ephemeris used to count the cycles
  mcmc_steps = 0  (int, >= 0, <= 1000000)  MCMC steps: The most steps of the Markov chains for the errors (they stop earlier once converged); 0: none
  p3_min = 0.0  (float, d, >= 0.0)  Shortest P3: Third body: the shortest orbital period searched; 0: from the data
  p3_max = 0.0  (float, d, >= 0.0)  Longest P3: Third body: the longest orbital period searched; 0: from the data
  priors = null  (object)  Priors: The MCMC's priors {parameter: ("uniform", lower, upper) or ("gaussian", mean, sigma)}; none: flat
```

## timeseries.occultation

```text
timeseries.occultation  (Occultation timing)

Square-well fit of an occultation light curve (PHO-38): D, R, duration and drop, in the unit of the times.

inputs:      time, flux
outputs:     occultation
  time  (object)  Times
  flux  (object)  Flux
  occultation  (object)  Occultation fit
parameters (default):
  nboot = 100  (int, >= 0, <= 10000)  Bootstrap draws: Draws for the errors of the disappearance and reappearance times
```

## timeseries.period

```text
timeseries.period  (Period search)

Period search of a light curve (Lomb-Scargle, BLS, PDM, ANOVA, generalised LS, multi-harmonic AoV,
conditional entropy, string length, multiband, PDM with covers, Jurkevich, DCDFT, ACF or FALC): the periodogram
and the best periods.

inputs:      time, flux
optional:    err, point_bands
outputs:     periods, power, best, warnings, peaks, fap, peak_faps, peak_snr, peak_snr_bk, sde, peak_snr_local
  time  (object)  Times
  flux  (object)  Flux
  err  (object)  Errors
  point_bands  (object)  Band of each point
  periods  (object)  Periods
  power  (object)  Periodogram
  best  (object)  Best period
  warnings  (object)  Warnings
  peaks  (object)  Highest peaks and their aliases
  fap  (number)  False-alarm probability
  peak_faps  (object)  False-alarm probability of each listed peak
  peak_snr  (object)  Signal-to-noise ratio of each listed peak (Breger et al. 1993)
  peak_snr_bk  (object)  Signal-to-noise ratio of each listed peak and its threshold (Baran & Koen 2021)
  sde  (number)  Signal detection efficiency (Kovács et al. 2002)
  peak_snr_local  (object)  Signal-to-noise ratio of each listed peak over the local (red) noise
parameters (default):
  method = "lomb-scargle"  (choice, one of lomb-scargle, bls, pdm, anova, gls, aovmh, conditional_entropy, string_length, multiband, pdm_covers, jurkevich, dcdft, acf, falc)  Method: Pulsators: Lomb–Scargle, the generalised one or the date-compensated DFT; transits: box least squares; eclipsing binaries: multi-harmonic AoV, phase dispersion (with or without covers), Jurkevich or string length; sparse survey data: conditional entropy; several bands together: multiband (needs the band of each point); spotted stars from continuous data: autocorrelation (ACF); asteroids: FALC (a zero point per band when the points have bands, else one for all)
  p_min = 0.05  (float, d, >= 0.0)  Shortest period: The search starts here
  p_max = null  (float, d, >= 0.0)  Longest period: Empty: half the time span
```

## timeseries.read_light_curve

```text
timeseries.read_light_curve  (Read a light-curve file)

A saved light curve (.lc.ecsv, or the Photometry window's CSV export) as the dict the photometry steps output,
so a recipe can start from it (PHO-48).

inputs:      lc_file
outputs:     light_curve
  lc_file  (file)  Light-curve file (.lc.ecsv)
  light_curve  (file)  Light curve
```

## timeseries.seismology

```text
timeseries.seismology  (Seismology: νmax, Δν and the background)

Solar-like oscillations (PER-14): the power density spectrum (µHz, ppm²/µHz), νmax, Δν, the scaling-relation
mass and radius (solar units) with Teff, and optionally the fitted background. Times in days.

inputs:      time, flux
outputs:     seismology
  time  (object)  Times
  flux  (object)  Flux
  seismology  (object)  νmax, Δν, mass and radius, background and spectrum
parameters (default):
  teff = null  (float, K, >= 0.0)  Teff: The star's effective temperature, for the scaling-relation mass and radius; empty: they are left out
  f_max = null  (float, µHz, >= 0.0)  Highest frequency: The spectrum ends at this frequency; empty: the Nyquist frequency
  numax_min = null  (float, µHz, >= 0.0)  Lowest νmax: νmax is searched from this frequency; empty: the whole spectrum
  numax_max = null  (float, µHz, >= 0.0)  Highest νmax: νmax is searched up to this frequency (with the lowest νmax)
  fit_background = true  (bool)  Fit the background: Kallinger et al. 2014's granulation background and Gaussian envelope, by maximum likelihood, with errors
```

## timeseries.survey_lc

```text
timeseries.survey_lc  (Download a survey light curve)

ZTF (IRSA) or AAVSO light curve of a star, one band, times in BJD_TDB (needs the internet).

inputs:      target
optional:    cache_file
outputs:     light_curve
  target  (text)  Target
  cache_file  (new_file)  File for the answers kept offline
  light_curve  (file)  Light curve
parameters (default):
  source = "ZTF"  (choice, one of ZTF, AAVSO)  Archive: Where the light curve comes from
  band = null  (band)  Band: One band of the archive; empty: the first; all: every band together
```

## timeseries.timefreq

```text
timeseries.timefreq  (Time–frequency map)

Time–frequency map (PER-9): WWZ (Z) or the sliding GLS (power) on a frequency × time grid, NaN as None where
a window holds too few points, and its ridge (the peak frequency at each time).

inputs:      time, flux
outputs:     timefreq
  time  (object)  Times
  flux  (object)  Flux
  timefreq  (object)  Time–frequency map and its ridge
parameters (default):
  method = "wwz"  (choice, one of wwz, sliding_gls)  Method: Foster's weighted wavelet Z-transform, or the GLS in sliding windows
  f_min = 0.1  (float, c/d, >= 0.0)  Lowest frequency: The map starts at this frequency (above 0)
  f_max = 5.0  (float, c/d, >= 0.0)  Highest frequency: The map ends at this frequency
  n_freq = 200  (int, >= 3, <= 5000)  Frequencies: Number of frequencies of the map
  n_times = 200  (int, >= 2, <= 5000)  Times: Number of times of the map
  c = 0.0125  (float, >= 0.0)  Decay constant c: WWZ: smaller is sharper in frequency and blurrier in time (Foster: 0.0125)
  window = 0.0  (float, d, >= 0.0)  Window: Sliding GLS: longer is sharper in frequency and blurrier in time; 0: a tenth of the time span
  min_points = 10  (int, >= 4)  Fewest points: A time with fewer points in its window is left empty
```

## timeseries.villanova_minima

```text
timeseries.villanova_minima  (Kepler minima from the Villanova catalogue)

Primary and secondary minima of a Kepler eclipsing binary from the Villanova catalogue's ETVs (needs the
internet once; cached).

inputs:      kic
outputs:     minima
  kic  (text)  Kepler Input Catalogue number (KIC)
  minima  (object)  Times of minimum
```
