# calibration

Python: `from astrowb import api; api.calibration.<step>(…)`; command line: `astrowb-cli run calibration.<step> key=value …`.

## calibration.illumination

```text
calibration.illumination  (Correct the flat with the night sky)

A flat from the night sky (IRAF mkillumflat): the median of the dithered lights, stars cut out, over the
flat, smoothed, corrects the flat's large-scale illumination. images: the calibrated lights of one filter,
flat-fielded with `flat` (or not flat-fielded at all); refused when they moved less than twice a star's size.

inputs:      images, flat
outputs:     corrected_flat, illumination, illumination_range, calibrated
  images  (files)  Images
  flat  (file)  Flat frame
  corrected_flat  (new_file)  Flat corrected with the night sky
  illumination  (new_file)  Illumination correction
  illumination_range  (number)  Range of the illumination correction (%)
  calibrated  (files)  Calibrated frames
parameters (default):
  star_size_px = 10.0  (float, px, >= 1.0)  Star size: Stars are cut out this wide; the frames must have moved twice as far
  nsigma = 3.0  (float, >= 0.5)  Star threshold: Pixels this many sky noises above the sky count as stars
  smooth = 31  (int, px, >= 3)  Smoothing scale: Only structure larger than this is corrected; the flat keeps the rest
  correct_lights = true  (bool)  Flat-field the lights again: The lights are rewritten as if calibrated with the corrected flat
```

## calibration.run

```text
calibration.run  (Calibrate the frames)

Build every master the plan needs, then calibrate every light. Missing corrections are skipped and listed.
linearity: coefficients c0, c1, c2... of the camera's linearity correction (masters.linearity), or empty.
resume: lights (and masters) already written with this run's provenance hash are kept, not written again.

inputs:      frames, output_dir
outputs:     masters, calibrated, kept, missing, failed_masters, arcs, dark_scales, trails, master_methods, lights_report, warnings
  frames  (object)  Frames
  output_dir  (new_folder)  Folder for masters and calibrated frames
  masters  (files)  Master frames
  calibrated  (files)  Calibrated frames
  kept  (files)  Frames kept from an interrupted run
  missing  (object)  Missing calibration frames
  failed_masters  (object)  Masters that could not be made
  arcs  (files)  Calibrated arc frames
  dark_scales  (object)  Dark scale factors
  trails  (object)  Satellite trails found in the lights
  master_methods  (object)  How each master was combined
  lights_report  (object)  The lights before and after calibration
  warnings  (object)  Warnings
parameters (default):
  sigma = 3.0  (float, >= 0.0)  Sigma: Rejection limit of the masters in standard deviations
  master_combine = "auto"  (choice, one of auto, as before, sigclip, avsigclip, ccdclip, crreject, minmax, pclip, linear_fit, gesd, none)  Combine the masters by: auto: the rejection each kind needs (bias avsigclip or sigclip, dark high-side sigclip or ccdclip, flat minmax or sigclip); as before: clipped mean about the median; or one rejection for all
  camera_read_noise = 0.0  (float, e⁻, >= 0.0)  Camera read noise: For combining the darks by the noise model, with the gain (0: unknown)
  temp_tol = 2.0  (float, °C, >= 0.0)  Temperature tolerance: A dark is used for a light within this sensor temperature
  cosmic_rays = false  (bool)  Remove cosmic rays: L.A.Cosmic (astroscrappy) on every light
  read_noise = 0.0  (float, e⁻, >= 0.0)  Read noise: For the cosmic-ray search when the header does not give it (0: the camera profile's)
  cosmic_sigclip = 4.5  (float, >= 0.5)  Cosmic-ray limit (sigclip): L.A.Cosmic's detection limit in noise units (imaging 4.5, spectra 5)
  cosmic_sigfrac = 0.3  (float, >= 0.01, <= 1.0)  Cosmic-ray neighbour limit (sigfrac): Neighbours of a hit are taken down to this fraction of the limit
  cosmic_objlim = 5.0  (float, >= 0.5)  Cosmic-ray contrast to stars (objlim): Higher keeps sharp star cores (under-sampled stars 10–20), but misses faint hits
  optimize_dark = false  (bool)  Scale the dark: The dark is scaled to remove the most noise (as PixInsight's optimisation)
  sensor = "unknown"  (choice, one of unknown, CCD, CMOS)  Sensor: The camera profile's sensor kind; CMOS: darks are not scaled unless asked
  scale_darks = "auto"  (choice, one of auto, on, off)  Scale darks of another exposure: auto: off for a CMOS sensor (amplifier glow does not grow with time), on otherwise
  fix_defects = false  (bool)  Mend bad pixels: Hot and cold pixels found in the masters are replaced by their neighbours
  defect_repair = "neighbours"  (choice, one of neighbours, rows, none)  Bad pixels: neighbours: the median of the good ones; rows: along the row; none: only flagged (right for photometry)
  divide_flat = true  (bool)  Divide by the flat: Off: bias and dark only
  equalise_cfa = false  (bool)  Equalise colour flats: Each colour of a Bayer master flat is scaled to one median before it divides, so the flat corrects vignetting and dust but not the colour balance (Siril's "equalise CFA"); mono frames are not changed
  split_colour = true  (bool)  Split colour frames: A colour camera's frames become one file per colour
  linearity = []  (table)  Linearity correction: Coefficients c0, c1, c2… of the camera's linearity curve; empty: none
  use = {}  (object)  Masters chosen by hand: {filter or *: {bias / dark / flat: a file of the group, or none}}; empty: matched
  write_planes = true  (bool)  Write variance and quality planes: Calibrated images as SCI / VAR / DQ extensions; off: plain FITS images
  find_trails = false  (bool)  Find satellite trails: Searched in every light (about 2-3 s per 2k frame), flagged in the DQ plane
  gain = 0.0  (float, e⁻/ADU, >= 0.0)  Gain: For the variance plane when the header does not give it (0: unknown)
  saturation = 0.0  (float, ADU, >= 0.0)  Saturation: Raw values from here on are flagged saturated when the header lacks it (0: none)
  library_folder = ""  (folder)  Library of masters: A light whose night has no master of a kind takes the library's within its validity; empty: none
  name_pattern = "{name}"  (text)  Name of calibrated files: Tokens {name} {object} {filter} {date} {night} {exptime} {n} {type}; / makes sub-folders
  data_type = "float32"  (choice, one of float32, float32_rice, int16)  Calibrated files written as: float32: exact; float32_rice: compressed, floats quantised far below the noise; int16: 16-bit for other programs, values rounded. Masters and files with planes stay float32
  resume = false  (bool)  Resume: Frames already written by an earlier run with the same inputs and settings are kept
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
