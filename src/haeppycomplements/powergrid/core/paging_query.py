"""Capture applied filter values, never pending text still in debounce."""
from .paging_types import PageFilter, PageRequest, PageSort


def criteria(grid):
    proxy = grid.proxy
    filters = []
    for col, key in enumerate(grid.column_keys()):
        compiled = proxy.get_text_filter(col)
        values = proxy.get_value_filter(col)
        check = proxy.get_checkbox_filter(col)
        if compiled is not None or values is not None or check is not None:
            filters.append(PageFilter(key, compiled.operator if compiled else "eq",
                                      compiled.text if compiled else "",
                                      None if values is None else tuple(sorted(values)), check))
    order = grid.sort_state()
    groups = tuple(grid.group_columns())
    operations = tuple(tuple(sorted(grid._groups.option(i, "subtotals").items()))
                       for i in range(len(groups)))
    return (tuple(filters), PageSort(*order) if order else None, groups,
            tuple(sorted(grid._summary_ops.items())), operations)


def request(query, config, serial, page, reason, column=None):
    filters, sort, groups, summaries, operations = query
    if column is not None:
        filters = tuple(f for f in filters if f.column != column)
    size = config.page_size
    return PageRequest(serial, page, size, (page - 1) * size, size, filters, sort,
                       groups, dict(summaries), reason, config.context,
                       tuple(dict(level) for level in operations), column)
