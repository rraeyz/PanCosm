"""OC-8: a fit logged in the open project (step timeseries.oc_fit, which stores oc_models.to_dict with the thinned
chain) reopened in the O−C window without sampling again: File → "Open a saved fit…" lists the project's done fits;
the chosen one fills the minima, the ephemeris and the model, and its plots, Parameters and Corner are redrawn."""

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QInputDialog

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("OcWindow", "…") calls


def saved_fits(project):
    """The project's finished O−C fits, newest first (no results read: the chosen one is read by id)."""
    if project is None:
        return []
    return [r for r in reversed(project.runs("timeseries.oc_fit", full=False)) if r["status"] == "done"]


def reopen(page, run):
    """Show a logged run (with its inputs and outputs) as if it had just been fitted."""
    from ..timeseries.ephemeris import parse_minima
    from ..timeseries.oc_models import from_dict

    params, text = run["params"], run["inputs"]["minima"]
    page.text.setPlainText(text)
    page.t0.setText(repr(params["t0"]))
    page.period.setText(repr(params["period"]))
    (page.ltte if params["model"] == "ltte" else page.apsidal).setChecked(True)
    if params.get("mcmc_steps"):
        page.mcmc_steps.setValue(params["mcmc_steps"])  # the caption of the results states it
    return page.show_fit(from_dict(run["outputs"]["fit"]), parse_minima(text))


def open_saved(page, main):
    runs = saved_fits(main.engine.project)
    if not runs:
        page.result.setText(translate("OcWindow", "The open project has no finished third-body or apsidal fit."))
        return None
    labels = [
        translate("OcWindow", "{started} — {model}, {steps} MCMC steps").format(
            started=r["started"], model=r["params"]["model"], steps=r["params"].get("mcmc_steps", 0)
        )
        for r in runs
    ]
    label, ok = QInputDialog.getItem(
        page, translate("OcWindow", "Open a saved fit"), translate("OcWindow", "Fit"), labels, 0, False
    )
    if not ok:
        return None
    return reopen(page, main.engine.project.run(runs[labels.index(label)]["id"]))


def saved_fit_action(win, page, main):
    act = QAction(translate("OcWindow", "Open a saved fit…"), win)
    act.setToolTip(
        translate("OcWindow", "Show a fit kept in the project's log again, with its corner, without sampling")
    )
    act.triggered.connect(lambda: open_saved(page, main))
    page.saved_fit_action = act
    return act
