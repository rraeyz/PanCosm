"""The observer's profile: site, camera and the observer's codes, entered once and used by every window
(plans/architecture.md ARC-16). Kept in the settings under "profile"; the older separate settings ("site" of the
Plan page, "mpc" of the asteroid report) move into it the first time it is read.

    site = profiles.section(settings, "site")              # {"name", "lat", "lon", "height"}
    profiles.update(settings, "observer", aavso_code="XYZ")

Several profiles (another site, another camera): the active one stays under "profile", so every reader above is
unchanged; the others wait under "profiles" by name until switch() brings one in.

    profiles.names(settings)            ["Default", "Remote site"]
    profiles.switch(settings, "Remote site")
    profiles.save_as(settings, "Travel")   a copy of the active profile under a new name, made active
"""

DEFAULTS = {
    # east-positive longitude, metres; time_zone: IANA name, "" = not given; horizon: lowest altitude observed, °;
    # seeing: typical value, ″ (both None until given; Planning reads time_zone and horizon, not seeing);
    # scintillation_c_y: the site's C_Y of Osborn et al. 2015 (None: aperture.SCINT_C_Y, their median)
    "site": {
        "name": "",
        "lat": 39.9,
        "lon": 32.8,
        "height": 900.0,
        "time_zone": "",
        "horizon": None,
        "seeing": None,
        "scintillation_c_y": None,
    },  # fmt: skip
    # e-/ADU, e-, e-/s, ADU (where the response stops being linear), ADU
    # pixel_size: µm (binned, as XPIXSZ gives it); sensor: "unknown", "CCD" or "CMOS", as the user sets it (CAL-3:
    # CMOS darks are not scaled to other exposures by default)
    "camera": {
        "gain": 0.0,
        "read_noise": 0.0,
        "dark_current": 0.0,
        "linearity": 0.0,
        "saturation": 0.0,
        "pixel_size": 0.0,
        "sensor": "unknown",
    },  # fmt: skip
    "optics": {"aperture": 0.0, "focal_length": 0.0},  # mm; with a reducer: the focal length with it
    # names: a header's filter name -> its AAVSO band, where the guess below is wrong; zero_points: the same name ->
    # magnitude zero point; focus_offsets: the same name -> focuser steps from the reference filter;
    # transformations: filter set ("BV") -> dated coefficients, see profile_coefficients
    "filters": {"names": {}, "zero_points": {}, "focus_offsets": {}, "transformations": {}},
    # kind: "long-slit", "echelle", ...; dispersion_axis: "x" or "y"; slit_width ″; grating lines/mm; lamps: text
    "spectrograph": {
        "kind": "",
        "dispersion_axis": "x",
        "slit_width": 0.0,
        "grating": 0.0,
        "resolving_power": 0.0,
        "lamps": "",
    },  # fmt: skip
    "observer": {"name": "", "aavso_code": "", "mpc_code": "", "observers": "", "catalog": "Gaia3"},
}


def _profile(settings):
    profile = settings.get("profile")
    if profile is None:  # first read: the older settings move in
        profile = {"name": "Default"}
        if settings.get("site"):
            profile["site"] = dict(settings.get("site"))
        mpc = settings.get("mpc") or {}
        observer = {k: mpc[k] for k in ("observers", "catalog") if k in mpc}
        if mpc.get("code"):
            observer["mpc_code"] = mpc["code"]
        if observer:
            profile["observer"] = observer
        settings.set("profile", profile)
    return profile


def active(settings):
    return _profile(settings).get("name") or "Default"


def names(settings):
    """The active profile's name first, then the others in order."""
    return [active(settings), *sorted(n for n in (settings.get("profiles") or {}) if n != active(settings))]


def switch(settings, name):
    """Make the named profile the active one (a new, empty one when there is none of that name); the one active
    until now is kept under its name."""
    current = _profile(settings)
    stored = dict(settings.get("profiles") or {})
    stored[active(settings)] = current
    chosen = dict(stored.pop(name, None) or {}) | {"name": name}
    settings.set("profiles", stored)
    settings.set("profile", chosen)
    settings.set("site", section(settings, "site"))  # shortcut of update(): windows that read "site" follow


