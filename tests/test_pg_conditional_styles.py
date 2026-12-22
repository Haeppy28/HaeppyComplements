import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QStyle, QStyleOptionViewItem

from haeppycomplements.powergrid import ColumnDef, ConditionalRule, ConditionalStyle, PowerGrid


def test_priority_ties_and_stop(qapp):
    styles = [ConditionalStyle(bold=True, foreground="red", underline=True),
              ConditionalStyle(bold=False, background="blue"),
              ConditionalStyle(background="yellow", italic=True, strikeout=True)]
    rules = [ConditionalRule(str(i), "v", "lt", 0, style, priority=int(i > 0))
             for i, style in enumerate(styles)]
    g = PowerGrid([ColumnDef("v")], [[-1]], conditional_rules=rules)
    assert [r.name for r in g.matched_rules(0, "v")] == ["1", "2", "0"]
    assert g._conditional.resolve(g.model, 0, 0) == ConditionalStyle(
        "red", "blue", bold=False, italic=True, underline=True, strikeout=True)
    g.update_rule("1", stop_if_true=True)
    assert g.matched_rules(0, "v") == [g.get_rule("1")]
    assert g._conditional.resolve(g.model, 0, 0) == styles[1]


def draw(g, selected=False, col=0):
    opt = QStyleOptionViewItem()
    opt.initFrom(g.table_view)
    opt.widget = g.table_view
    if selected:
        opt.state |= QStyle.StateFlag.State_Selected
    image = QImage(160, 36, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    opt.rect = image.rect()
    painter = QPainter(image)
    try:
        g.table_view.itemDelegate().paint(painter, opt, g.proxy.index(0, col))
    finally:
        painter.end()
    return image.pixelColor(8, 5).name()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_paint_theme_and_selection(qapp, theme):
    g = PowerGrid([ColumnDef("v", background="#00ff00"), ColumnDef("flag", type="checkbox"),
                   ColumnDef("status", type="badge", badges={"OK": "success"})],
                  [[2, True, "OK"]], style=theme)
    g.add_rule(ConditionalRule("r", "v", "gt", 0, style=ConditionalStyle(
        foreground="#ffff00", background="#123456", italic=True), target="row"))
    for col in range(3):
        assert draw(g, col=col) == "#123456"
        assert draw(g, selected=True, col=col) != "#123456"
    g.update_rule("r", style=ConditionalStyle(bold=True))
    assert draw(g) == "#00ff00"
    g.clear_rules()
    assert not g.matched_rules(0, "v")
