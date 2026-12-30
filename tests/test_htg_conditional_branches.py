from test_htg_api import grid
from haeppycomplements.haeppytreegrid import ConditionalRule


def test_subtotal(grid):
    rule = ConditionalRule("small","amount","lt",10,target="subtotal")
    grid.add_rule(rule)
    assert grid.matched_rules("b","amount") == [rule]
    assert not grid.matched_rules("201","amount")
    assert not grid.matched_rules("a","amount")
    grid.set_filter("amount","lt","0")
    assert grid.matched_rules("a","amount") == [rule]
