from test_htg_api import grid


def test_search_sort_and_filters(grid):
    grid.set_filter("amount","lt","0")
    grid._value_filter(1,["102"])
    grid.sort_by("name","desc")
    grid.search("Sur")
    state = grid.save_state()
    grid.reset_state()
    assert len(grid.filtered_leaves())==3
    grid.restore_state(state)
    assert [n.id for n in grid.filtered_leaves()]==["102"]
    assert grid.save_state()==state
