"""Settings in one place (plans/interface.md UI-13): one window (Ctrl+,) with categories and a search field. Every
setting is one row with a line of description; changes apply at once. The window drives the main window's own
settings actions and methods, so the menus and this window always agree.

    SettingsWindow(main).show()        # main: the MainWindow
"""

from PySide6.QtCore import QT_TRANSLATE_NOOP, QCoreApplication
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core import profiles
from .i18n import LANGUAGES
from .kit.dialogs import Dialog
from .kit.fields import ChoiceField, NumberField, Toggle
from .kit.forms import FormRow

translate = QCoreApplication.translate


# profile fields: (part, field) -> (label, description, kind, unit); kinds: "text" or (min, max, decimals)
PROFILE_FIELDS = {
    ("site", "name"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Site name"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Shown in the start window's Tonight line"),
        "text",
        "",
    ),
    ("site", "lat"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Latitude"),
        QT_TRANSLATE_NOOP("SettingsWindow", "North positive"),
        (-90, 90, 4),
        "°",
    ),
    ("site", "lon"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Longitude"),
        QT_TRANSLATE_NOOP("SettingsWindow", "East positive"),
        (-180, 360, 4),
        "°",
    ),
    ("site", "height"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Height"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Above sea level"),
        (-500, 9000, 0),
        "m",
    ),
    ("site", "time_zone"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Time zone"),
        QT_TRANSLATE_NOOP("SettingsWindow", "IANA name, e.g. Europe/Istanbul; empty: not given"),
        "text",
        "",
    ),
    ("site", "horizon"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Horizon"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Lowest altitude you can observe at; 0: not given"),
        (0, 90, 1),
        "°",
    ),
    ("site", "seeing"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Seeing"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Typical value; 0: not given"),
        (0, 20, 1),
        "″",
    ),
    ("site", "scintillation_c_y"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Scintillation coefficient"),
        QT_TRANSLATE_NOOP("SettingsWindow", "The site's C_Y of Osborn et al. 2015; 0: their median, 1.5"),
        (0, 10, 2),
        "",
    ),
    ("camera", "gain"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Gain"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Electrons per ADU"),
        (0, 1000, 3),
        "e⁻/ADU",
    ),
    ("camera", "read_noise"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Read noise"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Noise of one read-out"),
        (0, 1000, 2),
        "e⁻",
    ),
    ("camera", "dark_current"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Dark current"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Electrons per second per pixel"),
        (0, 1000, 4),
        "e⁻/s",
    ),
    ("camera", "linearity"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Linear up to"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Where the response stops being linear (0: unknown)"),
        (0, 1e6, 0),
        "ADU",
    ),
    ("camera", "saturation"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Saturation"),
        QT_TRANSLATE_NOOP("SettingsWindow", "The largest value a pixel holds (0: unknown)"),
        (0, 1e6, 0),
        "ADU",
    ),
    ("camera", "pixel_size"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Pixel size"),
        QT_TRANSLATE_NOOP("SettingsWindow", "With binning, as XPIXSZ in the header (0: unknown)"),
        (0, 100, 2),
        "µm",
    ),
    ("camera", "sensor"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Sensor"),
        QT_TRANSLATE_NOOP("SettingsWindow", "CMOS: darks of another exposure are not scaled (amplifier glow)"),
        (QT_TRANSLATE_NOOP("SettingsWindow", "unknown"), "CCD", "CMOS"),  # a choice: the values, also the labels
        "",
    ),
    ("optics", "aperture"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Aperture"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Diameter of the telescope (0: unknown)"),
        (0, 20000, 0),
        "mm",
    ),
    ("optics", "focal_length"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Focal length"),
        QT_TRANSLATE_NOOP("SettingsWindow", "With a reducer or Barlow if one is used (0: unknown)"),
        (0, 100000, 0),
        "mm",
    ),
    ("spectrograph", "kind"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Spectrograph"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Kind, e.g. long-slit, echelle, slitless"),
        "text",
        "",
    ),
    ("spectrograph", "slit_width"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Slit width"),
        QT_TRANSLATE_NOOP("SettingsWindow", "On the sky (0: unknown)"),
        (0, 100, 2),
        "″",
    ),
    ("spectrograph", "grating"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Grating"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Lines per millimetre (0: unknown)"),
        (0, 10000, 0),
        "l/mm",
    ),
    ("spectrograph", "resolving_power"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Resolving power"),
        QT_TRANSLATE_NOOP("SettingsWindow", "λ / Δλ (0: unknown)"),
        (0, 1000000, 0),
        "",
    ),
    ("observer", "name"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "Observer"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Your name, in reports and FITS headers"),
        "text",
        "",
    ),
    ("observer", "aavso_code"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "AAVSO code"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Your observer code for AAVSO reports"),
        "text",
        "",
    ),
    ("observer", "mpc_code"): (
        QT_TRANSLATE_NOOP("SettingsWindow", "MPC code"),
        QT_TRANSLATE_NOOP("SettingsWindow", "Your observatory code for minor-planet reports"),
        "text",
        "",
    ),
}


