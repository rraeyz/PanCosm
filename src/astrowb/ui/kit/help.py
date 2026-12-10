"""Help beside the work (plans/interface.md UI-7): the guide's paragraph for what is in focus, in a panel at the
right of an area window, with "Open the full guide".

    panel = HelpPanel(); panel.show_anchor("photometry-apertures")
    anchor_for(widget)      # the help anchor of the widget or of the nearest section / stage around it
"""

import re

from PySide6.QtCore import QCoreApplication, Qt, Signal
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

translate = QCoreApplication.translate


def anchor_for(widget):
    """The "help_anchor" property of the widget or of its nearest parent that has one, else None."""
    while widget is not None:
        anchor = widget.property("help_anchor")
        if anchor:
            return anchor
        widget = widget.parentWidget()
    return None


class HelpPanel(QWidget):
    full_guide = Signal(str)  # the anchor shown: open the whole guide there

    def __init__(self, lang="en", parent=None):
        super().__init__(parent)
        from ..guide_page import GUIDE

        self.lang, self.anchor = lang, None
        lay = QVBoxLayout(self)
        self.search = QLineEdit(self)
        self.search.setPlaceholderText(self.tr("Search the guide"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.find)
        self.links = QListWidget(self)  # the search's hits, or the related topics when nothing is typed
        self.links.setMaximumHeight(110)
        self.links.itemActivated.connect(lambda item: self.show_anchor(item.data(Qt.UserRole)))
        self.links.itemClicked.connect(lambda item: self.show_anchor(item.data(Qt.UserRole)))
        self.related = QLabel(self)
        self.title = QLabel(self)
        self.text = QTextBrowser(self)
        self.text.setOpenLinks(False)  # a glossary term's link shows its entry here; other links open outside
        self.text.anchorClicked.connect(self._follow)
        self.text.setSearchPaths([str(GUIDE)])
        self.more = QPushButton(self.tr("Open the full guide"), self)
        self.more.clicked.connect(lambda: self.full_guide.emit(self.anchor or ""))
        lay.addWidget(self.search)
        lay.addWidget(self.title)
        lay.addWidget(self.text, 1)
        lay.addWidget(self.related)
        lay.addWidget(self.links)
        lay.addWidget(self.more)

    def _list(self, found):
        """[(anchor, title)] in the list under the text, at most six."""
        self.links.clear()
        for anchor, name in found[:6]:
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole, anchor)
            self.links.addItem(item)
        self.links.setVisible(bool(found))
        return [a for a, _n in found[:6]]

    def find(self, query):
        """Topics whose title or text has every word of the query; with no query, the related ones."""
        from ..guide_page import anchors

        words = query.casefold().split()
        table = anchors(self.lang)
        if not words:
            self.related.setText(self.tr("Related"))
            here = table.get(self.anchor)
            same = [(a, n) for a, (c, n, _m) in table.items() if here and c == here[0] and a != self.anchor]
            return self._list(same)
        self.related.setText(self.tr("Found"))
        hits = [(a, n) for a, (_c, n, md) in table.items() if all(w in f"{n} {md}".casefold() for w in words)]
        return self._list(hits)

    def _follow(self, url):
        from PySide6.QtGui import QDesktopServices

        if url.scheme() or not url.fragment():
            QDesktopServices.openUrl(url)
        else:
            self.show_anchor(url.fragment())

    def show_anchor(self, anchor):
        """Show the topic, or a glossary term's entry; False (and a short note) when the anchor names neither. The
        topic's glossary terms link to their entries (not in the glossary itself)."""
        from ..guide_page import anchors, terms

        table, glossary = anchors(self.lang), terms(self.lang)
        found = table.get(anchor)
        if found is None and anchor in glossary:  # an entry: shown under its glossary topic
            term, entry, topic = glossary[anchor]
            found, anchor = (table[topic][0], term, entry), topic
        self.anchor = anchor if found else None
        if found is None:
            self.title.setText("")
            self.text.setPlainText(self.tr("There is no guide paragraph for this yet."))
            self.find(self.search.text())
            return False
        category, name, md = found
        self.title.setText(f"<b>{name}</b><br><span style='color:gray'>{category}</span>")
        md = md.split("\n", 1)[1] if md.startswith("## ") else md
        self.text.setMarkdown(md if anchor.startswith("glossary-") else link_terms(md, glossary))
        fit_pictures(self.text)
        self.find(self.search.text())  # the related topics, or still the search's hits
        return True


