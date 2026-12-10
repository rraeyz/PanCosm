# Glossary
The astronomy terms of the program, each in one sentence. The Turkish guide and interface use one fixed word for each of them (the list `resources/i18n/glossary.toml`).

## Objects {#glossary-objects}
- **variable star** — a star whose brightness changes with time.
- **eclipsing binary** — a pair of stars orbiting each other whose orbit we see nearly edge-on, so that each star in turn passes in front of the other.
- **exoplanet** — a planet orbiting a star other than the Sun.
- **asteroid** — a small rocky body orbiting the Sun.
- **comet** — an icy body orbiting the Sun that grows a coma and a tail near the Sun.

## Instruments and observing {#glossary-instruments-observing}
- **telescope** — the optics that collect the light of the sky and form an image.
- **mount** — the motorised support that points the telescope and follows the sky's turning.
- **focuser** — the part that moves the camera or an optical element to bring the stars to a sharp focus.
- **filter wheel** — a wheel that puts one of several colour filters in front of the camera.
- **camera** — the detector, usually a CCD or CMOS chip, that records the image.
- **dome** — the building's turning roof with a slit the telescope looks through.
- **guiding** — correcting the mount's tracking during an exposure by following a star.
- **guide star** — the star the guiding follows.
- **focal length** — the distance over which the telescope brings light to a focus; with the pixel size it sets the pixel scale.
- **pixel scale** — the angle on the sky that one pixel covers, in arcseconds per pixel.
- **exposure** — one recording of the camera, with its exposure time.
- **shutter** — the part that opens and closes the light path to the camera.
- **seeing** — the blurring of star images by the turbulent air, measured as the stars' FWHM.
- **scintillation** — the fast twinkling of a star's brightness caused by the air, a noise in photometry of bright stars.
- **airmass** — the length of the air the light passes through, relative to straight up (1 at the zenith, about 2 at 30° altitude).
- **altitude** — the angle of an object above the horizon.
- **azimuth** — the direction of an object along the horizon, measured from north through east.
- **meridian** — the line on the sky through the poles and the zenith, where an object is highest.
- **twilight** — the time between sunset (or sunrise) and the Sun reaching 18° below the horizon, when the sky is still brightened.
- **right ascension** — the east–west coordinate on the sky, like longitude.
- **declination** — the north–south coordinate on the sky, like latitude.

## Calibration and images {#glossary-calibration-images}
- **bias** — a zero-length exposure: the camera's electronic offset, removed from every frame.
- **dark frame** — an exposure with the shutter closed, recording the dark current.
- **dark current** — the signal the chip makes by its own heat, growing with exposure time and temperature.
- **flat** — an exposure of an evenly lit field that records the uneven sensitivity of pixels and the dust and vignetting of the optics.
- **master** — the combination of many bias, dark or flat frames into one with less noise.
- **calibration frame** — a bias, dark or flat frame, used to correct the science frames.
- **science frame** — an exposure of the object you observe.
- **read noise** — the noise added by reading the chip out, the same in every pixel and exposure.
- **gain** — the number of electrons per ADU.
- **ADU** — the unit of the numbers the camera writes (analogue-to-digital units).
- **saturation** — the level above which a pixel records no more light, so its value is wrong.
- **linearity** — how closely the recorded value follows the light received; near saturation it falls off.
- **hot pixel** — a pixel with a much higher dark current than the others.
- **cosmic ray** — a particle hitting the chip and leaving a sharp bright spot or streak in one frame.
- **satellite trail** — the streak a satellite leaves across a frame.
- **stack** — the combination of many aligned frames into one deeper image.
- **drizzle** — a way of stacking frames onto a finer pixel grid that keeps more of their detail.
- **mosaic** — several frames side by side combined to cover a larger field.
- **plate solving** — finding where on the sky a frame looks by matching its stars with a catalogue.
- **WCS** — the world coordinate system in the FITS header that converts pixels to sky coordinates.
- **astrometry** — the measuring of positions on the sky.
- **FWHM** — the full width at half maximum of a star image, the measure of its sharpness.
- **PSF** — the point spread function: the shape a point of light takes in the image.

## Photometry {#glossary-photometry}
- **photometry** — the measuring of the brightness of objects.
- **differential photometry** — measuring a star against other stars of the same frame, so that the air and the clouds cancel out.
- **aperture** — the circle around a star whose light is summed.
- **sky annulus** — the ring around the aperture where the sky level is measured.
- **background** — the light of the sky under a star, removed from its flux.
- **centroid** — the light-weighted centre of a star image.
- **flux** — the light received from an object, here in ADU or electrons summed in the aperture.
- **magnitude** — the logarithmic brightness scale of astronomy: 5 magnitudes are a factor of 100, larger means fainter.
- **comparison star** — a star of steady brightness the target is measured against.
- **check star** — a second steady star measured like the target, to show that the comparison star does not vary.
- **standard star** — a star with accurately published magnitudes, used to put measurements on a standard system.
- **standard field** — a field with many standard stars.
- **zero point** — the constant that turns instrumental magnitudes into standard ones.
- **colour term** — the correction for the difference between your filter and camera and the standard system, proportional to the star's colour.
- **extinction** — the dimming of starlight by the air, growing with airmass.
- **signal-to-noise** — the flux divided by its error; its inverse is roughly the error in magnitudes.

