from haeppycomplements.powergrid import ColumnDef, HeaderConfig, HeaderGroup, PowerGrid


def test_reuse_data_and_bands(qapp):
    g = PowerGrid([ColumnDef("id"), ColumnDef("a")], [[i, str(i)] for i in range(10000)],
                  header_config=HeaderConfig([HeaderGroup("key", "Key", ["id", "a"])]))
    original = g._header_bands
    resets = []
    g.proxy.modelReset.connect(lambda: resets.append(True))
    for n in range(20):
        g.set_header_levels(1 + n % 2)
        g.set_header_title("key", str(n))
    assert g._header_bands is original
    assert not resets and g.visible_row_count() == 10000
