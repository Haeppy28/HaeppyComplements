from test_htg_api import grid
from haeppycomplements.haeppytreegrid import ConditionalRule, TreeNode


def test_lazy_rules(grid):
    grid.set_nodes([TreeNode(str(i),str(i),data={"amount":i}) for i in range(10000)])
    seen = []
    grid.add_rule(ConditionalRule("check","amount","custom",condition=lambda v,row:seen.append(v)))
    grid.set_frozen_count(2)
    assert not seen
    grid.matched_rules("9999","amount")
    assert seen == [9999]
