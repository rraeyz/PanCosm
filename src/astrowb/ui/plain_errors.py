"""An error as an observer reads it (messages.error_line): Python's generic type left out, a lost connection said
in one line with its host."""

import re

from PySide6.QtCore import QT_TRANSLATE_NOOP

TEMPLATES = (QT_TRANSLATE_NOOP("Messages", "cannot reach {host}: the connection failed"),)


def plain(text):
    # Python's generic type and the program's own say nothing to an observer; SafetyError etc. do
    text = re.sub(r"^(?:ValueError|AppError): ", "", text)
    # requests' / urllib3's connection failures name the host deep inside a long repr
    net = re.match(r"(?:ConnectionError|ProxyError|ConnectTimeout|SSLError): \w*\(?host='([^']+)'", text)
    return f"cannot reach {net[1]}: the connection failed" if net else text
