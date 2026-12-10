# calibration

Python: `from astrowb import api; api.calibration.<step>(…)`; command line: `astrowb-cli run calibration.<step> key=value …`.

## calibration.run

```text
calibration.run  (Calibrate the frames)

Build every master the plan needs, then calibrate every light. Missing corrections are skipped and listed.
linearity: coefficients c0, c1, c2... of the camera's linearity correction (masters.linearity), or empty.

inputs:      frames, output_dir
outputs:     masters, calibrated, missing, failed_masters, arcs, dark_scales, trails, master_methods, lights_report
  frames  (object)  Frames
  output_dir  (new_folder)  Folder for masters and calibrated frames
  masters  (files)  Master frames
  calibrated  (files)  Calibrated frames
  missing  (object)  Missing calibration frames
  failed_masters  (object)  Masters that could not be made
  arcs  (files)  Calibrated arc frames
  dark_scales  (object)  Dark scale factors
  trails  (object)  Satellite trails found in the lights
  master_methods  (object)  How each master was combined
  lights_report  (object)  The lights before and after calibration
parameters (default):
  sigma = 3.0  (float, >= 0.0)  Sigma: Rejection limit of the masters in standard deviations
  master_combine = "auto"  (choice, one of auto, as before, sigclip, avsigclip, ccdclip, crreject, minmax, pclip, linear_fit, gesd, none)  Combine the masters by: auto: the rejection each kind needs (bias avsigclip or sigclip, dark high-side sigclip or ccdclip, flat minmax or sigclip); as before: clipped mean about the median; or one rejection for all
  camera_read_noise = 0.0  (float, e⁻, >= 0.0)  Camera read noise: For combining the darks by the noise model, with the gain (0: unknown)
  temp_tol = 2.0  (float, °C, >= 0.0)  Temperature tolerance: A dark is used for a light within this sensor temperature
  cosmic_rays = false  (bool)  Remove cosmic rays: L.A.Cosmic (astroscrappy) on every light
  read_noise = 10.0  (float, e⁻, >= 0.0)  Read noise: For the cosmic-ray search when the header does not give it
  optimize_dark = false  (bool)  Scale the dark: The dark is scaled to remove the most noise (as PixInsight's optimisation)
  fix_defects = false  (bool)  Mend bad pixels: Hot and cold pixels found in the masters are replaced by their neighbours
  divide_flat = true  (bool)  Divide by the flat: Off: bias and dark only
  split_colour = true  (bool)  Split colour frames: A colour camera's frames become one file per colour
  linearity = []  (table)  Linearity correction: Coefficients c0, c1, c2… of the camera's linearity curve; empty: none
  use = {}  (object)  Masters chosen by hand: {filter or *: {bias / dark / flat: a file of the group, or none}}; empty: matched
  write_planes = true  (bool)  Write variance and quality planes: Calibrated images as SCI / VAR / DQ extensions; off: plain FITS images
  find_trails = false  (bool)  Find satellite trails: Searched in every light (about 2-3 s per 2k frame), flagged in the DQ plane
  gain = 0.0  (float, e⁻/ADU, >= 0.0)  Gain: For the variance plane when the header does not give it (0: unknown)
  saturation = 0.0  (float, ADU, >= 0.0)  Saturation: Raw values from here on are flagged saturated when the header lacks it (0: none)
  library_folder = ""  (folder)  Library of masters: A light whose night has no master of a kind takes the library's within its validity; empty: none
```

## calibration.scan

```text
calibration.scan  (Scan the frames)

Camera raw files (DSLR, mirrorless) in the folder are first written as FITS to folder/fits_from_raw.
folder: calibration frames (bias / dark / flat) or everything mixed, several separated by ";"; lights: a folder
of light frames — as observers keep them (a BDF folder and a data folder), every frame there is a light whatever
its name, unless its own header states another type.

inputs:      folder
optional:    lights
outputs:     frames, problems, raw_converted
  folder  (folder)  Folder of the night's frames
  lights  (folder)  Folder of the lights
  frames  (object)  Frames
  problems  (object)  Problems found
  raw_converted  (files)  Camera raw files converted to FITS
parameters (default):
  clock_utc_offset = 0.0  (float, h, >= -14.0, <= 14.0)  Camera clock − UTC: For camera raw files and pictures without a UTC time (DSLR)
  rules = []  (object)  Header rules: Your own rules over the usual names, e.g. [{"key": "OBSTYPE", "value": "SKY", "kind": "flat"}]
  filter_aliases = {}  (object)  Filter names alike: Names that mean one filter, e.g. {"Clear": "L", "Lum": "L"}
```
