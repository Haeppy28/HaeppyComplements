from test_htg_api import grid
from haeppycomplements.haeppytreegrid import ConditionalRule, ConditionalStyle


def test_merge(grid):
    grid.set_rules([ConditionalRule("first","amount","lt",0,ConditionalStyle("red"),priority=5),
                    ConditionalRule("second","amount","lt",1,ConditionalStyle("blue","white",bold=True))])
    args = grid._rule_args(grid.get_node("102"),2)
    assert grid._conditional.resolve(*args) == ConditionalStyle("red","white",bold=True)
