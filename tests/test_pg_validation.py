import pytest
from haeppycomplements.powergrid import ColumnDef, PowerGrid, ValidationError


@pytest.mark.parametrize("value,code", [
    ("", "required"), ("x", "type"), (float("inf"), "type"), (-1, "minimum"), (1.1, "maximum"),
])
def test_invalid_attempt_is_not_a_change(qapp, value, code):
    g = PowerGrid([ColumnDef("rate", "Comisión", type="number", required=True,
                             minimum=0, maximum=1, editable=True, error_message="Revisar")],
                  [[.04]], track_changes=True)
    idx = g.model.index(0, 0)
    assert not g.model.setData(idx, value)
    assert g.cell_error(0, "rate") == ValidationError(0, "rate", value, code, "Revisar")
    assert not g.validate_all()
    assert g.current_value(0, "rate") == .04
    assert not g.has_changes()
    assert g.model.setData(idx, 0)
    assert not g.has_errors()
    assert g.validate_cell(0, "rate")


def test_deferred_validation_includes_hidden_rows(qapp):
    g = PowerGrid([ColumnDef("name", "Nombre", required=True, max_length=4, editable=True)],
                  [["Ana"], [""]], validate_on_edit=False)
    assert g.model.setData(g.model.index(0, 0), "Isabel")
    assert not g.has_errors()
    g.set_filter("name", "contains", "Isa")
    assert not g.validate_all()
    assert [e.code for e in g.get_errors()] == ["max_length", "required"]
    assert not g.validate_row(1)
    g.clear_errors()
    assert not g.has_errors()


def test_custom_rule_with_candidate_and_sibling(qapp):
    def rule(v, row):
        assert v == row["amount"]
        if v > row["salary"]:
            return "Excede salario"

    g = PowerGrid([ColumnDef("salary", "Salario"),
                   ColumnDef("amount", "Monto", type="number", validator=rule, editable=True)],
                  [[100, 5]])
    assert not g.model.setData(g.model.index(0, 1), "101")
    assert g.cell_error(0, "amount").message == "Excede salario"
    g.revert_cell(0, "amount")
    assert not g.has_errors()


def test_date_limit_with_string_storage(qapp):
    from datetime import date
    g = PowerGrid([ColumnDef("d", "Fecha", type="date", minimum=date(2026, 1, 1),
                             editable=True)], [["01/02/2026"]], track_changes=True)
    assert g.validate_all()
    assert not g.model.setData(g.model.index(0, 0), date(2025, 1, 1))
    assert g.cell_error(0, "d").code == "minimum"


def test_empty_invalid_number_is_not_accepted_on_recheck(qapp):
    g = PowerGrid([ColumnDef("v", "Valor", type="number", editable=True)], [[1]])
    assert not g.model.setData(g.model.index(0, 0), "")
    assert not g.validate_all()
    assert g.current_value(0, "v") == 1
