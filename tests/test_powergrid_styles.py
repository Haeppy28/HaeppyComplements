"""Styles and tokens: light/dark, set_tokens, custom .qss files, rendering."""
import os
import re
import tempfile

from PySide6.QtGui import QColor

from haeppycomplements.powergrid import ColumnDef, PowerGrid
from haeppycomplements.powergrid.core import theme

COLS = [ColumnDef("a", "Codigo", width=120), ColumnDef("b", "Valor", type="number", width=120)]
ROWS = [{"a": "x", "b": 1.0}, {"a": "y", "b": 2.0}, {"a": "z", "b": 3.0}]

LIGHT_TOKENS = {
    "popup_border": "#cddbeb",
    "popup_button_border": "#cfdaeb",
    "popup_input_border": "#cbd8eb",
    "popup_input_text": "#173455",
    "popup_text": "#163456",
    "popup_count": "#617590",
    "popup_grip": "#8299b6",
    "popup_find": "#526985",

    "filter_check_bg": "#2563eb", "filter_check_mark": "#ffffff",
    "filter_indicator": "#2563eb", "filter_indicator_bg": "#e8efff",
    "summary_calculation": "#2563eb", "header_indicator": "#607590",
    "menu_icon": "#677083",
    "paging_error": "#b42318",
    "paging_input_border": "#c5d4e9",
    "paging_text": "#52657e",
    "paging_border": "#d5dfec",
    "paging_control": "#163560",
    "paging_action": "#205bc4",
    "paging_disabled": "#f7f9fc",
    "paging_hover": "#eff6ff",
    "band_top_bg": "#dceaff",
    "band_top_alt": "#cfe2ff",
    "band_top_text": "#17468b",
    "band_sub_bg": "#eef5ff",
    "band_sub_alt": "#e6f0ff",
    "band_sub_text": "#345579",
    "scrollbar_handle": "#bfccdd", "scrollbar_hover": "#8195ae", "frozen_divider": "#6a9df6",
    "surface": "#ffffff", "text": "#1d2230", "muted": "#677083", "border": "#e2e7ee",
    "header_bg": "#f1f5f9", "header_text": "#0f172a", "filter_bg": "#fafbfc",
    "input_bg": "#ffffff", "input_border": "#d5dbe4", "op_bg": "#eef1f5",
    "op_text": "#4b5563", "accent": "#2563eb", "accent_text": "#ffffff",
    "accent_soft": "#e8efff", "selection_bg": "#e8efff", "selection_text": "#1d2230",
    "hover": "#f1f5f9", "zebra": "#fafbfc", "summary_bg": "#f8fafc", "danger": "#c62828",
    "font_family": '"Segoe UI"', "font_size": "9pt", "radius": "6px", "radius_small": "5px",
    "badge_success_bg": "#e7f6ee", "badge_success_text": "#1f7a46",
    "badge_warning_bg": "#fdf1e1", "badge_warning_text": "#b26a00",
    "badge_danger_bg": "#fde8e8", "badge_danger_text": "#c62828",
    "badge_info_bg": "#e8efff", "badge_info_text": "#2563eb",
    "badge_muted_bg": "#eef1f5", "badge_muted_text": "#677083",
    "badge_accent_bg": "#e8efff", "badge_accent_text": "#2563eb",
}


def test_default_light_tokens_match_spec(qapp):
    g = PowerGrid(COLS, ROWS)
    assert g.tokens() == LIGHT_TOKENS
    assert not re.findall(r"@[a-z_]+", g.styleSheet().replace("@extends", ""))


def test_dark_style_extends_light(qapp):
    g = PowerGrid(COLS, ROWS, style="dark")
    t = g.tokens()
    assert set(t) == set(LIGHT_TOKENS)
    assert t["scrollbar_handle"] == "#536782"
    assert t["scrollbar_hover"] == "#91a8c7"
    assert t["frozen_divider"] == "#6795df"
    assert t["surface"] != LIGHT_TOKENS["surface"] and QColor(t["surface"]).lightness() < 80
    assert "QTableView" in g.styleSheet() and t["surface"] in g.styleSheet()


def test_tokens_param_and_set_tokens(qapp):
    g = PowerGrid(COLS, ROWS, tokens={"accent": "#ff0000"})
    assert g.tokens()["accent"] == "#ff0000" and g.tokens()["header_bg"] == "#f1f5f9"
    assert "#ff0000" in g.styleSheet()
    g.set_tokens({"header_bg": "#112233"})
    assert g.tokens()["header_bg"] == "#112233" and g.tokens()["accent"] == "#ff0000"
    g.set_style("dark")                       # user tokens survive a style change
    assert g.tokens()["accent"] == "#ff0000" and g.tokens()["header_bg"] == "#112233"
    assert g.tokens()["surface"] != LIGHT_TOKENS["surface"]


def test_custom_qss_file_with_defines(qapp):
    path = os.path.join(tempfile.gettempdir(), "pg_custom_style.qss")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("@define accent #00aa00;\nQTableView { background: @surface; color: @accent; }\n")
    g = PowerGrid(COLS, ROWS, style=path)
    assert g.tokens()["accent"] == "#00aa00" and g.tokens()["surface"] == "#ffffff"
    assert "color: #00aa00" in g.styleSheet() and "background: #ffffff" in g.styleSheet()
    os.remove(path)


def test_missing_style_keeps_current(qapp):
    g = PowerGrid(COLS, ROWS, style="dark")
    before = g.styleSheet()
    g.set_style("/no/such/file.qss")
    assert g.styleSheet() == before
    g2 = PowerGrid(COLS, ROWS, style="/no/such/file.qss")      # falls back to light
    assert g2.tokens() == LIGHT_TOKENS


def test_render_replaces_longest_token_first():
    out = theme.render("a: @accent_soft; b: @accent; c: @unknown;",
                       {"accent": "#111111", "accent_soft": "#222222"})
    assert out == "a: #222222; b: #111111; c: @unknown;"


def test_header_and_surface_render_token_colors(qapp):
    for style, key in (("light", "header_bg"), ("dark", "header_bg")):
        g = PowerGrid(COLS, ROWS, style=style)
        g.resize(500, 300)
        g.show()
        for _ in range(6):
            qapp.processEvents()
        img = g.grab().toImage()
        want = QColor(g.tokens()[key])
        hits = sum(1 for x in range(0, 400, 3) for y in range(2, 30)
                   if img.pixelColor(x, y) == want)
        assert hits > 200, style
        g.close()


def test_badge_colors_come_from_tokens(qapp):
    cols = [ColumnDef("s", "Estado", type="badge", width=150, badges={"Activo": "success"})]
    g = PowerGrid(cols, [{"s": "Activo"}] * 3, tokens={"badge_success_bg": "#ff00ff"})
    g.resize(300, 250)
    g.show()
    for _ in range(6):
        qapp.processEvents()
    img = g.grab().toImage()
    magenta = sum(1 for x in range(0, 200) for y in range(60, 150)
                  if img.pixelColor(x, y) == QColor("#ff00ff"))
    assert magenta > 100
