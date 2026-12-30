from test_htg_api import grid


import pytest


@pytest.mark.parametrize("bad", [dict(version=99),dict(frozen=-1),dict(columns=["a","a"]),
    dict(filters={"amount":["bad","3"]}),dict(widths={"name":-1}),dict(operations={"code":"bad"})])
def test_invalid_state_is_atomic(grid,bad):
    previous = grid.save_state()
    state = dict(previous,**bad)
    assert not grid.validate_state(state)
    with pytest.raises(ValueError):
        grid.restore_state(state)
    assert grid.save_state() == previous
