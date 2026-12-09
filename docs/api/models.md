# models

Python: `from astrowb import api; api.models.<step>(…)`; command line: `astrowb-cli run models.<step> key=value …`.

## models.eb_fit

```text
models.eb_fit  (Fit the light-curve model)

Fit the detached-binary / transit model to a light-curve file; absolute dimensions when a
double-lined orbit is given; PHOEBE start files when export_dir is given.

inputs:      light_curve, start
optional:    orbit, export_dir
outputs:     model
  light_curve  (file)  Light curve
  start  (object)  Starting values
  orbit  (object)  Spectroscopic orbit
  export_dir  (new_folder)  Folder for the exported files
  model  (object)  Model fit
parameters (default):
  free = null  (object)  Free parameters: The model's parameters that are fitted; empty: the usual set
  ld1 = [0.0, 0.0]  (table)  Limb darkening, star 1: Quadratic coefficients u1, u2
  ld2 = [0.0, 0.0]  (table)  Limb darkening, star 2: Quadratic coefficients u1, u2
  mcmc_steps = 0  (int, >= 0, <= 1000000)  MCMC steps: The most steps of the Markov chains for the errors (they stop earlier once converged); 0: none
  export_format = "phoebe"  (choice, one of phoebe, wd, transit)  Export for: PHOEBE, Wilson–Devinney or a transit-fitting program
  exposure = 0.0  (float, s, >= 0.0, <= 7200.0)  Exposure time: The model is averaged over each exposure; 0: short exposures
  bounds = null  (object)  Limits: Lower and upper limit per parameter; empty: the engine's own limits
  priors = null  (object)  Priors: Prior per parameter for the MCMC: uniform or log-uniform; empty: uniform
```

## models.eb_scan

```text
models.eb_scan  (Scan a parameter of the light-curve model)

χ² of the light-curve model against one parameter held on a grid from low to high, the other free ones
refitted at each value (models/scan.py): the minimum, its 1σ range and how sharply the data decide it.

inputs:      light_curve, start
outputs:     scan
  light_curve  (file)  Light curve
  start  (object)  Starting values
  scan  (object)  Parameter scan
parameters (default):
  key = "incl"  (choice, one of period, t0, r_sum, k, incl, j, ecosw, esinw, l3)  Parameter to scan
  low = 80.0  (float)  From
  high = 90.0  (float)  To
  steps = 11  (int, >= 3, <= 201)  Grid values: Each one is a full fit of the other free parameters
  free = null  (object)  Free parameters: Refitted at each grid value; none: the usual ones
  ld1 = [0.0, 0.0]  (object)  Limb darkening of star 1 (u1, u2)
  ld2 = [0.0, 0.0]  (object)  Limb darkening of star 2 (u1, u2)
  exposure = 0.0  (float, s, >= 0.0)  Exposure time
  bounds = null  (object)  Limits: {name: (lower, upper)}; none: the model's own
```

## models.visual_orbit

```text
models.visual_orbit  (Fit the visual orbit)

Visual-binary orbit from "epoch theta rho [rho_err] [theta_err]" lines (see models/visual.py).

inputs:      measures
outputs:     orbit
  measures  (object)  Measures of the visual binary
  orbit  (object)  Spectroscopic orbit
parameters (default):
  p_min = null  (float, yr, >= 0.0)  Shortest period: With the longest: the search stays inside; empty: free
  p_max = null  (float, yr, >= 0.0)  Longest period: With the shortest: the search stays inside; empty: free
  parallax_mas = null  (float, mas, >= 0.0)  Parallax: Gives the total mass; empty: none
```
