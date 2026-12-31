"""Bridge TreeStyle and the shared table controls without mutating user data."""
from dataclasses import replace
from ..haeppytree.styles import TreeStyle
from ..powergrid.core import theme
from ..powergrid.core.control_palette import resolve
from ..powergrid.ui.menu_styles import refresh_controls

TREE_COLORS = {
    "background": "surface", "text": "text", "selection": "selection_bg",
    "selected_text": "selection_text", "hover": "hover", "accent": "accent",
    "input_bg": "input_bg", "input_border": "input_border",
    "accent_text": "accent_text", "scrollbar": "scrollbar_handle",
}


def apply_style(grid):
    rules, defaults = theme.load_style("light")
    style = grid._tree_style
    baseline = TreeStyle()
    overrides = {token: getattr(style, field) for field, token in TREE_COLORS.items()
                 if getattr(style, field) != getattr(baseline, field)}
    overrides.update(grid._user_tokens)
    tokens = grid._tokens = resolve(defaults, overrides)
    fields = {field: tokens[name] for field, name in TREE_COLORS.items()
              if name in overrides or ("accent" in overrides and name in
                  ("accent_text", "selection_bg", "selection_text"))}
    if "accent" in overrides and style.drop_indicator == baseline.drop_indicator:
        fields["drop_indicator"] = tokens["accent"]
    grid.theme = replace(style, **fields)
    grid.view.apply_style()
    # Keep the tree's own row rules and inherit the grid's scrollbars.
    rows = grid.view.styleSheet().partition("QScrollBar:")[0]
    grid.view.setStyleSheet(rows)
    render = dict(tokens, check_mark=theme.check_mark_path(tokens["accent_text"]))
    grid.setStyleSheet(theme.render(rules, render))
    if not hasattr(grid, "left"):
        return
    grid._empty.setStyleSheet(theme.render(
        "font-size:14px;color:@muted;background:@surface;", tokens))
    grid._frozen_view.setIndentation(grid.theme.indent)
    grid._frozen_view.setStyleSheet(rows)
    grid.divider.setStyleSheet(theme.render("background:@frozen_divider;", tokens))
    for header in (grid._header, grid.left):
        header.set_tokens(tokens)
    for view in (grid.view, grid._frozen_view):
        view.viewport().update()
    if grid._header_bands is not None:
        grid._header_bands.update()
    grid._summarize()
    refresh_controls(grid)
