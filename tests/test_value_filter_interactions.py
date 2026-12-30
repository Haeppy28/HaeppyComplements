from test_summary_calculations import budget
from PySide6.QtCore import Qt


def test_replace_text(budget):
    budget.set_filter("name","contains","Sur")
    menu = budget.build_value_filter_menu(0)
    assert len(menu._all_values) == 3 and menu._collect_selected() == ["Sur"]
    menu.close()
    assert budget.filter_of("name")[1] == "Sur"
    menu = budget.build_value_filter_menu(0)
    menu._list.findItems("Norte",Qt.MatchExactly)[0].setCheckState(Qt.Checked)
    menu._apply_filter()
    assert not budget.filter_of("name")[1]
    assert set(budget.build_value_filter_menu(0)._collect_selected()) == {"Norte","Sur"}
    assert len(budget.build_value_filter_menu(4)._all_values)==2
    budget.build_value_filter_menu(0)._clear_filter()
    assert not budget.has_filters()


def test_visible_toggle(budget):
    menu = budget.build_value_filter_menu(0)
    menu._search.setText("Sur")
    menu.toggle()
    assert set(menu._collect_selected()) == {"Este","Norte"}
    menu._search.customClear.click()
    assert menu.count.text()=="2 de 3"


def test_unloaded_choices(budget):
    from haeppycomplements.powergrid.core.proxy import matching_values
    from haeppycomplements.powergrid import PowerGrid
    proxy = budget.proxy if isinstance(budget,PowerGrid) else budget.model.proxy
    budget.set_filter("name","contains","Sur")
    options = ["Sur","Regional Sur","Centro"]
    assert matching_values(proxy,0,"(Vacías)",remote=options)==set(options[:2])


def test_click_and_clear(budget,qtbot):
    menu=budget.build_value_filter_menu(0)
    menu.show_for_header(budget._header,0)
    listing=menu._list
    item=listing.item(0)
    qtbot.mouseClick(listing.viewport(),Qt.LeftButton,pos=listing.visualItemRect(item).center())
    assert item.checkState()==Qt.Unchecked
    menu.close()
    budget.set_filter("name","contains","Sur")
    editor=budget._header.editor(0).edit
    editor.customClear.click()
    qtbot.waitUntil(lambda: not budget.has_filters())
    assert editor.text()==""
