from ..powergrid.core import theme


FROZEN_DIVIDER = "#92b4e7"


def apply_style(grid):
    rules,tokens = theme.load_style("light")
    grid._tokens = dict(tokens)
    tokens = dict(tokens,check_mark=theme.check_mark_path(tokens["accent_text"]))
    # Let both axes inherit the PowerGrid scrollbar rules.
    rules_for_rows, _, _ = grid.view.styleSheet().partition("QScrollBar:")
    grid.view.setStyleSheet(rules_for_rows)
    grid.setStyleSheet(theme.render(rules,tokens))
