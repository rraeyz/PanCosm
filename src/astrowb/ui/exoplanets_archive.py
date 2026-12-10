"""The Exoplanets window's archive fill (plans/exoplanets.md EXO-10): a planet's parameter sets from the NASA
Exoplanet Archive (the composite and every publication), the user picks one; its values become the fit's starts
(the epoch carried to the opened night) and, where ticked, Gaussian priors, each naming its source. Asked only
when the user presses the button, off the window's thread."""

import threading

import numpy as np
from PySide6.QtCore import QCoreApplication, QObject, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget

from ..exoplanets import priors_from_archive as pa

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsArchive", "…") calls
LABELS = {"tc": "Tc", "k": "Rp/R★", "a_rs": "a/R★", "b": "b"}


class _Relay(QObject):
    done = Signal(object)


def attach(page):
    """The planet's name, the button, the set chooser and one prior tick per fit parameter, in the Planets stage."""
    row = QWidget(page)
    lay = QHBoxLayout(row)
    lay.setContentsMargins(0, 0, 0, 0)
    page.planet_name = QLineEdit(row)
    page.planet_name.setPlaceholderText(translate("ExoplanetsArchive", "Planet, e.g. Qatar-1 b"))
    page.archive_button = QPushButton(translate("ExoplanetsArchive", "Fill from the archive"), row)
    tip = translate("ExoplanetsArchive", "Every published parameter set of the planet from the NASA Exoplanet "
                    "Archive; the chosen one fills the starts")  # fmt: skip
    page.archive_button.setToolTip(tip)
    lay.addWidget(page.planet_name, 1)
    lay.addWidget(page.archive_button)
    page.archive_sets, page.archive_relay = [], _Relay(page)
    page.archive_relay.done.connect(lambda answer: show_sets(page, answer))
    page.archive_button.clicked.connect(lambda: ask(page))
    page.planet_name.returnPressed.connect(lambda: ask(page))
    page.set_choice = QComboBox(page)
    page.set_choice.setToolTip(translate("ExoplanetsArchive", "The archive's composite or one publication's set"))
    page.set_choice.currentIndexChanged.connect(lambda i: choose(page, i))
    page.forms["planets"].insertRow(0, translate("ExoplanetsArchive", "Planet"), row)
    page.forms["planets"].insertRow(1, translate("ExoplanetsArchive", "Parameter set"), page.set_choice)
    page.prior_boxes = {}
    for n in pa.PRIORS:
        box = QCheckBox(translate("ExoplanetsArchive", "Prior on {name}").format(name=LABELS[n]), page)
        box.setChecked(n in pa.ON_BY_DEFAULT)
        box.setEnabled(False)
        box.setToolTip(translate("ExoplanetsArchive", "A Gaussian prior from the chosen set (off for what this "
                                 "fit should measure; a/R★ carries the star's density)"))  # fmt: skip
        page.prior_boxes[n] = page._add("planets", "", box, box.toolTip())
    page.archive_note = QLabel(page)
    page.archive_note.setWordWrap(True)
    page.forms["planets"].addRow(page.archive_note)


def ask(page, archive=None):
    name = page.planet_name.text().strip()
    if not name:
        page.archive_note.setText(translate("ExoplanetsArchive", "Type the planet's name first."))
        return
    page.archive_note.setText(translate("ExoplanetsArchive", "Asking the NASA Exoplanet Archive…"))
    relay = page.archive_relay

    def work():
        from ..services import exoplanet_archive

        try:
            answer = exoplanet_archive.parameter_sets(name, *([archive] if archive else []))
        except Exception as e:  # noqa: BLE001 - the network or the archive: said in the window
            answer = e
        try:
            relay.done.emit(answer)
        except RuntimeError:  # the window was closed meanwhile
            pass

    threading.Thread(target=work, daemon=True).start()


def show_sets(page, answer):
    from .messages import translate as message

    if isinstance(answer, Exception):
        page.archive_note.setText(message(str(answer)))
        return
    page.archive_sets = answer
    page.set_choice.blockSignals(True)
    page.set_choice.clear()
    for s in answer:
        mark = translate("ExoplanetsArchive", " (default)") if s["default"] else ""
        page.set_choice.addItem(s["ref"] + mark)
    page.set_choice.blockSignals(False)
    page.set_choice.setCurrentIndex(1 if len(answer) > 1 and answer[1]["default"] else 0)
    choose(page, page.set_choice.currentIndex())


def night(page):
    """The middle of the chosen light curve, or None before one is opened."""
    if not page.sets:
        return None
    t = page.sets[page.current][1]["time"]
    return float(np.median(t))


def choose(page, i):
    if not 0 <= i < len(page.archive_sets):
        return
    s, t_ref = page.archive_sets[i], night(page)
    spins = {"period": page.period, "tc": page.tc, "k": page.k, "a_rs": page.a_rs, "b": page.b}
    for n, v in pa.starts(s, t_ref).items():
        spins[n].setValue(v)
    if "rho" in s["values"]:
        page.expected_rho.setValue(s["values"]["rho"][0])
    for n, box in page.prior_boxes.items():
        v = pa.value(s, n, t_ref)
        box.setEnabled(bool(v and v[1]))
        box.setText(translate("ExoplanetsArchive", "Prior on {name}").format(name=LABELS[n]) + (
            f": {v[0]:.6g} ± {v[1]:.2g}" if v and v[1] else ""))  # fmt: skip
        box.setToolTip(s["ref"])  # the prior's source; the text stays short in the stage column
    star = [f"{lab} {s['values'][n][0]:g}" for n, lab in (("teff", "Teff"), ("logg", "log g"), ("feh", "[Fe/H]"))
            if n in s["values"]]  # fmt: skip
    page.archive_note.setText(
        translate("ExoplanetsArchive", "Starts filled from {ref}. Star: {star}.").format(
            ref=s["ref"], star=", ".join(star) or "—"
        )
    )


def chosen_priors(page):
    """{name: [centre, width, source]} of the ticked priors of the chosen set (the source for EXO-12's prior table);
    {} before a set is chosen."""
    i = page.set_choice.currentIndex()
    if not 0 <= i < len(page.archive_sets):
        return {}
    ticked = [n for n, box in page.prior_boxes.items() if box.isEnabled() and box.isChecked()]
    s = page.archive_sets[i]
    return {n: [*v, f"archive: {s['ref']}"] for n, v in pa.priors(s, ticked, night(page)).items()}
