import pytest

from haeppycomplements.powergrid import ColumnDef, PowerGrid


def grid(**kwargs):
    return PowerGrid([ColumnDef(k, width=110) for k in "abcde"], **kwargs)


def test_lazy_and_menu(qapp):
    g = grid()
    assert g._frozen_view is None
    assert not g.build_column_menu(0).act_unfreeze.isEnabled()
    changes = []
    g.frozenColumnsChanged.connect(changes.append)
    g.build_column_menu(1).act_freeze.trigger()
    assert g.frozen_columns() == ["a", "b"]
    assert g.is_column_frozen("a")
    assert not g.can_freeze_until("e")
    g.freeze_until("b")
    g.build_column_menu(0).act_unfreeze.trigger()
    assert changes == [["a", "b"], []]
    assert g.header.editor(0).parentWidget() is g.header.viewport()
    assert not hasattr(grid(freeze_menu=False).build_column_menu(1), "act_freeze")


def test_visual_prefix(qapp):
    g = grid(frozen_count=2)
    g.set_column_visible("b", False)
    assert g.frozen_columns() == ["a", "c"]
    assert not g.can_freeze_until("b")
    with pytest.raises(ValueError):
        g.freeze_until("b")
    g.move_column("d", 0)
    assert g.frozen_columns() == ["d", "a"]
    g.set_column_width("d", 175)
    assert g._frozen_view.width() == 285
    g._frozen_view.horizontalHeader().moveSection(0, 1)
    assert g.frozen_columns() == ["a", "d"]
    g._frozen_view.horizontalHeader().resizeSection(0, 130)
    assert g.column_width("a") == 130
    g.unfreeze_columns()
    assert g.visual_order()[:2] == ["a", "d"]


@pytest.mark.parametrize("count", [-1, True, "2", 1.5])
def test_invalid_count(qapp, count):
    with pytest.raises(ValueError):
        grid(frozen_count=count)


def test_space(qapp):
    g = grid(frozen_count=3)
    g.resize(520, 300)
    g.show()
    qapp.processEvents()
    assert g.frozen_count() == 3
    g.resize(400, 300)
    qapp.processEvents()
    assert g.frozen_count() == 2
    g.resize(240, 300)
    qapp.processEvents()
    assert not g.frozen_count()
    g.close()
