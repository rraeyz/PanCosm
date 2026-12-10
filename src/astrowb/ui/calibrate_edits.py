"""CAL-1: "Leave out" / "Change type" on the Calibration frame table, as session edits of the page.

The edits live on the page, by path (page.left_out, a set; page.kinds, {path: kind}): a rescan keeps them for the
same files, the files' headers are never changed, and the run receives the frames after them (`used`).
"""

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox

from .kit.tokens import role

translate = QCoreApplication.translate
KINDS = ("light", "bias", "dark", "flat", "arc")  # the kinds calibration.frames.classify gives, but "unknown"


def add_frame_edits(page, frame):
    """The session edits, the table's right-click menu and the double-click on a type."""
    page.left_out, page.kinds = set(), {}
    frame.table.customContextMenuRequested.disconnect(frame._menu)
    frame.table.customContextMenuRequested.connect(lambda pos: _menu(page, frame, pos))
    frame.table.cellDoubleClicked.connect(lambda row, col: edit_kind(page, row, col))


def with_kinds(page, frames):
    """The frames with the types the user chose (a rescan gives the header's type again)."""
    return [f | {"kind": page.kinds[f["path"]]} if f["path"] in page.kinds else f for f in frames]


def used(page):
    """The frames the run receives: the left-out ones removed."""
    return [f for f in page.frames if f["path"] not in page.left_out]


def grey(page):
    """Left-out rows stay in the table, greyed, with a note in the Type column."""
    note = translate("CalibrationWindow", "{kind} (left out)")
    tip = translate("CalibrationWindow", "Left out: not used by the run (right-click → Use again)")
    for r, f in enumerate(page.frames):
        if f["path"] not in page.left_out:
            continue
        for c in range(page.table.columnCount()):
            if item := page.table.item(r, c):
                item.setForeground(QColor(role("rejected")))
                item.setToolTip(tip)
        if item := page.table.item(r, 1):
            item.setText(note.format(kind=item.text()))


def _redraw(page):
    page.show_frames(page.frames, page._problems, page._raw_converted)


def leave_out(page, rows, out=True):
    paths = {page.frames[r]["path"] for r in rows if r < len(page.frames)}

    def change():
        page.left_out = page.left_out | paths if out else page.left_out - paths
        _redraw(page)

    text = (
        translate("CalibrationWindow", "leave frames out")
        if out
        else translate("CalibrationWindow", "use frames again")
    )
    page.edit(text, change)


def change_kind(page, rows, kind):
    paths = {page.frames[r]["path"] for r in rows if r < len(page.frames)}

    def change():
        page.kinds = page.kinds | dict.fromkeys(paths, kind)
        _redraw(page)

    page.edit(translate("CalibrationWindow", "change a frame's type"), change)


def edit_kind(page, row, col):
    """Double-click on a type: a list of the types; the choice is used for the calibration (the files are not
    changed)."""
    if col != 1 or row >= len(page.frames):
        return
    box = QComboBox(page.table)
    for key, text in page._kind_names().items():
        box.addItem(text, key)
    box.setCurrentIndex(max(0, box.findData(page.frames[row]["kind"])))
    box.activated.connect(lambda i: change_kind(page, [row], box.itemData(i)))
    page.table.setCellWidget(row, 1, box)
    box.showPopup()


def _menu(page, frame, pos):
    """The table's menu (Copy, Export…) with the session edits of the selected rows first."""
    rows = sorted({i.row() for i in page.table.selectedIndexes()})
    menu = frame._menu(pos)
    first = menu.actions()[0]
    out = menu.addAction(translate("CalibrationWindow", "Leave out"))
    out.setToolTip(translate("CalibrationWindow", "The selected frames are not used by the run; they stay listed"))
    out.triggered.connect(lambda: leave_out(page, rows))
    again = menu.addAction(translate("CalibrationWindow", "Use again"))
    again.setToolTip(translate("CalibrationWindow", "The selected left-out frames are used by the run again"))
    again.triggered.connect(lambda: leave_out(page, rows, out=False))
    sub = menu.addMenu(translate("CalibrationWindow", "Change type"))
    sub.menuAction().setToolTip(
        translate("CalibrationWindow", "Calibrate the selected frames as another type (the files are not changed)")
    )
    names = page._kind_names()
    for kind in KINDS:
        act = sub.addAction(names[kind])
        act.setToolTip(
            translate("CalibrationWindow", "Use the selected frames as {kind} frames").format(kind=names[kind])
        )
        act.triggered.connect(lambda _=False, k=kind: change_kind(page, rows, k))
    for act in (out, again, sub.menuAction()):
        act.setEnabled(bool(rows))
        menu.insertAction(first, act)
    menu.insertSeparator(first)
    menu.setToolTipsVisible(True)
    page.frame_menu = menu
    return menu