def save_as(settings, name):
    """The active profile copied under a new name, which becomes the active one."""
    if name in names(settings):
        raise ValueError(f"a profile named {name} exists already")
    copy = {k: dict(v) if isinstance(v, dict) else v for k, v in _profile(settings).items()}
    stored = dict(settings.get("profiles") or {})
    stored[active(settings)] = _profile(settings)
    settings.set("profiles", stored)
    settings.set("profile", copy | {"name": name})


def remove(settings, name):
    """Forget a profile that is not the active one."""
    if name == active(settings):
        raise ValueError("the active profile cannot be removed: switch to another first")
    stored = dict(settings.get("profiles") or {})
    stored.pop(name, None)
    settings.set("profiles", stored)


FILE_VERSION = 1


def export_profile(settings, path):
    """The active profile written as a JSON file another computer can import."""
    import json
    from pathlib import Path

    doc = {"astrowb_profile": FILE_VERSION} | {k: v for k, v in _profile(settings).items()}
    Path(path).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")


def import_profile(settings, path, name=None):
    """A profile file read into the stored profiles under `name` (default: the file's own); it is not made active.
    Sections and fields this version does not know are dropped. Returns the name."""
    import json
    from pathlib import Path

    from .errors import AppError

    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = None
    if not isinstance(doc, dict) or "astrowb_profile" not in doc:
        raise AppError("{file} is not a profile file", file=Path(path).name)
    if int(doc["astrowb_profile"]) > FILE_VERSION:
        raise AppError("{file} was saved by a newer version of the application", file=Path(path).name)
    name = (name or doc.get("name") or Path(path).stem).strip()
    if name in names(settings):
        raise AppError("a profile named {name} exists already", name=name)
    chosen = {"name": name}
    for part, fields in DEFAULTS.items():
        if isinstance(doc.get(part), dict):
            chosen[part] = {k: v for k, v in doc[part].items() if k in fields}
    settings.set("profiles", {**(settings.get("profiles") or {}), name: chosen})
    return name


def has(settings, part):
    """Whether the user has filled in this section (the defaults alone do not count)."""
    return bool(_profile(settings).get(part))


def section(settings, part):
    """One section of the profile with every field (defaults filled in)."""
    return {**DEFAULTS[part], **_profile(settings).get(part, {})}


def zone_offset(name, jd):
    """Hours from UTC of the IANA zone `name` at Julian date `jd`; None when no zone is given or the name is unknown."""
    from datetime import UTC, datetime
    from zoneinfo import ZoneInfo

    try:
        when = datetime.fromtimestamp((jd - 2440587.5) * 86400, UTC).astimezone(ZoneInfo(name))
    except (
        ValueError,
        OSError,
        KeyError,
        ImportError,
    ):  # "" / bad name / missing tz data: ZoneInfoNotFoundError is a KeyError
        return None
    return when.utcoffset().total_seconds() / 3600


def update(settings, part, /, **values):
    """Change fields of one section and save; unknown fields are refused (a typo would be kept silently)."""
    unknown = set(values) - set(DEFAULTS[part])
    if unknown:
        raise KeyError(f"no field {', '.join(sorted(unknown))} in the {part} profile")
    profile = dict(_profile(settings))
    profile[part] = {**profile.get(part, {}), **values}
    settings.set("profile", profile)
    if part == "site":  # shortcut: windows not moved yet read "site"; drop it when they all read the profile
        settings.set("site", section(settings, "site"))


