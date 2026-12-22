import pytest

from haeppycomplements.powergrid import ColumnDef, ConditionalRule, PowerGrid


@pytest.mark.parametrize("op,value,ref,expected", [
    ("eq", 2, 2, True), ("ne", 2, 2, False), ("lt", 2, 2, False),
    ("le", 2, 2, True), ("gt", 3, 2, True), ("ge", 2, 2, True),
    ("between", 2, [2, 5], True), ("between", 5, [2, 5], True),
    ("between", 6, [2, 5], False), ("contains", "María", "RÍA", True),
    ("in", 2, [1, 2], True), ("empty", "  ", None, True),
    ("not_empty", 0, None, True), ("not_empty", None, None, False),
    ("lt", None, 0, False), ("empty", False, None, False),
])
def test_operators(qapp, op, value, ref, expected):
    rule = ConditionalRule("r", "a", op, ref)
    g = PowerGrid([ColumnDef("a")], [[value]], conditional_rules=[rule])
    assert bool(g.matched_rules(0, "a")) is expected
    assert bool(g.matching_rows("r")) is expected


def test_atomic_configuration(qapp):
    rule = ConditionalRule("r", "a", "gt", 0)
    g = PowerGrid([ColumnDef("a")], [[1]], conditional_rules=[rule])
    for bad in [rule, ConditionalRule("x", "a", "bad"),
                ConditionalRule("x", "a", "custom"),
                ConditionalRule("x", "a", "between", [2, 1]),
                ConditionalRule("x", "a", "eq", 3, compare_column="a")]:
        with pytest.raises(ValueError):
            g.add_rule(bad)
        assert g.get_rules() == [rule]
    with pytest.raises(KeyError):
        g.update_rule("r", column="missing")
    assert g.get_rule("r") == rule


def test_custom_error_isolated(qapp):
    g = PowerGrid([ColumnDef("id", is_key=True), ColumnDef("a")], [[14, 0], [15, 1]])
    errors = []
    g.ruleEvaluationError.connect(lambda *args: errors.append(args))
    g.add_rule(ConditionalRule("r", "a", "custom", condition=lambda v, row: row["id"] / v))
    assert g.matching_rows("r") == [[15, 1]]
    assert len(errors) == 1 and errors[0][:2] == ("r", 14)
    assert errors[0][2]


def test_management(qapp):
    g = PowerGrid([ColumnDef("v")], [[3]])
    events, enabled = [], []
    g.rulesChanged.connect(lambda: events.append(True))
    g.ruleEnabledChanged.connect(lambda *args: enabled.append(args))
    g.add_rule(ConditionalRule("r", "v", "ge", 3))
    g.disable_rule("r")
    assert not g.matching_rows("r")
    g.enable_rule("r")
    assert g.matched_rules(0, "v")
    g.update_rule("r", value=5)
    assert not g.matched_rules(0, "v")
    g.remove_rule("r")
    assert not g.get_rules()
    assert len(events) == 5
    assert enabled == [("r", False), ("r", True)]


def test_invalid_style_rejected_before_paint(qapp):
    from haeppycomplements.powergrid import ConditionalStyle
    grid = PowerGrid([ColumnDef("a")], [[1]])
    with pytest.raises(TypeError):
        grid.add_rule(ConditionalRule("x", "a", "eq", 1, ConditionalStyle(bold="yes")))
    with pytest.raises(ValueError):
        grid.add_rule(ConditionalRule("x", "a", "eq", 1, ConditionalStyle(background="#oops")))
    assert not grid.get_rules()
