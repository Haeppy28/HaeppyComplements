from haeppycomplements.powergrid import ColumnDef, PagingConfig, PowerGrid, HeaderConfig, HeaderGroup


def test_footer_and_frozen(qapp):
    g = PowerGrid([ColumnDef("id"), ColumnDef("name")], [[n, str(n)] for n in range(50)],
                  paging=PagingConfig(mode="paged", page_size=10), frozen_count=1,
                  header_config=HeaderConfig([HeaderGroup("x", "Header", ["id", "name"])]))
    g.resize(650, 400)
    g.show()
    qapp.processEvents()
    g.paging_bar.next.click()
    assert g.current_page() == 2
    assert g.paging_bar.status.text() == "11–20 de 50 registros"
    assert g._frozen_view.y() == g.table_view.y() and g.header_levels() == 2
    g.set_style("dark")
    assert g.tokens()["paging_action"] in g.paging_bar.next.styleSheet()
    g.close()


def test_controls_and_hidden_navigation(qapp):
    g = PowerGrid([ColumnDef("id")], [[n] for n in range(75)],
                  paging=PagingConfig(mode="paged", page_size=10))
    g.paging_bar.size.setCurrentIndex(1)
    assert g.page_size() == 25
    g.paging_bar.jump.setValue(3)
    g.paging_bar.jump.editingFinished.emit()
    assert g.current_page() == 3 and g.visible_rows()[0] == [50]
    g.set_navigation_visible(False)
    assert g.paging_bar.isHidden()
    assert g.previous_page() and g.current_page() == 2
