"""Group calculations use raw source row indices, never artificial rows."""
from .summaries import raw_summary, format_summary, NO_VALUE


def group_summaries(model, columns, operations, rows, path, report):
    values, labels = {}, {}
    for key, operation in operations.items():
        col = columns[key]
        definition = model.get_column(col)
        try:
            if callable(operation):
                value = operation([model.row_object(i) for i in rows])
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
