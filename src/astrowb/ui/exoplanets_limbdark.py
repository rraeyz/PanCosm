"""The Exoplanets window's "From the star" limb darkening (plans/exoplanets.md EXO-3): the band, the button that fills
u1 and u2 from the published tables for the chosen archive set's Teff, log g and [Fe/H], and the tick for Gaussian
priors of exoplanets.limb_darkening.PRIOR_WIDTH on them. The table is asked off the window's thread."""

import threading

from PySide6.QtCore import QCoreApplication, QObject, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QPushButton

from ..exoplanets import limb_darkening as ld
from ..services.limb_darkening import TABLES

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsLimbDark", "…") calls


class _Relay(QObject):
    done = Signal(object)


def attach(page):
    """The band, the button, the prior tick and the source line, in the Star stage."""
    page.ld_band = QComboBox(page)
    page.ld_band.addItems(list(TABLES))
    page.ld_band.setCurrentText("V")
    tip = translate("ExoplanetsLimbDark", "The passband of the light curve, for the limb-darkening table")
    page._add("star", translate("ExoplanetsLimbDark", "Band"), page.ld_band, tip)
    page.ld_button = QPushButton(translate("ExoplanetsLimbDark", "From the star"), page)
    page.ld_button.setToolTip(translate("ExoplanetsLimbDark", "u1 and u2 from Claret's tables for the Teff, log g and "
                                        "[Fe/H] of the archive set chosen in Planets"))  # fmt: skip
    page.ld_button.clicked.connect(lambda: ask(page))
    page.forms["star"].addRow(page.ld_button)
    page.ld_prior = QCheckBox(translate("ExoplanetsLimbDark", "Gaussian priors ± {w} on u1, u2").format(
        w=ld.PRIOR_WIDTH), page)  # fmt: skip
    page.ld_prior.setEnabled(False)
    page.ld_prior.toggled.connect(lambda on: on and page.fit_ld.setChecked(True))  # a prior acts on a fitted value
    tip = translate("ExoplanetsLimbDark", "Centred on the table values; the width is EXOFASTv2's floor for "
                    "differences between model atmospheres")  # fmt: skip
    page._add("star", "", page.ld_prior, tip)
    page.ld_note = QLabel(page)
    page.ld_note.setWordWrap(True)
    page.forms["star"].addRow(page.ld_note)
    page.ld_values, page.ld_relay = None, _Relay(page)
    page.ld_relay.done.connect(lambda answer: show(page, answer))


def star(page):
    """(Teff, log g, [Fe/H] or None) of the chosen archive set, or None without Teff and log g."""
    i = page.set_choice.currentIndex()
    if not 0 <= i < len(page.archive_sets):
        return None
    v = page.archive_sets[i]["values"]
    if "teff" not in v or "logg" not in v:
        return None
    return v["teff"][0], v["logg"][0], v["feh"][0] if "feh" in v else None


def ask(page):
    s = star(page)
    if s is None:
        page.ld_note.setText(translate("ExoplanetsLimbDark", "Choose an archive set with Teff and log g in Planets."))
        return
    teff, logg, feh = s
    band, relay = page.ld_band.currentText(), page.ld_relay
    page.ld_note.setText(translate("ExoplanetsLimbDark", "Reading the limb-darkening table…"))

    def work():
        try:
            answer = ld.coefficients(band, teff, logg, 0.0 if feh is None else feh) | {"star": s}
        except Exception as e:  # noqa: BLE001 - outside the table, the network: said in the window
            answer = e
        try:
            relay.done.emit(answer)
        except RuntimeError:  # the window was closed meanwhile
            pass

    threading.Thread(target=work, daemon=True).start()


def show(page, answer):
    from .messages import translate as message

    if isinstance(answer, Exception):
        page.ld_note.setText(message(str(answer)))
        return
    page.u1.setValue(answer["u1"])
    page.u2.setValue(answer["u2"])
    page.ld_values, page.ld_source = (answer["u1"], answer["u2"]), answer["source"]
    page.ld_prior.setEnabled(True)
    teff, logg, feh = answer["star"]
    feh_text = f"{feh:g}" if feh is not None else translate("ExoplanetsLimbDark", "0 (not in the set: solar)")
    page.ld_note.setText(translate("ExoplanetsLimbDark", "u1 {u1:.4f}, u2 {u2:.4f} from {source} for Teff {teff:g}, "
                                   "log g {logg:g}, [Fe/H] {feh}.").format(
        u1=answer["u1"], u2=answer["u2"], source=answer["source"], teff=teff, logg=logg, feh=feh_text))  # fmt: skip


def chosen_priors(page):
    """{"u1": [u1, w, source], "u2": [u2, w, source]} when the tick is on, else {}."""
    if page.ld_values is None or not page.ld_prior.isChecked():
        return {}
    source = f"limb-darkening table: {page.ld_source}"
    return {n: [u, ld.PRIOR_WIDTH, source] for n, u in zip(("u1", "u2"), page.ld_values, strict=True)}
