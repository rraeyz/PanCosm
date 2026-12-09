"""Message templates of the Images area (IMG-1 item 5: a file that cannot be opened), joined to messages.TEMPLATES;
the "what the file holds" words are {reasons} values, translated each on its own."""

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (
    # io/fits.py, io/unreadable.py
    QT_TRANSLATE_NOOP(
        "Messages", "the file {name} is cut short by {missing} bytes: still being written, or the copy broke off"
    ),
    QT_TRANSLATE_NOOP("Messages", "the file {name} ({size} bytes) cannot be read: it holds {reasons}"),
    QT_TRANSLATE_NOOP("Messages", "file not found: {path}"),
    QT_TRANSLATE_NOOP("Messages", "nothing: the file is empty"),
    QT_TRANSLATE_NOOP("Messages", "a FITS file"),
    QT_TRANSLATE_NOOP("Messages", "a FITS header without its END card: the file is cut short"),
    QT_TRANSLATE_NOOP("Messages", "a {format} picture"),
    QT_TRANSLATE_NOOP("Messages", "{format}-compressed data"),
    QT_TRANSLATE_NOOP("Messages", "a {format} file, which this program does not read yet"),
    QT_TRANSLATE_NOOP("Messages", "text"),
    QT_TRANSLATE_NOOP("Messages", "data of an unknown kind"),
)
