"""ARC-17 accept: a step's failure is redone from the problem report alone (its step, inputs, settings and the
program's version) and the same files in data/."""

import json
import shutil
import time
import zipfile
from pathlib import Path

import pytest

from astrowb import __version__
from astrowb.engine import steps
from astrowb.engine.core import Engine
from astrowb.engine.project import Project
from astrowb.engine.tasks import TaskQueue
from astrowb.settings import Settings
from astrowb.ui.report import report_dialog

DATA = Path(__file__).resolve().parents[1] / "data"


def _from_data(value):
    """The report's file names back to the files of the same name in data/ (anything else as it is)."""
    if isinstance(value, list):
        return [_from_data(v) for v in value]
    found = sorted(DATA.rglob(value)) if isinstance(value, str) and "." in value else []
    return str(found[0]) if len(found) == 1 else value


def test_a_failed_step_is_redone_from_the_report_alone(qtbot, tmp_path, monkeypatch):
    own = tmp_path / "Ayşe Gözlemci" / "nights"  # a personal folder: the report names the file only
    own.mkdir(parents=True)
    source = shutil.copy(DATA / "calibration" / "palomar-lfc" / "observing_log.csv", own)
    settings = Settings(tmp_path / "cfg")
    queue = TaskQueue(max_workers=1)
    try:
        with Project(tmp_path / "p.astroproj") as project:
            engine = Engine(project, queue)
            task = engine.run_step("timeseries.read_light_curve", {"lc_file": str(source)}, {})
            with pytest.raises(Exception):  # noqa: B017 (the task's failure, whatever its wrapper)
                task.result()
            end = time.monotonic() + 10
            while project.runs()[-1]["status"] != "failed" and time.monotonic() < end:
                time.sleep(0.05)  # the run is recorded by the queue's monitor thread
            recorded = project.runs()[-1]["error"].strip().splitlines()[-1]
            monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.information", lambda *a: None)
            path = report_dialog(None, settings, engine, tmp_path / "report.zip")
    finally:
        queue.shutdown()
    with zipfile.ZipFile(path) as z:
        text = "".join(z.read(n).decode() for n in z.namelist())
        run = json.loads(z.read("last_steps.json"))[-1]
        system = z.read("system.txt").decode()
    assert "Ayşe" not in json.dumps(run, ensure_ascii=False) and "Ay\\u015fe" not in text  # nor in the error
    assert f"application {__version__}\n" in system  # the version to redo it with
    # redo it from the zip alone: its step, its inputs (files found by name in data/), its settings
    inputs = {k: _from_data(v) for k, v in run["inputs"].items()}
    assert run["status"] == "failed" and inputs["lc_file"] != run["inputs"]["lc_file"]
    with pytest.raises(ValueError) as again:
        steps.execute(run["step"], inputs, run["params"], None)
    kind, message = recorded.split(": ", 1)
    assert type(again.value).__name__ == kind
    assert str(again.value).replace(inputs["lc_file"], "x") == message.replace(str(source), "x")
    assert run["error"].strip().splitlines()[-1] == f"{kind}: {message.replace(str(source), 'observing_log.csv')}"
