"""The icons of the area windows' own menu items (plans/interface.md UI-2.3): one kind of ui/kit/icons.py per item
that has none yet, in menu order (the menu bar from left to right, a submenu where it stands). Checkable toggles have
none: the icon would take the place of their check mark. A new menu item needs its kind here (strict: a test opens
every area window and compares each item's English text, so a moved item fails too)."""

from PySide6.QtWidgets import QApplication, QMenu, QWidgetAction

KINDS = {  # (the item's English text, its kind): the text is the test's check that the order still holds
    "photometry": (
        ("Export AAVSO report…", "export"),
        ("Export for ETD / VarAstro (text)…", "export"),
        ("Light-curve file, nothing left out (.lc.ecsv)…", "export"),
        ("Save all into a folder…", "export"),
        ("Recipe for the command line (.json)…", "export"),
        ("Leave out the bad frames", "bad_frames"),
        ("Restore deleted points", "undo"),
        ("Find the best comparison set", "comparisons"),
        ("Make the chosen variable star the target", "add_target"),
        ("Mark check stars", "check_stars"),
        ("Save the star list…", "save"),
        ("Open a star list…", "open"),
        ("Clear stars", "clear"),
        ("Standard magnitudes", "standard"),
        ("Polarimetry (dual beam)", "polarimetry"),
        ("Detrend", "detrend"),
        ("Undo detrending", "undo"),
        ("Choose the detrending (BIC)", "detrend"),
        ("Leave out outliers", "leave_out"),
        ("Leave each comparison star out", "comparisons"),
        ("Save the plot set-up…", "save"),
        ("Open a plot set-up…", "open"),
        ("Fit an eclipse or transit model →", "fit_model"),
        ("Period search →", "period_search"),
    ),
    "calibrate": (
        ("Calibration frames folder…", "open_folder"),
        ("Add folder…", "open_folder"),
        ("Remove from the list", "remove"),
        ("Clear", "clear"),
        ("Measure the camera…", "camera_measure"),
        ("Edit the headers of many files…", "edit_headers"),
    ),
    "timeseries": (
        ("Remove outliers (σ)", "leave_out"),
        ("Bin in time (min)", "bin"),
        ("Flux ↔ magnitude", "converter"),
        ("Undo edits", "undo"),
        ("Choose frames…", "open"),
        ("Send maxima to the O-C diagram", "send"),
        ("Send this star to Period search", "send"),
    ),
    "oc": (("From databases…", "download"),),
    "exoplanets": (
        ("ExoClock file…", "export"),
        ("ETD file…", "export"),
    ),
    "spectroscopy": (
        ("Save the spectrum as…", "save"),
        ("Export for BeSS / ARAS…", "export"),
        ("Extract the long-slit spectrum", "long_slit"),
        ("Find the échelle orders on the flat", "echelle"),
        ("Extract the échelle orders", "echelle"),
        ("Load cube", "cube"),
        ("Show image", "show_image"),
        ("Save the cube region's spectrum…", "save"),
        ("Lines from a reference arc / IRAF database…", "open"),
        ("Lines from an IRAF ecidentify database…", "open"),
        ("Fit the wavelengths (long slit)", "fit_model"),
        ("Fit the wavelengths, merge the orders (échelle)", "fit_model"),
        ("Refit without the left-out lines", "fit_model"),
        ("Use all lines again", "undo"),
        ("Open spectrum…", "open"),
        ("Normalise (automatic)", "normalise"),
        ("Normalise through points", "normalise"),
        ("Smooth", "gaussian"),
        ("Resample (Å step)", "resample"),
        ("Combine exposures…", "stack"),
        ("Instrument response…", "response"),
        ("Divide by response", "compute"),
        ("Telluric correction", "telluric"),
        ("Spectrum B…", "open"),
        ("Arithmetic with spectrum B", "compute"),
        ("Measure a line", "measure_line"),
        ("V/R", "measure_line"),
        ("Measure in several spectra…", "measure_line"),
        ("Find Teff, log g, [Fe/H], v sin i", "parameters"),
        ("Spectral type of the first spectrum (and a template)", "classify"),
        ("Measure radial velocities", "velocity"),
        ("Separate the two stars' spectra (disentangling)", "disentangle"),
        ("Fit orbit", "fit_model"),
        ("Open a velocity table…", "open"),
    ),
    "orbits": (
        ("Compare with a model curve…", "open"),
        ("Fit and export for PHOEBE…", "export"),
        ("Fit and export for WD…", "export"),
        ("Fit and export for ExoClock / ETD…", "export"),
        ("Load measures…", "open"),
    ),
    "plan": (
        ("Remove selected", "remove"),
        ("Import targets from CSV…", "open"),
        ("Save the list…", "save"),
        ("Open a saved list…", "open"),
        ("What can I observe tonight?…", "plan_night"),
        ("Gaia alerts tonight…", "alerts"),
    ),
    "observe": (
        ("Set up observatory…", "settings"),
        ("Start observatory on this computer…", "server"),
        ("Polar alignment", "polar_align"),
        ("Cool the camera", "cool"),
        ("Cooler off", "power_off"),
        ("Change the filter", "filter_wheel"),
        ("Move the focuser", "focuser"),
        ("Sky flats", "sky_flats"),
        ("Panel flats", "panel_flats"),
        ("Add exposure row", "add_step"),
        ("Remove row", "remove"),
        ("Resume", "start"),
        ("Clear the night plan", "clear"),
    ),
    "automation": (
        ("Remove the step", "remove"),
        ("Move the step up", "move_up"),
        ("Move the step down", "move_down"),
    ),
    "astrometry": (
        ("Solve the frames", "solve"),
        ("Measure positions", "measure"),
        ("Write MPC report (ADES)…", "export"),
    ),
    "image": (
        ("Save a copy with these header changes…", "save"),
        ("Save picture (PNG / JPEG / TIFF)…", "export"),
        ("Convert many images (PNG / JPEG / TIFF)…", "converter"),
        ("Export data (CSV)…", "export"),
        ("Close image", "close"),
        ("Close all images", "close"),
        ("Add or change keyword…", "edit_headers"),
        ("Delete keyword", "remove"),
        ("Copy the header", "copy"),
        ("Whole image", "statistics"),
        ("Find stars", "find_stars"),
        ("Isophotes and surface brightness…", "contours"),
        ("Sky brightness…", "sky_brightness"),
        ("Photometric coefficients (extinction, transformation)…", "standard"),
        ("Asteroid and comet astrometry…", "minor_planets"),
        ("Colour image from three filters…", "colour"),
        ("Split into colour channels (R, G, B)", "split_channels"),
        ("Stack the open images…", "stack"),
        ("Drizzle the open images…", "stack"),
    ),
}


