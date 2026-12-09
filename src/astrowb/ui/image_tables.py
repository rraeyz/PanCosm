"""IMG-1 item 4: a table in a file (a FITS binary / ASCII table, ECSV, VOTable, CSV) opened in the Images window
shows in its "Table" result tab instead of "no image data in file"."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication

from .kit.table import TableView

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ImageWindow", "…") calls

TABLE_FORMATS = {".ecsv": "ascii.ecsv", ".csv": "ascii.csv", ".vot": "votable", ".xml": "votable"}


def read_table(path):
    """The file's table (a FITS file: its first table extension), or None when it holds none or cannot be read."""
    from astropy.table import Table

    from ..io.bayer import is_fits

    name = Path(path).name.lower()
    fmt = next((f for s, f in TABLE_FORMATS.items() if name.endswith(s)), "fits" if is_fits(path) else None)
    if fmt is None:
        return None
    try:
        return Table.read(path, format=fmt)
    except Exception:  # no table in it, or a damaged file: the caller says the file cannot be read
        return None


def open_table(main, path):
    """Show the table of `path` in the Images window's Table tab; False when the file holds no table."""
    table = read_table(path)
    if table is None:
        return False
    main.show_workspace("image")
    win = main.area_windows["image"]
    view = getattr(win, "file_table", None)
    if view is None:
        view = win.file_table = TableView(win)
        view.view.setObjectName("file_table")
        win.add_result_tab("file_table", translate("ImageWindow", "Table"), view)
    view.set_table(table)
    dock = win.docks["result_file_table"]
    title = translate("ImageWindow", "Table")
    dock.setWindowTitle(f"{title}: {Path(path).name}")
    dock.show()
    dock.raise_()
    return True
