"""The icons of the area windows' own menu items (plans/interface.md UI-2.3): one kind of ui/kit/icons.py per item
that has none yet, in menu order (the menu bar from left to right, a submenu where it stands). Checkable toggles have
none: the icon would take the place of their check mark. A new menu item needs its kind here (strict: a test opens
every area window)."""

from PySide6.QtWidgets import QWidgetAction

KINDS = {
    "photometry": (
        "export", "export", "export", "export", "export",  # File → Export
        "bad_frames", "undo",  # Frames
        "comparisons", "add_target", "check_stars", "save", "open", "clear",  # Stars
        "standard", "polarimetry",  # Measure
        "detrend", "undo", "detrend", "leave_out", "comparisons", "save", "open", "fit_model", "period_search",
    ),
    "calibrate": ("open_folder", "open_folder", "remove", "clear", "camera_measure", "edit_headers"),
    "timeseries": ("leave_out", "bin", "converter", "undo", "open", "send", "send"),
    "oc": ("download",),
    "exoplanets": ("export", "export"),
    "spectroscopy": (
        "save", "export",  # File → Export
        "long_slit", "echelle", "echelle", "cube", "show_image", "save",  # Reduce
        "open", "open", "fit_model", "fit_model", "fit_model", "undo",  # Lines
        "open", "normalise", "normalise", "gaussian", "resample", "stack", "response", "compute", "telluric", "open",
        "compute",  # Spectrum
        "measure_line", "measure_line", "measure_line", "parameters", "classify",  # Measure
        "velocity", "disentangle", "fit_model", "open",  # Velocity
    ),
    "orbits": ("open", "export", "export", "export", "open"),
    "plan": ("remove", "open", "save", "open", "plan_night", "alerts"),
    "observe": (
        "settings", "server", "polar_align", "cool", "power_off", "filter_wheel", "focuser", "sky_flats",
        "panel_flats", "add_step", "remove", "start", "clear",
    ),
    "automation": ("remove", "move_up", "move_down"),
    "astrometry": ("solve", "measure", "export"),
    "image": (
        "save", "export", "converter", "export", "close", "close",  # File
        "edit_headers", "remove", "copy",  # Edit: header keywords
        "statistics", "find_stars", "contours", "sky_brightness", "standard",  # Analyse
        "minor_planets", "colour", "split_channels", "stack", "stack",  # Astrometry, Colour, Stack
    ),
}  # fmt: skip


def _items(menu):
    for act in menu.actions():
        if act.menu():
            yield from _items(act.menu())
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
    kinds = KINDS.get(win.key, ())
    # a menu whose items differ from the list (a mode, a plugin) gets no icons rather than wrong ones or a crash;
    # test_one_icon_set_and_icon_toolbars fails on it
    win.set_icons({**shared, **(dict(zip(bare, kinds, strict=True)) if bare and len(bare) == len(kinds) else {})})
