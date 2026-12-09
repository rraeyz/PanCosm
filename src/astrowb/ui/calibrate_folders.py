"""The folders typed in the Calibration window: a wrong one is said at once (red field) and at Scan."""

from PySide6.QtCore import QCoreApplication

from .kit.fields import missing_folders, watch_folders

translate = QCoreApplication.translate


def add_folder_checks(page):
    watch_folders(page.lights)
    watch_folders(page.folder)
    page.scan_button.clicked.connect(lambda: scan(page))


def scan(page):
    """Read the folders; a folder that is not there, or none given, is said instead of doing nothing."""
    missing = missing_folders(page.lights.text()) + missing_folders(page.folder.text())
    if missing:
        page.warnings.setPlainText(translate("CalibrationWindow", "Folder not found: {path}").format(path=missing[0]))
    elif not (page.folder.text().strip() or page.lights.text().strip()):
        page.warnings.setPlainText(
            translate("CalibrationWindow", "Give the folder of the lights or of the calibration frames first.")
        )
    else:
        page.scan_requested.emit(page.folder.text(), page.lights.text())
