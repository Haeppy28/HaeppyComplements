"""Filter operators: text, ';' multi-value logic, typed numbers and dates."""
import datetime as dt

import pytest

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.core.filters import (
    INVALID_BETWEEN_TIP, OPERATORS, compile_filter, fold, split_values,
)

NAMES = ["Juan Pérez", "Laura Rodríguez", "Carlos Martínez", "Ana García",
         "Martín López", ""]


@pytest.fixture
def text_grid(qapp):
    rows = [{"name": n} for n in NAMES]
    return PowerGrid([ColumnDef("name", "Nombre")], rows, debounce_ms=10)


def names(g):
    return [r["name"] for r in g.visible_rows()]


def test_operator_table_matches_spec():
    assert [o[0] for o in OPERATORS] == [
        "contains", "not_contains", "starts", "ends", "not_starts", "not_ends",
        "eq", "ne", "gt", "ge", "lt", "le", "between"]
    assert [o[1] for o in OPERATORS] == ["≈", "!≈", "a…", "…a", "!a…", "!…a",
                                         "=", "≠", ">", "≥", "<", "≤", "[ ]"]
    assert OPERATORS[0][2] == "Contiene" and OPERATORS[-1][2] == "Está entre"


@pytest.mark.parametrize("op,text,expected", [
    ("contains", "perez", ["Juan Pérez"]),
    ("not_contains", "ez", ["Ana García", ""]),
    ("starts", "ma", ["Martín López"]),
    ("ends", "ez", ["Juan Pérez", "Laura Rodríguez", "Carlos Martínez", "Martín López"]),
    ("not_starts", "ma", ["Juan Pérez", "Laura Rodríguez", "Carlos Martínez",
                          "Ana García", ""]),
    ("not_ends", "ez", ["Ana García", ""]),
    ("eq", "ana garcia", ["Ana García"]),
    ("ne", "ana garcia", ["Juan Pérez", "Laura Rodríguez", "Carlos Martínez",
                          "Martín López", ""]),
    ("gt", "juan", ["Juan Pérez", "Laura Rodríguez", "Martín López"]),
    ("ge", "juan perez", ["Juan Pérez", "Laura Rodríguez", "Martín López"]),
    ("lt", "carlos martinez", ["Ana García"]),
    ("le", "carlos martinez", ["Carlos Martínez", "Ana García"]),
    ("between", "ana; juan", ["Carlos Martínez", "Ana García"]),
    ("between", "juan; ana", ["Carlos Martínez", "Ana García"]),
])
def test_every_operator_on_text(text_grid, op, text, expected):
    text_grid.set_filter("name", op, text)
    assert names(text_grid) == expected


def test_semicolon_or_for_positive_and_exclusion_for_negative(text_grid):
    text_grid.set_filter("name", "contains", "juan; laura")
    assert names(text_grid) == ["Juan Pérez", "Laura Rodríguez"]
    text_grid.set_filter("name", "not_contains", "Juan; Laura")
    assert names(text_grid) == ["Carlos Martínez", "Ana García", "Martín López", ""]
    # blanks and empty parts are ignored
    text_grid.set_filter("name", "contains", " juan ;; ; ")
    assert names(text_grid) == ["Juan Pérez"]
    assert split_values(" a ;; b; ") == ["a", "b"]


def test_accent_and_case_insensitive(text_grid):
    text_grid.set_filter("name", "contains", "MARTIN")
    assert names(text_grid) == ["Carlos Martínez", "Martín López"]
    assert fold("Martín") == "martin" and fold("ÑANDÚ") == "nandu"


def test_empty_cells_never_match_positive_but_survive_negative(text_grid):
    text_grid.set_filter("name", "starts", "a")
    assert "" not in names(text_grid)
    text_grid.set_filter("name", "not_starts", "zzz")
    assert "" in names(text_grid)
    text_grid.set_filter("name", "contains", "")
    assert len(names(text_grid)) == len(NAMES)


@pytest.fixture
def num_grid(qapp):
    vals = [1500.5, 2000.0, 750.0, 12345.0, None]
    return PowerGrid([ColumnDef("v", "Valor", type="number")], [{"v": v} for v in vals],
                     debounce_ms=10)


def nums(g):
    return [r["v"] for r in g.visible_rows()]


@pytest.mark.parametrize("text", ["1.500,5", "1500,5", "1500.5", "1,500.5", "$1.500,5"])
def test_numbers_accept_colombian_and_english_input(num_grid, text):
    num_grid.set_filter("v", "ge", text)
    assert nums(num_grid) == [1500.5, 2000.0, 12345.0]


