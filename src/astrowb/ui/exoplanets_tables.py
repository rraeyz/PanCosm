"""Results → Tables for a paper… (plans/exoplanets.md EXO-12): the parameter and prior tables of the chosen light
curve's transit fit written into a folder as A&A and AASTeX LaTeX, Markdown and ECSV, with the methods text as plain
text and LaTeX."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QFileDialog, QPushButton

from ..exoplanets import methods_text, prior_table, report
from .messages import translate as message

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("ExoplanetsPage", "…") calls


def add(page):
    """The button in the Results stage, enabled once a fit is shown (File → Export mirrors it)."""
    page.tables_button = QPushButton(translate("ExoplanetsPage", "Tables for a paper…"), page)
    page.tables_button.setToolTip(
        translate(
            "ExoplanetsPage",
            "Parameter and prior tables as LaTeX (A&A, AASTeX), Markdown and ECSV, and the methods text",
        )
    )
    page.tables_button.setEnabled(False)
    page.tables_button.clicked.connect(lambda: save(page))
    page.stage_done.connect(lambda key: key == "results" and page.tables_button.setEnabled(True))
    page.stage_boxes["results"].layout().addWidget(page.tables_button)


def texts(out):
    """{file name: text} of both tables and the methods text."""
    rows, priors = report.fit_rows(out), out.get("priors", [])
    files = {}
    for stem, mod, data in (("parameters", report, rows), ("priors", prior_table, priors)):
        files |= {f"{stem}.tex": mod.latex(data, "aa"), f"{stem}_aastex.tex": mod.latex(data, "aastex"),
                  f"{stem}.md": mod.markdown(data), f"{stem}.ecsv": mod.ecsv(data)}  # fmt: skip
    return files | {"methods.txt": methods_text.methods(out), "methods.tex": methods_text.methods(out, tex=True)}


def save(page, folder=None):
    out = page.fits.get(page.current)
    if out is None:
        page.result.setText(translate("ExoplanetsPage", "Fit the transit first."))
        return None
    folder = folder or QFileDialog.getExistingDirectory(page, translate("ExoplanetsPage", "Folder for the tables"))
    if not folder:
        return None
    try:
        for name, text in texts(out).items():
            (Path(folder) / name).write_text(text + "\n", encoding="utf-8")
    except (OSError, ValueError) as e:
        page.result.setText(message(e))
        return None
    page.result.setText(translate("ExoplanetsPage", "Saved {name}").format(name=folder))
    return folder