KEEP = re.compile(r"((?s:```.*?```)|`[^`]*`|!?\[[^\]]*\]\([^)]*\)|<[^>]*>|https?://\S+)")


def link_terms(md, glossary):
    """The first occurrence of each glossary term ({anchor: (term, …)}) in the markdown as a link to its entry: whole
    words in any case, the longest term first ("variable star" before "star"), never inside code, a link or a tag."""
    names = sorted(((t, a) for a, (t, *_r) in glossary.items()), key=lambda p: -len(p[0]))
    if not names:
        return md
    by_name, done = {t.casefold(): a for t, a in names}, set()
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t, _a in names) + r")(?!\w)", re.I)

    def link(m):
        anchor = by_name.get(m.group(1).casefold())
        if anchor is None or anchor in done:
            return m.group(1)
        done.add(anchor)
        return f"[{m.group(1)}](#{anchor})"

    return "".join(p if i % 2 else pattern.sub(link, p) for i, p in enumerate(KEEP.split(md)))


def fit_pictures(browser):
    """The topic's pictures (window screenshots, 1000 px) scaled to the panel's width, the height following.
    shortcut: fitted when the topic is shown, not again when the panel is resized."""
    from PySide6.QtGui import QTextCursor

    doc, width = browser.document(), max(200, browser.viewport().width() - 24)
    found, block = [], doc.begin()
    while block.isValid():  # collected first: changing a format while walking the fragments splits them
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            if frag.charFormat().isImageFormat():
                found.append((frag.position(), frag.length(), frag.charFormat().toImageFormat()))
            it += 1
        block = block.next()
    for position, length, image in found:
        image.setWidth(width)
        cursor = QTextCursor(doc)
        cursor.setPosition(position)
        cursor.setPosition(position + length, QTextCursor.KeepAnchor)
        cursor.setCharFormat(image)
    return len(found)


def coach_mark(window, stage):
    """A small dismissible hint at the top of a stage the first time it is opened (UI-7 item 5). It is remembered
    as seen when shown; Settings → General → Hints turns them all off. Returns the banner or None."""
    seen = window.settings.get("ui.hints_seen", [])
    mark, panel = f"{window.key}.{stage.key}", window.stage_panels[stage.key]
    if not stage.hint or mark in seen or not window.settings.get("ui.hints", True):
        return None
    from .banners import InfoBanner

    banner = InfoBanner("info", stage.hint, parent=panel)
    panel.body.insertWidget(0, banner)
    window.settings.set("ui.hints_seen", [*seen, mark])
    return banner


def open_help(widget, anchor):
    """Show the guide topic for a widget's window: its Help panel (area windows), else the guide page."""
    win = widget.window()
    if hasattr(win, "show_help") and win.show_help(anchor):
        return True
    for candidate in (win, win.parentWidget()):  # the main window, or the area window's parent (the main window)
        if candidate is not None and hasattr(candidate, "_help_for"):
            candidate._help_for(anchor)
            return True
    return False


def help_line(text, anchor, parent):
    """One short muted line with "More…" opening the guide topic: the long explanation lives in the guide."""
    more = translate("HelpPanel", "More…")  # not inside the f-string: lupdate would not find it there
    label = QLabel(f'{text} <a href="{anchor}">{more}</a>', parent)
    label.setWordWrap(True)
    label.setProperty("muted", True)
    label.setTextFormat(Qt.RichText)
    label.linkActivated.connect(lambda a: open_help(label, a))
    return label


class WhatsThis:
    """Shift+F1 (UI-7): the pointer becomes a question mark; the next click on a control opens its guide topic (as
    F1 does for the control in focus) instead of acting; Esc ends it without a topic."""

    def __init__(self, window):
        from PySide6.QtCore import QObject, Qt
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtWidgets import QApplication

        self.window = window

        class Filter(QObject):
            def eventFilter(inner, obj, event):  # noqa: N805
                from PySide6.QtCore import QEvent

                if event.type() == QEvent.MouseButtonPress and hasattr(obj, "mapTo"):
                    self.end()
                    window.help_for_widget(obj)
                    return True
                if event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
                    self.end()
                    return True
                return False

        self.filter = Filter(window)
        QApplication.instance().installEventFilter(self.filter)
        QGuiApplication.setOverrideCursor(Qt.WhatsThisCursor)

    def end(self):
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtWidgets import QApplication

        QApplication.instance().removeEventFilter(self.filter)
        QGuiApplication.restoreOverrideCursor()
