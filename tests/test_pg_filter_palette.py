import pytest
from PySide6.QtGui import QColor
from test_summary_calculations import budget


def contains(icon, color):
    # Inspect native pixels before Qt resamples thin strokes for display.
    size = icon.availableSizes()[0]
    image = icon.pixmap(size).toImage()
    return any(image.pixelColor(x,y) == QColor(color)
               for x in range(image.width()) for y in range(image.height()))


@pytest.mark.parametrize("col", [0,4])
def test_check_states(budget, col):
    budget.set_tokens({"accent":"#773fc1", "filter_check_bg":"#12583b",
                       "filter_check_mark":"#fff234", "input_bg":"#f4fff8"})
    panel = budget.build_value_filter_menu(col)
    unchecked, checked, mixed = panel.items.itemDelegate().checks
    assert contains(unchecked,"#f4fff8")
    for icon in [checked, mixed, panel.master.icon()]:
        assert contains(icon,"#12583b")
        assert contains(icon,"#fff234")


def test_header_paints_active_funnel(budget,qtbot):
    budget.resize(980,450)
    budget.show()
    budget.build_value_filter_menu(0).valueFilterChanged.emit(0,["Sur"])
    budget.set_filters_visible(False)
    budget.set_tokens({"filter_indicator":"#850432","filter_indicator_bg":"#ffdfbe"})
    h = getattr(budget,"left",budget._header)
    qtbot.wait(35)
    image = h.viewport().grab().toImage()
    pixels = {image.pixelColor(x,y).name() for x in range(image.width())
              for y in range(min(image.height(),32))}
    assert "#ffdfbe" in pixels
    # The funnel stroke is antialiased against its pale background.
    expected = QColor("#850432").getRgb()
    assert any(max(abs(a-b) for a,b in zip(QColor(px).getRgb(),expected)) <= 3
               for px in pixels)