def _items(menu, subs=None):
    # submenus found among the widgets, not by QAction.menu(): with PySide6 6.8 (the ARM Linux build) a menu reached
    # through QAction.menu() is deleted once Python collects garbage (see kit/widgets.bar_menu)
    if subs is None:
        subs = {m.menuAction(): m for m in QApplication.allWidgets() if isinstance(m, QMenu)}
    for act in menu.actions():
        if act in subs:
            yield from _items(subs[act], subs)
        else:
            yield act


def give(win, main, shared=None):
    """Icons for the window's menu items that have none (nor one waiting in the main window's list, nor one of
    `shared`, {action: kind}, which get theirs too); nothing while none is bare (the Images window's menus arrive
    from the main window after its frame is built)."""
    shared = shared or {}
    waiting = {act for act, _ in main._glyphs}
    bare = [
        act
        for act in dict.fromkeys(_items(win.menuBar()))
        if not (act.isSeparator() or act.isCheckable() or isinstance(act, QWidgetAction) or not act.icon().isNull())
        and act not in waiting
        and act not in shared
    ]
    kinds = [kind for _text, kind in KINDS.get(win.key, ())]
    if bare:  # what got the list's icons, in order: the English test compares it with the list's texts
        win.menu_icon_items = [a.text().replace("&", "") for a in bare]
    # a menu whose items differ from the list (a mode, a plugin) gets no icons rather than wrong ones or a crash;
    # test_one_icon_set_and_icon_toolbars fails on it
    win.set_icons({**shared, **(dict(zip(bare, kinds, strict=True)) if bare and len(bare) == len(kinds) else {})})
