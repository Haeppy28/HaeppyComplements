from test_htg_editing import editable


import pytest


@pytest.mark.parametrize("value",[-1,101,None,"abc"])
def test_reject(editable,value):
    g = editable
    assert not g.set_cell_value("a","share",value)
    assert g.cell_error("a","share")
    assert g.current_value("a","share")==20
    assert not g.has_changes()
    assert not g.accept_changes()
    g.revert_cell("a","share")
    assert not g.has_errors()


def test_custom(editable):
    g = editable
    g.column_def("share").validator = lambda value,row: "Excede" if value>60 else None
    assert not g.set_cell_value("a","share",80)
    assert g.cell_error("a","share").message=="Excede"
    assert g.set_cell_value("a","share",59)
    assert g.validate_all()


def test_row_rule(editable):
    g = editable
    g.set_row_validator(lambda n: n.data["share"]>=n.data["amount"])
    g.set_cell_value("c","amount",75)
    assert g.get_errors()[0].code=="row"
    g.revert_node("c")
    assert not g.has_errors()
