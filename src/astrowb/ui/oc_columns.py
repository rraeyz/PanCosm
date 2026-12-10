"""The column-mapping dialog of the O−C window (plans/oc.md OC-1.3): a minima file that Load file cannot read by
itself is shown as a table of its first lines; the user says what each column is (timeseries.minima_table.ROLES),
the time standard and the separator, and OK reads it with minima_table.read_with_mapping into the minima table.
The last mapping is kept in the settings."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QGridLayout, QLabel

from ..timeseries.ephemeris import parse_minima
from ..timeseries.minima_table import ROLES, STANDARDS, read_with_mapping, split_line
from .kit.dialogs import Dialog
from .kit.fields import ChoiceField
from .kit.table_view import DataTable

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("OcColumns", "…") calls
KEY = "dialog.oc_columns.mapping"  # INTERNAL by its "dialog." prefix (settings_window)
PREVIEW = 10


def needs_mapping(text):
    """True when the automatic reader (ephemeris.parse_minima, as the minima table reads the text) finds no minimum
    in the text or stops at a line."""
    try:
        return not parse_minima(text)
    except ValueError:
        return True


def _role_names():
    return {"time": translate("OcColumns", "Time of minimum"), "error": translate("OcColumns", "Error (d)"),
            "kind": translate("OcColumns", "Type (I / II)"), "source": translate("OcColumns", "Source"),
            "method": translate("OcColumns", "Method"), "ignore": translate("OcColumns", "Ignore")}  # fmt: skip


def _preview_lines(text):
    return [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")][:PREVIEW]


def open_dialog(page, text, name, settings=None):
    """The dialog for the file `name` holding `text`; OK puts its minima in the page (oc_databases.merged)."""
    from .messages import translate as message
    from .oc_databases import merged

    d = page.columns_dialog = Dialog(translate("OcColumns", "Columns of {file}").format(file=name), page, settings,
                                     "oc_columns")  # fmt: skip
    kept = settings.get(KEY, {}) if settings is not None else {}
    kept = kept if isinstance(kept, dict) else {}
    intro = QLabel(translate("OcColumns", "The file was not read by itself. Say what each column is."), d)
    intro.setWordWrap(True)
    d.body.addWidget(intro)
    grid = QGridLayout()
    d.body.addLayout(grid)
    seps = {"whitespace": translate("OcColumns", "Spaces"), "comma": translate("OcColumns", "Comma"),
            "semicolon": translate("OcColumns", "Semicolon"), "tab": translate("OcColumns", "Tab")}  # fmt: skip
    d.separator = ChoiceField(seps.items(), kept.get("separator") if kept.get("separator") in seps else None, d)
    d.separator.setToolTip(translate("OcColumns", "What separates the columns on a line"))
    d.standard = ChoiceField([(s, s) for s in STANDARDS], kept.get("standard", "HJD unknown")
                             if kept.get("standard", "HJD unknown") in STANDARDS else None, d)  # fmt: skip
    d.standard.setToolTip(
        translate("OcColumns", "The time standard of the file's times; HJD unknown is read as HJD_UTC (ARC-15)")
    )
    grid.addWidget(QLabel(translate("OcColumns", "Separator"), d), 0, 0)
    grid.addWidget(d.separator, 0, 1)
    grid.addWidget(QLabel(translate("OcColumns", "Time standard"), d), 1, 0)
    grid.addWidget(d.standard, 1, 1)
    roles_grid = QGridLayout()
    d.body.addLayout(roles_grid)
    preview = DataTable(d)
    preview.filter.hide()  # ten lines need no filter
    preview.table.setToolTip(translate("OcColumns", "The first lines of the file, split into columns"))
    d.body.addWidget(preview, 1)
    d.status = QLabel(d)
    d.status.setWordWrap(True)
    d.body.addWidget(d.status)
    d.roles = []

    def rebuild():
        cells = [split_line(ln, d.separator.value()) for ln in _preview_lines(text)]
        n = max((len(c) for c in cells), default=1)
        old = [c.value() for c in d.roles] or list(kept.get("columns", []))
        while roles_grid.count():
            roles_grid.takeAt(0).widget().deleteLater()
        d.roles = []
        for i in range(n):
            role = old[i] if i < len(old) and old[i] in ROLES else ("time" if i == 0 else "ignore")
            combo = ChoiceField(_role_names().items(), role, d)
            combo.setToolTip(translate("OcColumns", "What column {n} holds").format(n=i + 1))
            roles_grid.addWidget(QLabel(translate("OcColumns", "Column {n}").format(n=i + 1), d), i, 0)
            roles_grid.addWidget(combo, i, 1)
            d.roles.append(combo)
        preview.set_data([str(i + 1) for i in range(n)], cells)
        preview.table.setSortingEnabled(False)

    d.separator.currentIndexChanged.connect(rebuild)
    rebuild()

    def mapping():
        return {"columns": [c.value() for c in d.roles], "standard": d.standard.value(),
                "separator": d.separator.value()}  # fmt: skip

    def read():
        try:
            rows = read_with_mapping(text, mapping())
        except ValueError as e:
            d.status.setText(message(str(e)))
            return
        if settings is not None:
            settings.set(KEY, mapping())
        page.text.setPlainText("")
        page.result.setText(merged(page, rows, name))
        d.accept()

    ok = d.add_buttons(translate("OcColumns", "Read the file"))
    ok.setToolTip(translate("OcColumns", "Read every line with these columns into the minima table"))
    ok.clicked.disconnect()
    ok.clicked.connect(read)
    return d


def load(page, path, text):
    """Load file's fallback: the dialog for a text the minima table cannot read by itself."""
    d = open_dialog(page, text, Path(path).name, getattr(page.window(), "settings", None))
    d.open()
    return d
