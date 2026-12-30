from test_htg_api import grid
import pytest


def test_independent_operations(grid):
    grid.set_summary("amount","min")
    assert grid.summary_value("amount")=="-5"
    assert grid.aggregation_value("root","amount")==17
    grid.set_aggregation("amount","avg")
    assert grid.aggregation_value("root","amount")==pytest.approx(17/3)
    assert grid.get_node("root").data=={}
    grid.set_aggregation("amount",None)
    assert grid.aggregation_value("root","amount") is None


def test_text_operations(grid):
    grid.set_aggregation("code","distinct")
    assert grid.aggregation_value("a","code")==2
    with pytest.raises(ValueError):
        grid.set_aggregation("code","sum")
