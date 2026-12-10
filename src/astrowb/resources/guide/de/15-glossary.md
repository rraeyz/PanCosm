# Glossary
The astronomy terms of the program, each in one sentence. The Turkish guide and interface use one fixed word for each of them (the list `resources/i18n/glossary.toml`).

## Objects {#glossary-objects}
- **variable star** — a star whose brightness changes with time. {#glossary-variable-star}
- **eclipsing binary** — a pair of stars orbiting each other whose orbit we see nearly edge-on, so that each star in turn passes in front of the other. {#glossary-eclipsing-binary}
- **exoplanet** — a planet orbiting a star other than the Sun. {#glossary-exoplanet}
- **asteroid** — a small rocky body orbiting the Sun. {#glossary-asteroid}
- **comet** — an icy body orbiting the Sun that grows a coma and a tail near the Sun. {#glossary-comet}

## Instruments and observing {#glossary-instruments-observing}
- **telescope** — the optics that collect the light of the sky and form an image. {#glossary-telescope}
- **mount** — the motorised support that points the telescope and follows the sky's turning. {#glossary-mount}
- **focuser** — the part that moves the camera or an optical element to bring the stars to a sharp focus. {#glossary-focuser}
- **filter wheel** — a wheel that puts one of several colour filters in front of the camera. {#glossary-filter-wheel}
- **camera** — the detector, usually a CCD or CMOS chip, that records the image. {#glossary-camera}
- **dome** — the building's turning roof with a slit the telescope looks through. {#glossary-dome}
- **guiding** — correcting the mount's tracking during an exposure by following a star. {#glossary-guiding}
- **guide star** — the star the guiding follows. {#glossary-guide-star}
- **focal length** — the distance over which the telescope brings light to a focus; with the pixel size it sets the pixel scale. {#glossary-focal-length}
- **pixel scale** — the angle on the sky that one pixel covers, in arcseconds per pixel. {#glossary-pixel-scale}
- **exposure** — one recording of the camera, with its exposure time. {#glossary-exposure}
- **shutter** — the part that opens and closes the light path to the camera. {#glossary-shutter}
- **seeing** — the blurring of star images by the turbulent air, measured as the stars' FWHM. {#glossary-seeing}
- **scintillation** — the fast twinkling of a star's brightness caused by the air, a noise in photometry of bright stars. {#glossary-scintillation}
- **airmass** — the length of the air the light passes through, relative to straight up (1 at the zenith, about 2 at 30° altitude). {#glossary-airmass}
- **altitude** — the angle of an object above the horizon. {#glossary-altitude}
- **azimuth** — the direction of an object along the horizon, measured from north through east. {#glossary-azimuth}
- **meridian** — the line on the sky through the poles and the zenith, where an object is highest. {#glossary-meridian}
- **twilight** — the time between sunset (or sunrise) and the Sun reaching 18° below the horizon, when the sky is still brightened. {#glossary-twilight}
- **right ascension** — the east–west coordinate on the sky, like longitude. {#glossary-right-ascension}
- **declination** — the north–south coordinate on the sky, like latitude. {#glossary-declination}

## Calibration and images {#glossary-calibration-images}
- **bias** — a zero-length exposure: the camera's electronic offset, removed from every frame. {#glossary-bias}
- **dark frame** — an exposure with the shutter closed, recording the dark current. {#glossary-dark-frame}
- **dark current** — the signal the chip makes by its own heat, growing with exposure time and temperature. {#glossary-dark-current}
- **flat** — an exposure of an evenly lit field that records the uneven sensitivity of pixels and the dust and vignetting of the optics. {#glossary-flat}
- **master** — the combination of many bias, dark or flat frames into one with less noise. {#glossary-master}
- **calibration frame** — a bias, dark or flat frame, used to correct the science frames. {#glossary-calibration-frame}
- **science frame** — an exposure of the object you observe. {#glossary-science-frame}
- **read noise** — the noise added by reading the chip out, the same in every pixel and exposure. {#glossary-read-noise}
- **gain** — the number of electrons per ADU. {#glossary-gain}
- **ADU** — the unit of the numbers the camera writes (analogue-to-digital units). {#glossary-adu}
- **saturation** — the level above which a pixel records no more light, so its value is wrong. {#glossary-saturation}
- **linearity** — how closely the recorded value follows the light received; near saturation it falls off. {#glossary-linearity}
- **hot pixel** — a pixel with a much higher dark current than the others. {#glossary-hot-pixel}
- **cosmic ray** — a particle hitting the chip and leaving a sharp bright spot or streak in one frame. {#glossary-cosmic-ray}
- **satellite trail** — the streak a satellite leaves across a frame. {#glossary-satellite-trail}
- **stack** — the combination of many aligned frames into one deeper image. {#glossary-stack}
- **drizzle** — a way of stacking frames onto a finer pixel grid that keeps more of their detail. {#glossary-drizzle}
- **mosaic** — several frames side by side combined to cover a larger field. {#glossary-mosaic}
- **plate solving** — finding where on the sky a frame looks by matching its stars with a catalogue. {#glossary-plate-solving}
- **WCS** — the world coordinate system in the FITS header that converts pixels to sky coordinates. {#glossary-wcs}
- **astrometry** — the measuring of positions on the sky. {#glossary-astrometry}
- **FWHM** — the full width at half maximum of a star image, the measure of its sharpness. {#glossary-fwhm}
- **PSF** — the point spread function: the shape a point of light takes in the image. {#glossary-psf}

## Photometry {#glossary-photometry-terms}
- **photometry** — the measuring of the brightness of objects. {#glossary-photometry}
- **differential photometry** — measuring a star against other stars of the same frame, so that the air and the clouds cancel out. {#glossary-differential-photometry}
- **aperture** — the circle around a star whose light is summed. {#glossary-aperture}
- **sky annulus** — the ring around the aperture where the sky level is measured. {#glossary-sky-annulus}
- **background** — the light of the sky under a star, removed from its flux. {#glossary-background}
- **centroid** — the light-weighted centre of a star image. {#glossary-centroid}
- **flux** — the light received from an object, here in ADU or electrons summed in the aperture. {#glossary-flux}
- **magnitude** — the logarithmic brightness scale of astronomy: 5 magnitudes are a factor of 100, larger means fainter. {#glossary-magnitude}
- **comparison star** — a star of steady brightness the target is measured against. {#glossary-comparison-star}
- **check star** — a second steady star measured like the target, to show that the comparison star does not vary. {#glossary-check-star}
- **standard star** — a star with accurately published magnitudes, used to put measurements on a standard system. {#glossary-standard-star}
- **standard field** — a field with many standard stars. {#glossary-standard-field}
- **zero point** — the constant that turns instrumental magnitudes into standard ones. {#glossary-zero-point}
- **colour term** — the correction for the difference between your filter and camera and the standard system, proportional to the star's colour. {#glossary-colour-term}
- **extinction** — the dimming of starlight by the air, growing with airmass. {#glossary-extinction}
- **signal-to-noise** — the flux divided by its error; its inverse is roughly the error in magnitudes. {#glossary-signal-to-noise}

## Time and light curves {#glossary-time-light-curves}
- **light curve** — brightness against time. {#glossary-light-curve}
- **Julian date** — a continuous count of days used for astronomical times. {#glossary-julian-date}
- **UTC** — the civil time scale of clocks and of most camera headers. {#glossary-utc}
- **barycentric** — referred to the centre of mass of the Solar System, so that the Earth's motion does not shift the times. {#glossary-barycentric}
- **heliocentric** — referred to the centre of the Sun, an older approximation of barycentric. {#glossary-heliocentric}
- **BJD** — the barycentric Julian date, the time scale of timings (BJD_TDB). {#glossary-bjd}
- **HJD** — the heliocentric Julian date. {#glossary-hjd}
- **period** — the time after which a regular change repeats. {#glossary-period}
- **phase** — the position within the period, from 0 to 1. {#glossary-phase}
- **frequency** — the number of cycles per day, the inverse of the period. {#glossary-frequency}
- **amplitude** — the size of a variation, from its mean to its peak. {#glossary-amplitude}
- **periodogram** — the strength of a periodic signal against trial periods or frequencies. {#glossary-periodogram}
- **false-alarm probability** — the chance that noise alone makes a peak as high as the one found. {#glossary-false-alarm-probability}
- **prewhitening** — removing a found frequency from the data to search for the next. {#glossary-prewhitening}
- **time of minimum** — the moment of the lowest brightness of an eclipse. {#glossary-time-of-minimum}
- **primary minimum** — the deeper eclipse of an eclipsing binary. {#glossary-primary-minimum}
- **secondary minimum** — the shallower eclipse, half a period from the primary in a circular orbit. {#glossary-secondary-minimum}
- **ephemeris** — the formula that predicts the times of minima or transits: a reference time and a period. {#glossary-ephemeris}
- **O−C** — observed minus calculated: the difference between a measured time and the ephemeris' prediction. {#glossary-o-c}
- **third body** — an unseen companion whose orbit moves the binary back and forth, so that its eclipses come early and late. {#glossary-third-body}
- **apsidal motion** — the slow turning of an eccentric orbit, which moves the secondary minimum against the primary. {#glossary-apsidal-motion}
- **eclipse** — one star of a binary passing in front of the other. {#glossary-eclipse}
- **transit** — a planet passing in front of its star. {#glossary-transit}
- **mid-transit** — the middle time of a transit. {#glossary-mid-transit}
- **occultation** — the planet passing behind its star. {#glossary-occultation}
- **depth** — how much light is lost at the deepest point of an eclipse or transit. {#glossary-depth}
- **duration** — the time from the start to the end of an eclipse or transit. {#glossary-duration}
- **limb darkening** — the star's disc being darker at its edge, which rounds the bottom of a transit. {#glossary-limb-darkening}

## Spectroscopy {#glossary-spectroscopy}
- **spectrum** — the light of an object spread out by wavelength. {#glossary-spectrum}
- **wavelength** — the colour of light given as a length, in ångströms or nanometres. {#glossary-wavelength}
- **dispersion** — the wavelength range that one pixel of the spectrum covers. {#glossary-dispersion}
- **resolving power** — R = λ/Δλ, the finest detail in wavelength a spectrograph separates. {#glossary-resolving-power}
- **slit** — the narrow opening that lets the light of one object into the spectrograph. {#glossary-slit}
- **long slit** — a spectrograph with a long slit, giving one spectrum along the slit. {#glossary-long-slit}
- **echelle** — a spectrograph that splits the spectrum into many orders stacked on the chip, at high resolving power. {#glossary-echelle}
- **arc lamp** — a lamp of a known gas whose lines calibrate the wavelengths. {#glossary-arc-lamp}
- **arc line** — one emission line of the arc lamp. {#glossary-arc-line}
- **line list** — the table of the arc lamp's line wavelengths. {#glossary-line-list}
- **wavelength solution** — the formula that turns a pixel position into a wavelength. {#glossary-wavelength-solution}
- **continuum** — the smooth part of a spectrum under the lines. {#glossary-continuum}
- **emission** — light added at a line above the continuum. {#glossary-emission}
- **equivalent width** — the strength of a line: the width of a continuum strip with the same area. {#glossary-equivalent-width}
- **telluric** — made by the Earth's air: the absorption lines of water and oxygen in a spectrum. {#glossary-telluric}
- **radial velocity** — the speed of an object towards or away from us, measured from the Doppler shift of its lines. {#glossary-radial-velocity}
- **cross-correlation** — measuring a shift by sliding a template along a spectrum and finding the best match. {#glossary-cross-correlation}
- **double-lined** — a binary whose spectrum shows the lines of both stars. {#glossary-double-lined}
- **spectral type** — the class of a star by its spectrum (O B A F G K M), following its temperature. {#glossary-spectral-type}
- **luminosity class** — the class of a star by its size and brightness (I supergiants to V dwarfs). {#glossary-luminosity-class}
- **cube** — a data cube: an image with a spectrum in each pixel. {#glossary-cube}
- **spaxel** — one spatial pixel of a data cube. {#glossary-spaxel}

## Fitting and orbits {#glossary-fitting-orbits}
- **least squares** — fitting a model by making the sum of the squared, weighted residuals smallest. {#glossary-least-squares}
- **residuals** — the data minus the fitted model. {#glossary-residuals}
- **uncertainty** — the error of a value: the range it is likely to lie in. {#glossary-uncertainty}
- **standard deviation** — the spread of values around their mean. {#glossary-standard-deviation}
- **rms** — the root mean square, here of the residuals. {#glossary-rms}
- **weight** — how much a point counts in a fit, usually one over its error squared. {#glossary-weight}
- **outlier** — a point far from the others or from the model. {#glossary-outlier}
- **clipping** — leaving out points more than a set number of standard deviations from the mean, repeated until none is left. {#glossary-clipping}
- **MCMC** — Markov chain Monte Carlo: drawing many parameter sets in proportion to their probability, to give each parameter's uncertainty. {#glossary-mcmc}
- **Markov chain** — a sequence of draws in which each depends only on the one before. {#glossary-markov-chain}
- **prior** — what is assumed about a parameter before the data. {#glossary-prior}
- **posterior** — the probability of the parameters given the data and the prior. {#glossary-posterior}
- **orbit** — the path of one body around another. {#glossary-orbit}
- **inclination** — the tilt of an orbit to the sky (90° seen edge-on). {#glossary-inclination}
- **eccentricity** — how far an orbit is from a circle (0 a circle). {#glossary-eccentricity}
- **semi-major axis** — half the long axis of an elliptical orbit. {#glossary-semi-major-axis}
