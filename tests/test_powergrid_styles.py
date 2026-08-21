"""Tests de estilos: sustitucion de tokens, presets, cambio en caliente y render."""
import os
import re
import tempfile

from haeppycomplements.powergrid import setup_table
from haeppycomplements.powergrid.core.column_def import ColumnDef
from haeppycomplements.powergrid.features.excel_export import extract_style
from haeppycomplements.powergrid.ui.table_view import _STYLE_PRESETS

COLS = [ColumnDef("Codigo", type="text", width=120),
        ColumnDef("Valor", type="number", width=120)]


def test_default_modern_gray(qapp):
    g = setup_table(columns=COLS, data=[["x", 1.0]], style_preset="modern_gray")
    s = extract_style(g._style)
    assert s["header_bg"] == "7A8396"
    assert not re.findall(r"__[A-Z0-9_]+__", g._style.replace("__TOKEN__", ""))
    assert g.style_preset == "modern_gray"
    assert _STYLE_PRESETS["modern_gray"] == "default_style.qss"


def test_preset_modern_blue(qapp):
    g = setup_table(columns=COLS, data=[["x", 1.0]], style_preset="modern_blue")
    s = extract_style(g._style)
    assert s["header_bg"] == "3B5394"
    assert s["zebra_bg"] == "ECEDEE"
    assert s["table_bg"] == "FAFAFA"
    assert g.style_preset == "modern_blue"


def test_preset_dark_blue(qapp):
    g = setup_table(columns=COLS, data=[["x", 1.0]], style_preset="dark_blue")
    s = extract_style(g._style)
    assert s["header_bg"] == "1E2A44"
    assert s["zebra_bg"] == "272D3C"
    assert s["item_color"] == "E6E9F0"
    assert g.style_preset == "dark_blue"


def test_hot_style_switch(qapp):
    g = setup_table(columns=COLS, data=[["x", 1.0]], style_preset="modern_gray")
    path = g.set_style_preset("dark_blue")
    assert path and path.endswith("dark_blue.qss")
    assert extract_style(g._style)["item_color"] == "E6E9F0"
    assert g.style_preset == "dark_blue"
    g.set_style(None)
    assert extract_style(g._style)["item_color"] == "E6E9F0"
    path = g.set_style_preset("modern_gray")
    assert path.endswith("default_style.qss")
    assert extract_style(g._style)["header_bg"] == "7A8396"

    assert g.set_style_preset("inexistente") is None
    assert g.style_preset == "modern_gray"


def test_custom_path_preset(qapp):
    custom = os.path.join(tempfile.gettempdir(), "custom_preset.qss")
    with open(custom, "w", encoding="utf-8") as f:
        f.write("/* __BRAND_DEEP__ = #00AA00 */\n"
                "PowerTableView QHeaderView::section { background-color: __BRAND_DEEP__; color: __TEXT_ON_BRAND__; }")
    g = setup_table(columns=COLS, data=[["x", 1.0]], style_preset=custom)
    assert extract_style(g._style)["header_bg"] == "00AA00"
    os.remove(custom)


def test_presets_render_mark_pixels(qapp):
    """Cada preset renderiza su color de marca en la cabecera (pixeles)."""
    data = [["A", 1.0], ["B", 2.0], ["C", 3.0]]
    for preset, rgb in [("modern_gray", (0x7A, 0x83, 0x96)),
                        ("modern_blue", (0x3B, 0x53, 0x94)),
                        ("dark_blue", (0x1E, 0x2A, 0x44))]:
        g = setup_table(columns=COLS, data=data, style_preset=preset)
        g.show()
        for _ in range(6):
            qapp.processEvents()
        img = g.grab().toImage()
        n = sum(1 for y in range(img.height()) for x in range(img.width())
                if (lambda c: abs(c.red() - rgb[0]) < 25
                    and abs(c.green() - rgb[1]) < 25
                    and abs(c.blue() - rgb[2]) < 25)(img.pixelColor(x, y)))
        assert n > 300, preset
        g.close()
