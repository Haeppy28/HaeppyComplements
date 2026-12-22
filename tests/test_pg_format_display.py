from haeppycomplements.powergrid import ColumnDef, PowerGrid
import pytest


def test_preserve_and_priority(qapp):
    cols = [ColumnDef("id", is_key=True),
            ColumnDef("v", type="number", preserve_display=True),
            ColumnDef("f", type="number", preserve_display=True, display_formatter=lambda v: f"{v:.1f}")]
    g = PowerGrid(cols, [[42, "  (200.00) ", "1,500.50"]])
    assert g.display_value(42, "v") == g.current_value(42, "v") == "  (200.00) "
    assert g.display_value(42, "f") == "1500.5"
    assert g.interpreted_value(42, "v") == g.sort_value(42, "v") == -200
    g.copy_table()
    assert "  (200.00) " in qapp.clipboard().text()


@pytest.mark.parametrize("name", ["preserve_display", "sort_key", "display_formatter", "value_parser"])
def test_invalid_configuration(name):
    with pytest.raises(TypeError):
        ColumnDef("v", **{name: "unsupported"})


@pytest.mark.parametrize("op", ["display_formatter", "sort_key", "value_parser"])
def test_failing_callback(qapp, op):
    def broken(v):
        raise ValueError("fallo")
    g = PowerGrid([ColumnDef("id", is_key=True), ColumnDef("v", **{op: broken})])
    errors = []
    g.formattingError.connect(lambda *args: errors.append(args))
    g.set_rows([[7, "ABC"]])
    assert errors == [(7, "v", op, "fallo")]
    assert g.display_value(7, "v") == "ABC"
