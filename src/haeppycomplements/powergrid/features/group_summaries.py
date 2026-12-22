"""Group calculations use raw source row indices, never artificial rows."""
from .summaries import raw_summary, format_summary, NO_VALUE


def group_summaries(model, columns, operations, rows, path, report):
    values, labels = {}, {}
    for key, operation in operations.items():
        col = columns[key]
        definition = model.get_column(col)
        try:
            if callable(operation):
                # User aggregates retain the original record shape, with parsed amounts.
                records = [model.row_object(i) for i in rows]
                if definition.custom_values:
                    from copy import copy
                    from ..core.paging_edits import write_value
                    records = [write_value(copy(obj), key, col, model.interpreted(i, col))
                               for obj, i in zip(records, rows)]
                value = operation(records)
            else:
                value = raw_summary(operation, definition, model.cache(col), rows)
            labels[key] = format_summary(operation, definition, value)
            values[key] = value
        except Exception as exc:
            values[key], labels[key] = None, NO_VALUE
            report(path, key, str(exc))
    return values, labels


def supplied_subtotals(grid, path, operations):
    supplied = grid._paging.groups.get(path, {})
    values = {key: supplied.get(key) for key in operations}
    labels = {key: format_summary(op, grid.column_def(key), values[key])
              for key, op in operations.items()}
    return values, labels