def test_number_operators(num_grid):
    num_grid.set_filter("v", "ge", "$1.500")
    assert nums(num_grid) == [1500.5, 2000.0, 12345.0]
    num_grid.set_filter("v", "eq", "2.000")
    assert nums(num_grid) == [2000.0]
    num_grid.set_filter("v", "ne", "2000")
    assert nums(num_grid) == [1500.5, 750.0, 12345.0, None]
    num_grid.set_filter("v", "between", "700; 1600")
    assert nums(num_grid) == [1500.5, 750.0]
    num_grid.set_filter("v", "between", "1600; 700")
    assert nums(num_grid) == [1500.5, 750.0]
    num_grid.set_filter("v", "lt", "1000; 13000")  # any value
    assert nums(num_grid) == [1500.5, 2000.0, 750.0, 12345.0]
    # text operators use the displayed text
    num_grid.set_filter("v", "contains", "1.500")
    assert nums(num_grid) == [1500.5]
    # an unparseable value matches nothing (positive) / excludes nothing (negative)
    num_grid.set_filter("v", "gt", "abc")
    assert nums(num_grid) == []
    num_grid.set_filter("v", "ne", "abc")
    assert len(nums(num_grid)) == 5


@pytest.fixture
def date_grid(qapp):
    D = dt.date
    vals = [D(2025, 12, 31), D(2026, 1, 1), D(2026, 3, 15), D(2026, 12, 31),
            D(2027, 1, 1), None]
    return PowerGrid([ColumnDef("d", "Fecha", type="date")], [{"d": v} for v in vals],
                     debounce_ms=10)


def dates(g):
    return [r["d"] for r in g.visible_rows()]


def test_date_full_month_and_year_values(date_grid):
    D = dt.date
    g = date_grid
    g.set_filter("d", "eq", "2026")
    assert dates(g) == [D(2026, 1, 1), D(2026, 3, 15), D(2026, 12, 31)]
    g.set_filter("d", "gt", "2026")
    assert dates(g) == [D(2027, 1, 1)]
    g.set_filter("d", "ge", "2026")
    assert dates(g) == [D(2026, 1, 1), D(2026, 3, 15), D(2026, 12, 31), D(2027, 1, 1)]
    g.set_filter("d", "lt", "2026")
    assert dates(g) == [D(2025, 12, 31)]
    g.set_filter("d", "le", "2026")
    assert dates(g) == [D(2025, 12, 31), D(2026, 1, 1), D(2026, 3, 15), D(2026, 12, 31)]
    g.set_filter("d", "between", "2026; 2027")
    assert dates(g) == [D(2026, 1, 1), D(2026, 3, 15), D(2026, 12, 31), D(2027, 1, 1)]
    g.set_filter("d", "between", "03/2026; 05/2026")
    assert dates(g) == [D(2026, 3, 15)]
    for text in ("15/03/2026", "15/3/2026", "2026-03-15", "03/2026"):
        g.set_filter("d", "eq", text)
        assert dates(g) == [D(2026, 3, 15)], text
    g.set_filter("d", "ne", "2026")
    assert dates(g) == [D(2025, 12, 31), D(2027, 1, 1), None]
    g.set_filter("d", "ge", "no es fecha")
    assert dates(g) == []


def test_datetime_compares_by_date(qapp):
    D = dt.datetime
    rows = [{"t": D(2026, 12, 2, 9, 0)}, {"t": D(2026, 12, 2, 23, 59)}, {"t": D(2026, 12, 3, 0, 1)}]
    g = PowerGrid([ColumnDef("t", "Hora", type="datetime")], rows, debounce_ms=10)
    g.set_filter("t", "eq", "02/12/2026")
    assert len(g.visible_rows()) == 2
    g.set_filter("t", "between", "02/12/2026; 03/12/2026")
    assert len(g.visible_rows()) == 3


def test_between_needs_two_values(date_grid):
    g = date_grid
    editor = g.header.editor(0)
    g.set_filter("d", "between", "2026")
    assert len(g.visible_rows()) == 6            # inactive: everything passes
    assert editor.property("invalid") is True
    assert editor.toolTip() == INVALID_BETWEEN_TIP
    g.set_filter("d", "between", "2026; 2027; 2028")
    assert len(g.visible_rows()) == 6 and editor.property("invalid") is True
    g.set_filter("d", "between", "2026; 2027")
    assert editor.property("invalid") is False and editor.toolTip() == ""
    assert len(g.visible_rows()) == 4


def test_compile_filter_flags():
    cf = compile_filter("between", "1", "number")
    assert cf.invalid and not cf.active
    cf = compile_filter("contains", "", "text")
    assert not cf.invalid and not cf.active
    cf = compile_filter(">=", "5", "number")     # legacy spelling
    assert cf.operator == "ge" and cf.active
    with pytest.raises(ValueError):
        compile_filter("nope", "x", "text")
