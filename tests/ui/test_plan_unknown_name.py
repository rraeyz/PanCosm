"""An unknown target name in Planning turns the name field red, and the red goes as soon as the text changes."""

from PySide6.QtWidgets import QLineEdit

from astrowb.ui.kit.fields import mark_wrong


def test_a_refused_name_is_red_until_the_text_changes(qtbot):
    edit = QLineEdit()
    qtbot.addWidget(edit)
    edit.setToolTip("A star name")
    edit.setText("betelguese")
    mark_wrong(edit, "SIMBAD does not know 'betelguese'")
    assert edit.property("invalid") and "betelguese" in edit.toolTip() and edit.styleSheet()
    edit.setText("betelgeuse")
    assert not edit.property("invalid") and edit.toolTip() == "A star name" and not edit.styleSheet()
    mark_wrong(edit, "again")  # refused twice: the first tooltip is kept, and one edit still clears it
    mark_wrong(edit, "again")
    edit.setText("x")
    assert not edit.property("invalid") and edit.toolTip() == "A star name"
