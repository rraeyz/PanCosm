"""The Fold stage's "Send to …" (plans/period.md PER-5): the fold's ephemeris (P, T0) to the O−C window, or the light
curve with it to the Models or Exoplanets window. None of the targets has a field for the period's error, so it stays
here. The period page keeps no time standard: the times go as they are, the target states its own time notes."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QMenu, QPushButton

translate = QCoreApplication.translate


def star_name(page):
    """The name typed for a download when the light curve is that download's ("AI Dra (TESS)"); else empty."""
    name = page.archive_target.text().strip()
    return name if name and page.label.startswith(f"{name} (") else ""


def _written(main, page):
    """The light curve as the page holds it, in a CSV the Models and Exoplanets windows read (save_csv)."""
    stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in page.label.split(" (")[0])[:60] or "light_curve"
    folder = main.settings.path.parent / "sent"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.csv"
    page.save_csv(path)
    return str(path)


def send(main, page, key):
    """key: "oc", "orbits" (Models) or "exoplanets"; the target window opens so the user sees the values arrive."""
    from .models_page import NAMES

    if not (page.best and page.time):
        return
    period, t0 = float(page.best), float(page._t0())
    if key == "oc":
        oc = main.oc_page
        oc.period.setText(repr(period))
        oc.t0.setText(repr(t0))
        if star_name(page):
            oc.star.setText(star_name(page))
    elif key == "exoplanets" and page.magnitudes:  # its reader takes the second column as relative flux
        return page.result.setText(
            translate("PeriodWindow", "The Exoplanets window fits relative flux: convert back to flux first.")
        )
    else:
        try:
            path = _written(main, page)
        except OSError as e:
            from .messages import translate as message

            return page.result.setText(message(e))
        if key == "orbits":
            models = main.models_page
            models.file.edit.setText(path)
            models.table.item(NAMES.index("period"), 1).setText(repr(period))
            models.table.item(NAMES.index("t0"), 1).setText(repr(t0))
        else:
            exo = main.exoplanets_page
            exo.add_files([path])
            exo.period.setValue(period)  # its fields keep 7 (period) and 6 (Tc) decimals
            exo.tc.setValue(t0)
    main.open_area(key)


def connect(main, page):
    """Called by the main window: the menu's choices reach the other windows through it."""
    page.send_fold = lambda key: send(main, page, key)


def add_send_button(page, lay, box):
    """A "Send to" button with a menu, enabled while there is a fold (a period and a light curve)."""
    button = page.send_button = QPushButton(translate("PeriodWindow", "Send to"), box)
    button.setToolTip(translate("PeriodWindow", "The fold's period and T0 to the O−C window, or with the light "
                                "curve to the Models or Exoplanets window"))  # fmt: skip
    menu = QMenu(button)
    for text, key in (
        (translate("PeriodWindow", "O−C (ephemeris)"), "oc"),
        (translate("PeriodWindow", "Models (light curve and ephemeris)"), "orbits"),
        (translate("PeriodWindow", "Exoplanets (light curve and ephemeris)"), "exoplanets"),
    ):
        menu.addAction(text).triggered.connect(
            lambda _=False, k=key: getattr(page, "send_fold", None) and page.send_fold(k)
        )
    button.setMenu(menu)
    lay.addWidget(button)

    def follow(draw):
        def drawn(*args):
            out = draw(*args)
            button.setEnabled(bool(page.best and page.time))
            return out

        return drawn

    page._plot_phase, page._plot_light_curve = follow(page._plot_phase), follow(page._plot_light_curve)
    button.setEnabled(bool(page.best and page.time))
