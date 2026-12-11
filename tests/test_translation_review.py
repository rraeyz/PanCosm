"""Spreadsheet review of the translations: export, corrections back, placeholders protected."""

import csv
import importlib.util
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("translation_review", ROOT / "tools" / "translation_review.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_export_and_import_corrections(tmp_path):
    tool = _tool()
    for lang in ("de", "tr"):
        shutil.copy(tool.I18N / f"app_{lang}.ts", tmp_path)
    tool.I18N = tmp_path
    out = tmp_path / "review.csv"
    tool.export("de", out)
    rows = list(csv.DictReader(open(out, encoding="utf-8-sig")))
    assert len(rows) > 1000 and set(tool.FIELDS) == set(rows[0])
    plain = next(r for r in rows if r["english"] == "Visual binary orbit")
    assert plain["current"] == "Bahn eines visuellen Doppelsterns" and plain["turkish"]
    braces = next(r for r in rows if r["english"] == "{n} orders traced.")
    plain["corrected"], braces["corrected"] = "Visuelle Doppelsternbahn", "Ordnungen verfolgt."  # {n} lost
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, tool.FIELDS)
        w.writeheader()
        w.writerows(rows)
    changed, refused = tool.apply("de", out)
    assert changed == 1 and len(refused) == 1 and "placeholders" in refused[0][1]
    got = {m.findtext("source"): m.findtext("translation") for m in ET.parse(tmp_path / "app_de.ts").iter("message")}
    assert got["Visual binary orbit"] == "Visuelle Doppelsternbahn"
    assert got["{n} orders traced."] == "{n} Ordnungen verfolgt."  # refused: left as it was


def test_every_translate_call_is_read_by_lupdate():
    # pyside6-lupdate skips translate('…') written with single quotes (inside f-strings): the text stays English
    found = []
    for path in (ROOT / "src").rglob("*.py"):
        lines = path.read_text(encoding="utf-8").splitlines()
        found += [f"{path.relative_to(ROOT)}:{n}" for n, line in enumerate(lines, 1) if "translate('" in line]
    assert not found, found


def test_every_translate_call_names_its_context_literally():
    """lupdate reads only translate("Context", "text"): a context held in a variable left 27 texts out of the .ts
    files, so they showed in English in every language (the Exoplanets window's plot, Mid-times tab)."""
    import re

    src = ROOT / "src" / "astrowb"
    variable = re.compile(r"\btranslate\(\s*[A-Za-z_]\w*\s*,\s*[\"']")
    found = [f"{p.relative_to(src)}: {m.group(0)}" for p in src.rglob("*.py")
             for m in variable.finditer(p.read_text(encoding="utf-8"))]  # fmt: skip
    assert not found, found
