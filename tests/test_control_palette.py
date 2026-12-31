import pytest
from PySide6.QtGui import QColor
from haeppycomplements.powergrid.core.control_palette import resolve
from haeppycomplements.powergrid.core.theme import load_style
from haeppycomplements.powergrid import PowerGrid, ColumnDef


@pytest.mark.parametrize("style", ["light", "dark"])
@pytest.mark.parametrize("accent,ink", [("#08765d","#ffffff"), ("#ffdf36","#000000")])
def test_derive(style, accent, ink):
    base = load_style(style)[1]
    result = resolve(base, {"accent":accent})
    assert result["filter_check_mark"] == result["accent_text"] == ink
    assert result["filter_indicator"] == result["summary_calculation"] == accent
    assert result["selection_bg"] == result["filter_indicator_bg"] == result["accent_soft"]
    assert result["accent_soft"] not in (accent, base["accent_soft"], base["surface"])
    assert QColor(result["accent_soft"]).isValid()
    assert "filter_check_mark" not in base


def test_custom_qss_and_precedence(qtbot, tmp_path):
    path = tmp_path / "company.qss"
    path.write_text("@extends light;\n@define accent #094523;\n@define accent_soft #ecfff2;\n"
                    "@define filter_indicator #111111;\n",encoding="utf8")
    grid = PowerGrid([ColumnDef("a")], style=str(path))
    qtbot.addWidget(grid)
    grid.set_tokens({"accent":"#aa0055","input_border":"#445566"})
    colors = grid.tokens()
    assert colors["filter_indicator"] == "#111111"
    assert colors["filter_indicator_bg"] == "#ecfff2"
    assert colors["popup_input_border"] == "#445566"
    assert colors["filter_check_bg"] == "#aa0055"
    grid.set_style("dark")
    assert grid.tokens()["filter_indicator"] == "#aa0055"
