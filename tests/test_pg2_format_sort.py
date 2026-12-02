"""es_CO formatting, typed sorting (empties last, stable) and the header click cycle."""
import datetime as dt

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.core.formatting import (
    format_date, format_datetime, format_number, parse_date_period, parse_datetime,
    parse_number,
)

from pg_helpers import pump


def test_number_formats_es_co():
    assert format_number(1500, "#,##0.00") == "1.500,00"
    assert format_number(1234567.891, "#,##0.00") == "1.234.567,89"
    assert format_number(1500, "#,##0") == "1.500"
    assert format_number(1500.4, "$#,##0") == "$1.500"
    assert format_number(0.125, "0.0%") == "12,5%"
    assert format_number(-1500.5, "#,##0.00") == "-1.500,50"
    assert format_number(-0.001, "#,##0.00") == "0,00"
    assert format_number(7, None) == "7,00"
    assert format_number(1500, "0.00") == "1500,00"
    assert format_number(2.5, "#,##0.0 'kg'") == "2,5 kg"


def test_parse_number_variants():
    for text in ("1.500,5", "1500,5", "1500.5", "1,500.5", "$1.500,5"):
        assert parse_number(text) == 1500.5, text
    assert parse_number("$1.500") == 1500.0
    assert parse_number("-2.000") == -2000.0
    assert parse_number("1.234.567") == 1234567.0
    assert parse_number("abc") is None and parse_number("") is None


def test_datetime_display_p_m():
    assert format_datetime(dt.datetime(2026, 12, 2, 15, 5)) == "02/12/2026 3:05 p. m."
    assert format_datetime(dt.datetime(2026, 12, 2, 9, 12)) == "02/12/2026 9:12 a. m."
    assert format_datetime(dt.datetime(2026, 12, 2, 0, 0)) == "02/12/2026 12:00 a. m."
    assert format_datetime(dt.datetime(2026, 12, 2, 12, 30)) == "02/12/2026 12:30 p. m."
    assert format_date(dt.date(2026, 1, 5)) == "05/01/2026"
    assert format_datetime(dt.datetime(2026, 12, 2, 15, 5), "yyyy-MM-dd HH:mm") == "2026-12-02 15:05"


def test_date_parsing_strings():
    assert parse_datetime("02/12/2026 3:05 p. m.", "dd/MM/yyyy h:mm a") == dt.datetime(2026, 12, 2, 15, 5)
    assert parse_datetime("2/12/2026") == dt.datetime(2026, 12, 2)
    assert parse_datetime("2026-12-02 15:05:09") == dt.datetime(2026, 12, 2, 15, 5, 9)
    assert parse_datetime("31/02/2026") is None
    assert parse_date_period("2026")[1] - parse_date_period("2026")[0] == 364
    assert parse_date_period("02/2026") == (dt.date(2026, 2, 1).toordinal(),
                                            dt.date(2026, 2, 28).toordinal())
    assert parse_date_period("zz") is None


def test_unparseable_strings_are_shown_as_is(qapp):
    g = PowerGrid([ColumnDef("d", type="datetime"), ColumnDef("n", type="number")],
                  [{"d": "Nunca", "n": "n/a"}])
    assert g.model.display_text(0, 0) == "Nunca"
    assert g.model.display_text(0, 1) == "n/a"


def test_display_uses_format_in_cells(qapp):
    g = PowerGrid([ColumnDef("n", type="number", format="$#,##0")],
                  [{"n": 1500.4}, {"n": None}])
    assert g.model.display_text(0, 0) == "$1.500"
    assert g.model.display_text(1, 0) == ""


def _grid(values, ctype="number"):
    return PowerGrid([ColumnDef("v", "V", type=ctype), ColumnDef("i", "I", type="number")],
                     [{"v": v, "i": i} for i, v in enumerate(values)])


def _order(g):
    return [r["v"] for r in g.visible_rows()]


def test_numbers_sort_by_value_with_empties_last_both_directions(qapp):
    g = _grid([10, 9, 100, None, 2])
    g.sort_by("v", "asc")
    assert _order(g) == [2, 9, 10, 100, None]
    g.sort_by("v", "desc")
    assert _order(g) == [100, 10, 9, 2, None]
    g.sort_by("v", None)
    assert _order(g) == [10, 9, 100, None, 2]
    assert g.sort_state() is None


def test_dates_sort_by_value_and_datetimes(qapp):
    D = dt.date
    g = _grid([D(2026, 12, 1), D(2025, 1, 31), None, D(2026, 2, 1)], "date")
    g.sort_by("v", "asc")
    assert _order(g) == [D(2025, 1, 31), D(2026, 2, 1), D(2026, 12, 1), None]
    g.sort_by("v", "desc")
    assert _order(g) == [D(2026, 12, 1), D(2026, 2, 1), D(2025, 1, 31), None]
    T = dt.datetime
    g2 = _grid([T(2026, 1, 1, 15, 0), T(2026, 1, 1, 9, 0), T(2025, 12, 31, 23, 0)], "datetime")
    g2.sort_by("v", "asc")
    assert _order(g2) == [T(2025, 12, 31, 23, 0), T(2026, 1, 1, 9, 0), T(2026, 1, 1, 15, 0)]


def test_text_sort_is_accent_insensitive_and_stable(qapp):
    g = PowerGrid([ColumnDef("v", type="text"), ColumnDef("i", type="number")],
                  [{"v": "b", "i": 0}, {"v": "Á", "i": 1}, {"v": "a", "i": 2},
                   {"v": "", "i": 3}, {"v": "B", "i": 4}])
    g.sort_by("v", "asc")
    assert [r["i"] for r in g.visible_rows()] == [1, 2, 0, 4, 3]   # equal keys keep order
    g.sort_by("v", "desc")
    assert [r["i"] for r in g.visible_rows()] == [0, 4, 1, 2, 3]   # stable, empty last


def test_checkbox_sorts_by_bool(qapp):
    g = PowerGrid([ColumnDef("c", type="checkbox")],
                  [{"c": True}, {"c": False}, {"c": True}])
    g.sort_by("c", "asc")
    assert [r["c"] for r in g.visible_rows()] == [False, True, True]


def test_header_click_cycles_asc_desc_none(qapp):
    g = _grid([3, 1, 2])
    g.resize(400, 200)
    g.show()
    pump(qapp)
    hdr = g.header
    pos = QPoint(hdr.sectionViewportPosition(0) + 20, 10)
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert g.sort_state() == ("v", "asc") and _order(g) == [1, 2, 3]
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert g.sort_state() == ("v", "desc") and _order(g) == [3, 2, 1]
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert g.sort_state() is None and _order(g) == [3, 1, 2]


def test_click_in_filter_tier_does_not_sort(qapp):
    g = _grid([3, 1, 2])
    g.resize(400, 200)
    g.show()
    pump(qapp)
    hdr = g.header
    # the 2 px strip between the editor and the section border belongs to the tier
    QTest.mouseClick(hdr.viewport(), Qt.MouseButton.LeftButton,
                     pos=QPoint(hdr.sectionViewportPosition(0) + 50, 33))
    assert g.sort_state() is None