def from_header(header):
    """{part: {field: value}} of what a FITS header says about the site, camera and observer (ARC-16 item 2: "Fill
    from a FITS header"); a field the header does not give is left out, so it never overwrites with a guess."""
    from ..hdr import get
    from ..timing import location

    out = {}
    where = location(header)
    if where is not None:
        site = {"lat": round(float(where.lat.deg), 5), "lon": round(float(where.lon.deg), 5),
                "height": round(float(where.height.value), 1)}  # fmt: skip
        name = str(header.get("SITENAME") or header.get("OBSERVAT") or "").strip()
        out["site"] = {**site, **({"name": name} if name else {})}
    camera = {
        "gain": get(header, "EGAIN", "GAIN"),
        "read_noise": get(header, "RDNOISE", "READNOIS", "RDNOIS"),
        "dark_current": get(header, "DARKCUR"),
        "saturation": get(header, "SATURATE", "DATAMAX"),
        "linearity": get(header, "MAXLIN"),
        "pixel_size": get(header, "XPIXSZ", "PIXSIZE1"),
    }
    camera = {k: float(v) for k, v in camera.items() if v is not None and v > 0}
    if camera:
        out["camera"] = camera
    optics = {"aperture": get(header, "APTDIA"), "focal_length": get(header, "FOCALLEN")}
    optics = {k: float(v) for k, v in optics.items() if v is not None and v > 0}
    if optics:
        out["optics"] = optics
    observer = str(header.get("OBSERVER") or "").strip()
    if observer:
        out["observer"] = {"name": observer}
    return out


def pixel_scale(settings):
    """Arcseconds per pixel from the camera's pixel size and the optics' focal length; None until both are given."""
    pixel, focal = section(settings, "camera")["pixel_size"], section(settings, "optics")["focal_length"]
    return 206.264806 * pixel / focal if pixel > 0 and focal > 0 else None


AAVSO_BANDS = ("V", "B", "R", "I", "CV", "CR", "TG", "TB", "TR", "SG", "SR", "SI", "U")
_GUESS = {  # what capture programs write, upper-cased, -> AAVSO's band (only names that cannot mean another band)
    **{k: "CV" for k in ("CLEAR", "C", "L", "LUM", "LUMINANCE", "NONE", "OPEN", "NO FILTER", "UNFILTERED")},
    **{k: "V" for k in ("JOHNSON V", "BESSELL V", "V-BAND", "JV", "V JOHNSON")},
    **{k: "B" for k in ("JOHNSON B", "BESSELL B", "B-BAND", "JB", "B JOHNSON")},
    **{k: "R" for k in ("COUSINS R", "BESSELL R", "RC", "R-BAND")},
    **{k: "I" for k in ("COUSINS I", "BESSELL I", "IC", "I-BAND")},
    **{k: "SG" for k in ("SDSS G", "G'", "SLOAN G", "GP")},
    **{k: "SR" for k in ("SDSS R", "R'", "SLOAN R", "RP")},
    **{k: "SI" for k in ("SDSS I", "I'", "SLOAN I", "IP")},
    **{k: "TG" for k in ("GREEN", "TRI-COLOUR GREEN", "TRICOLOR GREEN")},
    **{k: "TB" for k in ("BLUE",)},
    **{k: "TR" for k in ("RED",)},
}


def aavso_band(settings, name):
    """The AAVSO band of a filter as a header names it ("Johnson V" -> "V", "Luminance" -> "CV"), the profile's
    own table first; None when it cannot be told (the user chooses)."""
    text = str(name or "").strip()
    own = section(settings, "filters")["names"].get(text)
    if own:
        return own
    upper = text.upper()
    return upper if upper in AAVSO_BANDS else _GUESS.get(upper)


def scale_differs(settings, header, tolerance=0.05):
    """(profile's ″/px, the solution's ″/px) when a plate solution in header disagrees with the profile's pixel
    scale by more than tolerance (a wrong focal length or pixel size, a reducer forgotten); None otherwise."""
    from astropy.wcs import WCS
    from astropy.wcs.utils import proj_plane_pixel_scales

    mine = pixel_scale(settings)
    try:
        wcs = WCS(header)
    except Exception:  # noqa: BLE001 (any header astropy cannot read as a WCS: nothing to compare)
        return None
    if mine is None or not wcs.has_celestial:
        return None
    solved = float(proj_plane_pixel_scales(wcs.celestial).mean() * 3600)
    return (mine, solved) if abs(solved / mine - 1) > tolerance else None
