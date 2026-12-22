"""Geometry rules for a prefix of the visible columns."""

MIN_SCROLLABLE_WIDTH = 160


def freeze_limit(widths, available):
    """Leave at least one column and enough room to scroll it."""
    remaining = available - MIN_SCROLLABLE_WIDTH
    for index, width in enumerate(widths[:-1]):
        remaining -= width
        if remaining < 0:
            return index
    return max(0, len(widths) - 1)
