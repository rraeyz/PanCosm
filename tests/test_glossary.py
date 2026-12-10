"""ARC-18: astronomy terms keep their fixed Turkish translation (resources/i18n/glossary.toml)."""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
import translation_review  # noqa: E402

TS = """<?xml version="1.0" encoding="utf-8"?><!DOCTYPE TS><TS version="2.1" language="tr_TR"><context><name>X</name>
<message><source>Radial velocities of the stars</source><translation>Yıldızların radyal hızları</translation></message>
<message><source>Plate solving the frame</source><translation>Kareyi gök konumuna oturt</translation></message>
<message><source>e.g. isnan(airmass)</source><translation>ör. isnan(airmass)</translation></message>
<message><source>The light curves</source><translation>Işık eğrileri</translation></message>
<message><source>Flattened stars</source><translation>Basık yıldızlar</translation></message>
</context></TS>"""


def test_every_turkish_translation_uses_the_glossary():
    assert translation_review.glossary_problems("tr") == []


def test_the_check_finds_a_drifted_term_and_leaves_code_and_other_words(tmp_path, monkeypatch):
    shutil.copy(translation_review.I18N / "glossary.toml", tmp_path)
    (tmp_path / "app_tr.ts").write_text(TS, encoding="utf-8")
    monkeypatch.setattr(translation_review, "I18N", tmp_path)
    found = {term for _, _, term, _ in translation_review.glossary_problems("tr")}
    assert found == {"radial velocit*", "plate solv*"}  # Işık eğrileri: I lower-cased the Turkish way


def test_turkish_buttons_are_imperatives():
    """UI-18: a button says "Ölç", never "Ölçmek"."""
    assert translation_review.infinitives("tr") == []


def test_the_guides_glossary_uses_the_glossarys_terms():
    """UI-7 item 4: the guide's glossary chapter defines only terms of glossary.toml, and the Turkish chapter gives
    each with its fixed Turkish word ("**turkish** (english) — ...")."""
    import re
    import tomllib

    guide = Path(__file__).parents[1] / "src" / "astrowb" / "resources" / "guide"
    terms = tomllib.loads((translation_review.I18N / "glossary.toml").read_text(encoding="utf-8"))["tr"]

    def key(english):
        word = english.casefold()
        return next(
            (k for k in terms if k.casefold() == word or k.endswith("*") and word.startswith(k[:-1].casefold())), None
        )

    english = re.findall(r"^- \*\*(.+?)\*\* — ", (guide / "en" / "15-glossary.md").read_text("utf-8"), re.M)
    assert len(english) > 100 and all(key(e) for e in english), [e for e in english if not key(e)]
    turkish = re.findall(r"^- \*\*(.+?)\*\* \((.+?)\) — ", (guide / "tr" / "15-glossary.md").read_text("utf-8"), re.M)
    assert sorted(e for _t, e in turkish) == sorted(english)  # the same terms, entry by entry
    wrong = []
    for tr, en in turkish:
        word = tr.replace("I", "ı").replace("İ", "i").lower()  # Turkish lower case, as the .ts check does
        if not any(stem in word for stem in terms[key(en)]):
            wrong.append((en, tr))
    assert not wrong, wrong
