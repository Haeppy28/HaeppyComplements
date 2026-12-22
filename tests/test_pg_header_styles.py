import pytest
from haeppycomplements.powergrid import ColumnDef, HeaderConfig, HeaderGroup, HeaderStyle, PowerGrid


def test_theme_and_style_precedence(qapp):
    group = HeaderGroup("a", "A", ["x"], style=HeaderStyle(italic=True))
    config = HeaderConfig([group], styles={1: HeaderStyle(alignment="left", bold=True)})
    g = PowerGrid([ColumnDef("x")], header_config=config)
    g.show()
    qapp.processEvents()
    bands = g._header_bands
    for style, color in (("light", "#dceaff"), ("dark", "#223d62")):
        g.set_style(style)
        assert bands.grab().toImage().pixelColor(3, 3).name() == color
    g.set_header_style("a", HeaderStyle(background="#124578", bottom_border="red", italic=True))
    assert bands.engine.styles["a"].bold and bands.engine.styles["a"].italic
    image = bands.grab().toImage()
    assert image.pixelColor(2, 2).name() == "#124578"
    assert image.pixelColor(2, image.height() - 1).name() == "#ff0000"
    g.close()


@pytest.mark.parametrize("style", [HeaderStyle(background="not-a-color"),
                                   HeaderStyle(font_size=-1), HeaderStyle(alignment="up")])
def test_bad_style(qapp, style):
    g = PowerGrid([ColumnDef("x")], header_config=HeaderConfig([HeaderGroup("a", "A", ["x"])]))
    with pytest.raises(ValueError):
        g.set_header_style("a", style)
    assert g.get_header_group("a").style is None
