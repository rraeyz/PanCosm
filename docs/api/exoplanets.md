# exoplanets

Python: `from astrowb import api; api.exoplanets.<step>(…)`; command line: `astrowb-cli run exoplanets.<step> key=value …`.

## exoplanets.global_fit

```text
exoplanets.global_fit  (Global fit of transits and velocities)

One planet fitted to every transit night (a straight-line baseline per night) and the radial velocities (a
zero point and a jitter); its values with their errors.

inputs:      light_curves
optional:    velocities
outputs:     global_fit
  light_curves  (object)  Light curves of the transits
  velocities  (object)  Radial velocities (time, rv, rv_err)
  global_fit  (object)  Global fit
parameters (default):
  period = 1.0  (float, d, >= 0.0)  Period (start): Close enough that the nights' transits are counted right
  tc = 0.0  (float, d)  Mid-transit time (start): 0: the middle of the first light curve
  k = 0.1  (float, >= 0.0, <= 0.5)  Radius ratio (start): Rp/R★; the square root of the depth
  a_rs = 8.0  (float, >= 1.0)  Scaled distance (start): a/R★
  b = 0.3  (float, >= 0.0, <= 1.5)  Impact parameter (start): 0: across the centre of the star
  u1 = 0.4  (float)  Limb darkening u1: Quadratic law, fixed
  u2 = 0.2  (float)  Limb darkening u2: Quadratic law, fixed
  mcmc_steps = 0  (int, >= 0, <= 100000)  MCMC steps: Posterior errors after the fit; 0: first-order errors of the fit
```
