"""O−C stage Fit and report: the next minima of the fitted ephemeris at the user's site (plans/oc.md OC-14), with
their σ from the fit's covariance and whether each is observable (timeseries/minima_ahead, on Planning's code)."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QLabel, QPushButton

from .kit.table_view import DataTable

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("OcMinimaAhead", "…") calls

NIGHTS = 30
SHOWN = 12


def lines(rows, site_name, nights):
    """The text of at_site's rows: the observable minima (the first SHOWN), times in UTC."""
    from astropy.time import Time

    seen = [r for r in rows if r["observable"]]
    head = translate("OcMinimaAhead", "Next {nights} nights at {site}: {n} observable minima ({d} in the dark).")
    out = [head.format(nights=nights, site=site_name or translate("OcMinimaAhead", "your site"), n=len(seen),
                       d=len(rows))]  # fmt: skip
    row = translate("OcMinimaAhead", "{when} UTC  {kind}  ± {s:.1f} min  altitude {alt:.0f}°")
    for r in seen[:SHOWN]:
        when = Time(r["mid"], format="jd", scale="utc").strftime("%Y-%m-%d %H:%M")
        out.append(row.format(when=when, kind=r["kind"], s=r["sigma_min"], alt=r["alt"]))
    if len(seen) > SHOWN:
        out.append(translate("OcMinimaAhead", "… and {n} more").format(n=len(seen) - SHOWN))
    return "\n".join(out)


def table_rows(rows, standard):
    """(header, cells) of the observable minima for the house table (its menu copies and exports CSV / LaTeX)."""
    from astropy.time import Time

    header = [translate("OcMinimaAhead", "Kind"), translate("OcMinimaAhead", "Epoch"),
              translate("OcMinimaAhead", "Time ({standard})").format(standard=standard),
              translate("OcMinimaAhead", "UTC"), translate("OcMinimaAhead", "Altitude (°)"),
              translate("OcMinimaAhead", "σ (min)")]  # fmt: skip
    cells = [[r["kind"], r["epoch"], round(r["time"], 5),
              Time(r["mid"], format="jd", scale="utc").strftime("%Y-%m-%d %H:%M"), round(r["alt"], 1),
              round(r["sigma_min"], 1)] for r in rows if r["observable"]]  # fmt: skip
    return header, cells


def _inputs(page):
    """(coefficients, covariance, coordinates, site profile) or a ValueError saying what is missing."""
    from ..core import profiles
    from .automatic import _settings
    from .oc_databases import _coordinates
    from .oc_to_planning import ephemeris_of_fit

    f = page.fit_result
    if f is None or not hasattr(f, "order"):
        raise ValueError(translate("OcToPlanning", "Fit a linear or quadratic ephemeris first."))
    coord = _coordinates(page)
    if coord is None:
        raise ValueError(translate("OcMinimaAhead", "Press Look up for the star's coordinates first."))
    settings = _settings(None)
    if not profiles.has(settings, "site"):
        raise ValueError(translate("OcMinimaAhead", "Set up your site in Settings → Profiles first."))
    return (*ephemeris_of_fit(f), coord, profiles.section(settings, "site"))


def forecast(page, date=None):
    """Computed in a thread (astropy takes seconds for a month of nights); the line shows it when done."""
    import threading

    from astropy.time import Time

    from ..planning.visibility import Site
    from ..timeseries.minima_ahead import at_site
    from .kit.handoff import to_main
    from .oc_databases import table_standard

    try:
        coef, cov, coord, site = _inputs(page)
    except ValueError as e:
        page.minima_ahead_line.setText(str(e))
        return None
    page.minima_ahead_line.setText(translate("OcMinimaAhead", "Predicting the next minima…"))
    date = date or Time.now().strftime("%Y-%m-%d")
    standard = table_standard(page.text.toPlainText()) or "not stated"
    min_alt = site.get("horizon") or 20.0  # Planning's own altitude limit (plan_page.min_alt)
    deliver = to_main(page, page.minima_ahead_line.setText)
    fill = to_main(
        page, lambda h, c: (page.minima_ahead_table.set_data(h, c), page.minima_ahead_table.setVisible(bool(c)))
    )

    def work():
        try:
            where = Site(site["name"], site["lat"], site["lon"], site["height"])
            rows = at_site(coef, cov, coord, where, date, NIGHTS, min_alt)
            fill(*table_rows(rows, standard))
            deliver(lines(rows, site["name"], NIGHTS))
        except Exception as e:  # noqa: BLE001 — a failed prediction is said on the line, never stops the program
            deliver(str(e))

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    return thread


def add_minima_ahead(page):
    """The button and its line under "Send the ephemeris to Planning", enabled by a linear or quadratic fit."""
    button = page.minima_ahead_button = QPushButton(translate("OcMinimaAhead", "Next minima at my site"), page)
    button.setToolTip(translate(
        "OcMinimaAhead",
        "The fitted ephemeris' minima in the coming nights with their uncertainty, and which are observable "
        "from your site (needs Look up for the coordinates)",
    ))  # fmt: skip
    button.setEnabled(False)
    line = page.minima_ahead_line = QLabel(page)
    line.setWordWrap(True)
    lay = page.stage_boxes["report"].layout()
    lay.insertWidget(lay.indexOf(page.to_planning) + 1, button)
    lay.insertWidget(lay.indexOf(button) + 1, line)
    table = page.minima_ahead_table = DataTable(page)
    table.setToolTip(translate("OcMinimaAhead", "Right-click to copy or export the predictions as CSV or LaTeX"))
    table.setVisible(False)
    lay.insertWidget(lay.indexOf(line) + 1, table)
    button.clicked.connect(lambda: forecast(page))
    show = page.show_fit

    def show_fit(f, minima):
        out = show(f, minima)
        button.setEnabled(hasattr(f, "order"))
        return out

    page.show_fit = show_fit