def _tr(text):
    """A text marked with QT_TRANSLATE_NOOP where it is written (PROFILE_FIELDS), translated here."""
    return translate("SettingsWindow", text)


# keys of the settings file that are not choices of the user (state, memory of windows, older names)
INTERNAL = (
    "recent_projects", "recent.", "area.", "dialog.", "split.", "ui.tour_done", "ui.hints_seen",
    "ui.first_run_done", "site", "mpc", "observatory", "spectroscopy.profiles", "exposure_calculator",
    "plan.utc_offset", "plan.horizon", "profiles", "photometry.catalogue_source",
)  # fmt: skip
SHOWN = (
    "shortcuts", "ui.language", "ui.theme", "ui.font_pt", "ui.mode", "ui.toolbar_text", "ui.notify", "ui.hints",
    "profile", "compute.device", "observatory.download_dir", "services.offline", "time.auto_refresh",
    "camera.clock_utc_offset", "areas.show_experimental", "calibration.write_planes",
    "calibration.master_combine", "calibration.library_folder", "calibration.add_to_library",
    "calibration.name_pattern", "calibration.data_type",
)  # fmt: skip


class SettingsWindow(Dialog):
    def __init__(self, main):
        super().__init__(self.tr("Settings"), main, main.settings, "settings")
        self.main, self.settings = main, main.settings
        self.rows = []  # (category index, FormRow, words searched)
        self.search = QLineEdit(self)
        self.search.setPlaceholderText(self.tr("Find a setting"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        self.categories = QListWidget(self)
        self.categories.setMaximumWidth(180)
        self.pages = QStackedWidget(self)
        self.categories.currentRowChanged.connect(self.pages.setCurrentIndex)
        body = QHBoxLayout()
        body.addWidget(self.categories)
        body.addWidget(self.pages, 1)
        self.body.addWidget(self.search)
        self.body.addLayout(body, 1)
        self._general()
        self._profiles()
        self._processing()
        self._files()
        self._automatic()
        self._time()
        self._online()
        self._shortcuts()
        self._data()
        self._plugins()
        self._advanced()
        self.categories.setCurrentRow(0)
        if self.width() < 400:
            self.resize(760, 560)

    # --- building ---------------------------------------------------------------------------------------------
    def _category(self, title):
        page = QWidget(self)
        lay = QVBoxLayout(page)
        lay.addStretch(1)
        scroll = QScrollArea(self)  # a long page scrolls: the window could not be made shorter than Profiles
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(page)
        self.pages.addWidget(scroll)
        self.categories.addItem(title)
        return self.pages.count() - 1

    def _row(self, category, label, control, description, unit=None, default=None):
        """default: the program's own value; the row then shows a dot while the setting differs, a click resets."""
        page = self.pages.widget(category).widget()
        row = FormRow(label, control, unit=unit, help=description, reset=default is not None, default=default)
        note = QLabel(description, page)
        note.setProperty("muted", True)
        note.setWordWrap(True)
        lay = page.layout()
        lay.insertWidget(lay.count() - 1, row)
        lay.insertWidget(lay.count() - 1, note)
        self.rows.append((category, row, note, f"{label} {description}".casefold()))
        return control

    def _mirror(self, action):
        """A Toggle that is the menu action's check box (both ways)."""
        toggle = Toggle("", action.isChecked(), self)
        toggle.toggled.connect(lambda _on: action.setChecked(toggle.isChecked()))  # the state now (area_menus._mirror)
        action.toggled.connect(lambda _on: toggle.setChecked(action.isChecked()))
        return toggle

    def _general(self):
        c = self._category(self.tr("General"))
        main = self.main
        lang = ChoiceField(list(LANGUAGES.items()), self.settings.get("ui.language", "en"), self)
        lang.currentIndexChanged.connect(lambda _i: main.set_language(lang.value()))
        self._row(c, self.tr("Language"), lang, self.tr("The language of the program (after a restart)"))
        look = ChoiceField(
            [("dark", self.tr("Dark")), ("light", self.tr("Light"))], self.settings.get("ui.theme", "dark")
        )
        look.currentIndexChanged.connect(lambda _i: main.set_theme(look.value()))
        self._row(c, self.tr("Look"), look, self.tr("Dark or light windows"), default="dark")
        from . import theme

        size = NumberField(theme.font_size(self.settings), theme.FONT_MIN, theme.FONT_MAX, 1, 0, parent=self)
        size.valueChanged.connect(lambda v: main._change_font(int(v) - theme.font_size(self.settings)))
        self._row(c, self.tr("Text size"), size, self.tr("The size of the text in every window"), "pt", theme.FONT_PT)
        names = Toggle("", bool(self.settings.get("ui.toolbar_text", False)), self)
        names.toggled.connect(self._toolbar_text)
        self._row(c, self.tr("Toolbar text"), names, self.tr("The names beside the toolbar's icons"), default=False)
        tell = Toggle("", bool(self.settings.get("ui.notify", True)), self)
        tell.toggled.connect(lambda _on: self.settings.set("ui.notify", tell.isChecked()))
        note = self.tr("A desktop notification when work longer than a minute ends while the program is not in front")
        self._row(c, self.tr("Notifications"), tell, note, default=True)
        hints = Toggle("", bool(self.settings.get("ui.hints", True)), self)
        hints.toggled.connect(lambda _on: self.settings.set("ui.hints", hints.isChecked()))
        self._row(c, self.tr("Hints"), hints, self.tr("A short hint the first time a stage of a window is opened"),
                  default=True)  # fmt: skip
        more = Toggle("", bool(self.settings.get("areas.show_experimental", False)), self)
        more.toggled.connect(lambda _on: self._show_unfinished(main, more.isChecked()))
        note = self.tr(
            "Spectroscopy, Remote sensing, Astrometry, Observing and Automation are not finished and may change"
        )
        self._row(c, self.tr("Show unfinished areas (experimental)"), more, note, default=False)
        expert = self.tr("Every option open; in Basic mode the rarely changed ones are folded (nothing is removed)")
        self._row(c, self.tr("Expert mode"), self._mirror(main.expert_action), expert, default=False)

    def _show_unfinished(self, main, on):
        self.settings.set("areas.show_experimental", on)
        page = main.__dict__.get("start_page")  # built at start (main_window._Lazy)
        if page is not None:
            page.show_areas(self.settings)

    def _toolbar_text(self, on):
        from .kit.window import AreaWindow

        self.settings.set("ui.toolbar_text", on)
        for win in AreaWindow.alive():  # the open windows follow at once
            win.toolbar_text_action.setChecked(on)

    def show_profiles(self):
        self.categories.setCurrentRow(self.profiles_category)

    def _profiles(self):
        c = self.profiles_category = self._category(self.tr("Profiles"))
        from .profile_chooser import ProfileChooser

        self.chooser = ProfileChooser(self)
        self._row(c, self.tr("Profile"), self.chooser, self.tr("Each site or camera can have its own profile"))
        fill = QPushButton(self.tr("Fill from a FITS header…"), self)
        fill.clicked.connect(lambda: self.fill_from_header())
        self._row(c, "", fill, self.tr("Site, camera and observer as an image's header gives them"))
        self.profile_controls = {}
        for (part, field), (label, description, kind, unit) in PROFILE_FIELDS.items():
            value = profiles.section(self.settings, part)[field]
            if kind == "text":
                control = QLineEdit(str(value or ""), self)
                control.editingFinished.connect(
                    lambda p=part, f=field, w=control: profiles.update(self.settings, p, **{f: w.text().strip()})
                )
            elif isinstance(kind[0], str):
                control = ChoiceField([(v, _tr(v)) for v in kind], value, self)
                control.currentIndexChanged.connect(
                    lambda _i, p=part, f=field, w=control: profiles.update(self.settings, p, **{f: w.value()})
                )
            else:
                low, high, decimals = kind
                control = NumberField(float(value or 0), low, high, 1, decimals, parent=self)
                control.valueChanged.connect(lambda v, p=part, f=field: profiles.update(self.settings, p, **{f: v}))
            reset = None if kind == "text" or part == "site" else profiles.DEFAULTS[part][field]  # "unknown", 0
            self._row(c, _tr(label), control, _tr(description), unit or None, default=reset)
            self.profile_controls[(part, field)] = control
        self.scale = QLabel(self)
        self._row(c, self.tr("Pixel scale"), self.scale, self.tr("From the pixel size and the focal length"))
        for key in (("camera", "pixel_size"), ("optics", "focal_length")):
            self.profile_controls[key].valueChanged.connect(lambda _v: self._show_scale())
        self._show_scale()

    def _show_scale(self):
        scale = profiles.pixel_scale(self.settings)
        self.scale.setText(self.tr("{s:.3f} ″/px").format(s=scale) if scale else self.tr("Give both to see it"))

    def fill_from_header(self, path=None):
        """The profile's fields an image's header gives (the others stay); returns how many were filled."""
        if path is None:
            from .files import FITS_FILTER

            path, _ = QFileDialog.getOpenFileName(
                self, self.tr("An image of your telescope and camera"), "", FITS_FILTER
            )
            if not path:
                return 0
        from astropy.io import fits

        try:
            found = profiles.from_header(fits.getheader(path))
        except (OSError, ValueError) as e:  # not a FITS file, or gone
            from .messages import translate as message

            QMessageBox.warning(self, self.tr("Settings"), message(e))
            return 0
        for part, values in found.items():
            profiles.update(self.settings, part, **values)
            for field, value in values.items():
                control = self.profile_controls.get((part, field))
                if control is not None:
                    control.setText(str(value)) if isinstance(control, QLineEdit) else control.setValue(value)
        self._show_scale()
        return sum(len(v) for v in found.values())

    def _processing(self):
        c = self._category(self.tr("Processing"))
        from .. import compute

        device = ChoiceField([("auto", self.tr("Automatic (GPU when useful)")), ("cpu", self.tr("CPU only")),
                              ("gpu", self.tr("GPU"))], compute.mode(), self)  # fmt: skip
        device.currentIndexChanged.connect(lambda _i: self.main.set_compute(device.value()))
        self._row(c, self.tr("Processing device"), device, self.tr("Where the heavy computations run"), default="auto")

    def _files(self):
        from pathlib import Path

        from .kit.fields import PathField

        c = self._category(self.tr("Files"))
        home = str(Path.home() / "observations")
        folder = PathField("folder", parent=self)
        folder.set_paths([self.settings.get("observatory.download_dir", home)])
        folder.changed.connect(lambda paths: self.settings.set("observatory.download_dir", paths[0] if paths else home))
        note = self.tr("Where frames fetched from the observatory's computer are kept, one folder per night")
        self._row(c, self.tr("Download folder"), folder, note)
        planes = Toggle("", bool(self.settings.get("calibration.write_planes", True)), self)
        planes.toggled.connect(lambda _on: self.settings.set("calibration.write_planes", planes.isChecked()))
        note = self.tr(
            "Calibrated images carry a variance and a quality plane as extensions. Programs that read only the "
            "first image (AstroImageJ, the default view of DS9) see the calibrated image in extension 1; "
            "off: plain single-image FITS"
        )
        self._row(c, self.tr("Write variance and quality planes (multi-extension FITS)"), planes, note, default=True)
        self._name_pattern(c)
        self._data_type(c)
        from ..calibration.library_use import library_folder
        from ..calibration.master_method import CHOICES, DEFAULT

        current = self.settings.get("calibration.master_combine", DEFAULT)
        combine = ChoiceField([(k, k) for k in CHOICES], current if current in CHOICES else DEFAULT, self)
        combine.currentIndexChanged.connect(lambda _i: self.settings.set("calibration.master_combine", combine.value()))
        note = self.tr(
            "auto: bias avsigclip (under 10 frames) or sigclip; dark sigclip on the high side, ccdclip when gain and "
            "read noise are known; flat minmax (under 5 frames) or sigclip. as before: clipped mean about the median"
        )
        self._row(c, self.tr("Combine the masters by"), combine, note, default=DEFAULT)
        library = PathField("folder", parent=self)
        library.set_paths([library_folder(self.settings)])
        library.changed.connect(
            lambda paths: self.settings.set("calibration.library_folder", paths[0] if paths else "")
        )
        note = self.tr(
            "Where the masters of past nights are kept; a night without its own darks, bias or flats uses them"
        )
        self._row(c, self.tr("Library of masters"), library, note)
        add = Toggle("", bool(self.settings.get("calibration.add_to_library", True)), self)
        add.toggled.connect(lambda _on: self.settings.set("calibration.add_to_library", add.isChecked()))
        note = self.tr("After a calibration run the masters it made are filed in the library of masters")
        self._row(c, self.tr("Add the masters of each run to the library"), add, note, default=True)

    def _name_pattern(self, c):
        from ..calibration.naming import DEFAULT

        pattern = QLineEdit(self)
        pattern.setText(self.settings.get("calibration.name_pattern", DEFAULT) or DEFAULT)
        pattern.textChanged.connect(lambda text: self.settings.set("calibration.name_pattern", text.strip()))
        note = self.tr(
            "Tokens: {name} the original name, {object}, {filter}, {date}, {night}, {exptime}, {n} the number, "
            "{type}; / makes sub-folders, e.g. {night}/{object}/{name}_cal"
        )
        self._row(c, self.tr("Name of calibrated files"), pattern, note, default=DEFAULT)

    def _data_type(self, c):
        """CAL-14: how the calibrated lights are written; masters and planes files stay float32."""
        names = [("float32", self.tr("float32")), ("float32_rice", self.tr("float32, compressed (RICE, quantised)")),
                 ("int16", self.tr("16-bit integers (for other programs)"))]  # fmt: skip
        current = self.settings.get("calibration.data_type", "float32")
        kind = ChoiceField(names, current if current in dict(names) else "float32", self)
        kind.currentIndexChanged.connect(lambda _i: self.settings.set("calibration.data_type", kind.value()))
        note = self.tr(
            "float32: exact. Compressed (RICE): smaller files; floats quantised to 1/16 of each tile's noise "
            "(not lossless, far below the noise). 16-bit: half the size, values rounded to the range / 65534 "
            "(a loss; the run warns). Masters and files with variance and quality planes stay float32"
        )
        self._row(c, self.tr("Calibrated files written as"), kind, note, default="float32")

    def _automatic(self):
        """What the program does without a press (ui/automatic.py): each step on or off; its button stays."""
        from . import automatic

        c = self._category(self.tr("Automatic steps"))
        for key, label, note in automatic.STEPS:
            box = Toggle("", automatic.on(key, self.settings), self)
            box.toggled.connect(lambda on, key=key: automatic.set_on(key, on, self.settings))
            box.setObjectName(f"auto_{key}")
            self._row(c, QCoreApplication.translate("Automatic", label), box,
                      QCoreApplication.translate("Automatic", note), default=True)  # fmt: skip

    def _time(self):
        c = self._category(self.tr("Time"))
        from ..io import bayer

        clock = NumberField(bayer.CLOCK_UTC_OFFSET_H, -14, 14, 0.5, 2, parent=self)
        # through Calibration's own field: the camera's raw files and the open pages follow it as before
        clock.valueChanged.connect(self.main.calibrate_page.clock_offset.setValue)
        note = self.tr("The camera's clock minus UTC, for camera raw files and pictures without a UTC time (DSLR)")
        self._row(c, self.tr("Camera clock − UTC"), clock, note, "h")

    def _online(self):
        c = self._category(self.tr("Online services"))
        main = self.main
        offline = self.tr("Catalogues, archives and name look-ups answer only from what was fetched before")
        self._row(c, self.tr("Work offline"), self._mirror(main.offline_action), offline, default=False)
        tables = self.tr("Kept up to date once a week when online (about 3 MB from the IERS)")
        self._row(c, self.tr("Earth-rotation tables"), self._mirror(main.time_tables_action), tables, default=True)

    def _shortcuts(self):
        """Every named action of the open windows with its keys; a change applies at once in every window (UI-12)."""
        from PySide6.QtGui import QAction

        from .kit.shortcuts import KeyField, set_keys
        from .kit.window import AreaWindow

        c = self._category(self.tr("Shortcuts"))
        windows = [self.main, *AreaWindow.alive()]
        seen = {}
        for window in windows:
            for act in window.findChildren(QAction):
                name = act.objectName()
                if name.startswith("act_") and name not in seen and act.text():
                    seen[name] = act
        note = self.tr("Click the field and press the keys; the dot puts the program's keys back")
        for name, act in sorted(seen.items(), key=lambda kv: kv[1].text().replace("&", "").casefold()):
            keys = act.shortcut().toString(QKeySequence.PortableText)
            field = KeyField(keys, self)
            field.keySequenceChanged.connect(
                lambda seq, n=name[4:]: set_keys(
                    self.settings, n, seq.toString(QKeySequence.PortableText), [self.main, *AreaWindow.alive()]
                )  # fmt: skip
            )
            self._row(c, act.text().replace("&", ""), field, note, default=act.property("default_keys") or "")
        self.shortcut_fields = seen

    def _data(self):
        from . import settings_data

        settings_data.build(self, self._category(self.tr("Data")))

    def _plugins(self):
        from ..engine import plugins

        c = self._category(self.tr("Plugins"))
        folder = self._open_button(plugins.plugin_dir())
        self._row(c, self.tr("Plugins folder"), folder, self.tr("Python files put here add steps and menu entries"))
        self.waiting = QPushButton(self)
        self.waiting.clicked.connect(self.allow_waiting)
        self._show_waiting()
        note = self.tr("New or changed plugins run only once you allow them: they run with your rights")
        self._row(c, self.tr("Waiting to be allowed"), self.waiting, note)

    def _show_waiting(self):
        from ..engine import plugins

        names = sorted(plugins.WAITING)
        self.waiting.setText(", ".join(names) + " — " + self.tr("Allow…") if names else self.tr("None"))
        self.waiting.setEnabled(bool(names))

    def allow_waiting(self):
        """Each waiting plugin is asked about in turn (the same question as at start-up)."""
        from ..engine import plugins

        for path in list(plugins.WAITING.values()):
            self.main.allow_plugin(path)
        self._show_waiting()

    def _advanced(self):
        from ..settings import config_dir

        c = self._category(self.tr("Advanced"))
        note = self.tr("The settings, app.log and error.log: what a problem report is made from")
        self._row(c, self.tr("Settings and logs folder"), self._open_button(config_dir()), note)

    def _open_button(self, folder):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        button = QPushButton(self.tr("Open the folder"), self)
        button.setToolTip(str(folder))

        def show():
            folder.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

        button.clicked.connect(show)
        return button

    # --- search -----------------------------------------------------------------------------------------------
    def filter(self, text):
        """Show only the settings whose label or description has every word; categories without one are hidden."""
        words = text.casefold().split()
        hits = set()
        for category, row, note, searched in self.rows:
            match = all(w in searched for w in words)
            row.setVisible(match)
            note.setVisible(match)
            if match:
                hits.add(category)
        for i in range(self.categories.count()):
            self.categories.item(i).setHidden(i not in hits)
        if hits and self.categories.currentRow() not in hits:
            self.categories.setCurrentRow(min(hits))
        return len([r for r in self.rows if all(w in r[3] for w in words)])