## Time and light curves {#glossary-time-light-curves}
- **light curve** — brightness against time.
- **Julian date** — a continuous count of days used for astronomical times.
- **UTC** — the civil time scale of clocks and of most camera headers.
- **barycentric** — referred to the centre of mass of the Solar System, so that the Earth's motion does not shift the times.
- **heliocentric** — referred to the centre of the Sun, an older approximation of barycentric.
- **BJD** — the barycentric Julian date, the time scale of timings (BJD_TDB).
- **HJD** — the heliocentric Julian date.
- **period** — the time after which a regular change repeats.
- **phase** — the position within the period, from 0 to 1.
- **frequency** — the number of cycles per day, the inverse of the period.
- **amplitude** — the size of a variation, from its mean to its peak.
- **periodogram** — the strength of a periodic signal against trial periods or frequencies.
- **false-alarm probability** — the chance that noise alone makes a peak as high as the one found.
- **prewhitening** — removing a found frequency from the data to search for the next.
- **time of minimum** — the moment of the lowest brightness of an eclipse.
- **primary minimum** — the deeper eclipse of an eclipsing binary.
- **secondary minimum** — the shallower eclipse, half a period from the primary in a circular orbit.
- **ephemeris** — the formula that predicts the times of minima or transits: a reference time and a period.
- **O−C** — observed minus calculated: the difference between a measured time and the ephemeris' prediction.
- **third body** — an unseen companion whose orbit moves the binary back and forth, so that its eclipses come early and late.
- **apsidal motion** — the slow turning of an eccentric orbit, which moves the secondary minimum against the primary.
- **eclipse** — one star of a binary passing in front of the other.
- **transit** — a planet passing in front of its star.
- **mid-transit** — the middle time of a transit.
- **occultation** — the planet passing behind its star.
- **depth** — how much light is lost at the deepest point of an eclipse or transit.
- **duration** — the time from the start to the end of an eclipse or transit.
- **limb darkening** — the star's disc being darker at its edge, which rounds the bottom of a transit.

## Spectroscopy {#glossary-spectroscopy}
- **spectrum** — the light of an object spread out by wavelength.
- **wavelength** — the colour of light given as a length, in ångströms or nanometres.
- **dispersion** — the wavelength range that one pixel of the spectrum covers.
- **resolving power** — R = λ/Δλ, the finest detail in wavelength a spectrograph separates.
- **slit** — the narrow opening that lets the light of one object into the spectrograph.
- **long slit** — a spectrograph with a long slit, giving one spectrum along the slit.
- **echelle** — a spectrograph that splits the spectrum into many orders stacked on the chip, at high resolving power.
- **arc lamp** — a lamp of a known gas whose lines calibrate the wavelengths.
- **arc line** — one emission line of the arc lamp.
- **line list** — the table of the arc lamp's line wavelengths.
- **wavelength solution** — the formula that turns a pixel position into a wavelength.
- **continuum** — the smooth part of a spectrum under the lines.
- **emission** — light added at a line above the continuum.
- **equivalent width** — the strength of a line: the width of a continuum strip with the same area.
- **telluric** — made by the Earth's air: the absorption lines of water and oxygen in a spectrum.
- **radial velocity** — the speed of an object towards or away from us, measured from the Doppler shift of its lines.
- **cross-correlation** — measuring a shift by sliding a template along a spectrum and finding the best match.
- **double-lined** — a binary whose spectrum shows the lines of both stars.
- **spectral type** — the class of a star by its spectrum (O B A F G K M), following its temperature.
- **luminosity class** — the class of a star by its size and brightness (I supergiants to V dwarfs).
- **cube** — a data cube: an image with a spectrum in each pixel.
- **spaxel** — one spatial pixel of a data cube.

## Fitting and orbits {#glossary-fitting-orbits}
- **least squares** — fitting a model by making the sum of the squared, weighted residuals smallest.
- **residuals** — the data minus the fitted model.
- **uncertainty** — the error of a value: the range it is likely to lie in.
- **standard deviation** — the spread of values around their mean.
- **rms** — the root mean square, here of the residuals.
- **weight** — how much a point counts in a fit, usually one over its error squared.
- **outlier** — a point far from the others or from the model.
- **clipping** — leaving out points more than a set number of standard deviations from the mean, repeated until none is left.
- **MCMC** — Markov chain Monte Carlo: drawing many parameter sets in proportion to their probability, to give each parameter's uncertainty.
- **Markov chain** — a sequence of draws in which each depends only on the one before.
- **prior** — what is assumed about a parameter before the data.
- **posterior** — the probability of the parameters given the data and the prior.
- **orbit** — the path of one body around another.
- **inclination** — the tilt of an orbit to the sky (90° seen edge-on).
- **eccentricity** — how far an orbit is from a circle (0 a circle).
- **semi-major axis** — half the long axis of an elliptical orbit.
