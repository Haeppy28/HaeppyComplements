from test_htg_api import grid
from haeppycomplements.haeppytreegrid import ConditionalRule


def test_priority_and_toggle(grid):
    rule = ConditionalRule("low", "amount", "lt", 0, target="row")
    grid.add_rule(rule)
    assert grid.matched_rules("102", "name") == [rule]
    grid.add_rule(ConditionalRule("stop", "amount", "lt", 1, priority=5, stop_if_true=True))
    assert [r.name for r in grid.matched_rules("102", "amount")] == ["stop"]
    grid.disable_rule("stop")
    assert grid.matched_rules("102", "amount") == [rule]
    grid.remove_rule("low")
    assert not grid.matched_rules("102", "name")


def test_error_node(grid):
    errors = []
    grid.ruleEvaluationError.connect(lambda *args: errors.append(args))
    grid.add_rule(ConditionalRule("fail", "amount", "custom", condition=lambda *_: 1/0))
    assert not grid.matched_rules("102", "amount")
    assert errors[0][:2] == (grid.get_node("102"), "fail")
