"""Checked menu items (operator menu and others) show a check mark image."""
import os

from haeppycomplements.powergrid.core import theme

from pg_helpers import users_grid


def test_check_mark_image_is_written_in_the_given_color():
    path = theme.check_mark_path("#123456")
    assert path and os.path.isfile(path)
    assert "\\" not in path
    with open(path, encoding="utf-8") as fh:
        assert 'stroke="#123456"' in fh.read()


def test_grid_style_uses_the_check_mark_for_checked_menu_items(qapp):
    grid = users_grid(qapp)
    mark = theme.check_mark_path(grid._tokens["accent_text"])
    assert mark and os.path.isfile(mark)
    sheet = grid.styleSheet()
    rule = sheet[sheet.index("QMenu::indicator:checked"):]
    rule = rule[:rule.index("}")]
    assert f"image: url({mark})" in rule


def test_dark_style_keeps_the_check_mark(qapp):
    grid = users_grid(qapp)
    grid.set_style("dark")
    assert f"url({theme.check_mark_path(grid._tokens['accent_text'])})" in grid.styleSheet()


def test_check_mark_follows_the_accent_text_token(qapp):
    grid = users_grid(qapp)
    grid.set_tokens({"accent_text": "#000000"})
    with open(theme.check_mark_path(grid._tokens["accent_text"]), encoding="utf-8") as fh:
        assert 'stroke="#000000"' in fh.read()
