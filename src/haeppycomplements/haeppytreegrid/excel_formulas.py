"""Excel references over contiguous runs of leaves, excluding branch rows."""
from openpyxl.utils import get_column_letter

OPERATIONS = {"sum":"SUM", "avg":"AVERAGE", "min":"MIN", "max":"MAX", "count":"COUNTA"}


def formula(op, col, rows, expected, mode, warn):
    if not op:
        return None
    if mode != "typed" or callable(op) or op not in OPERATIONS:
        warn("Se conservaron valores para operaciones o formatos sin fórmula equivalente.")
        return None
    if not rows or len(rows) != expected:
        warn("Se conservaron totales con registros ausentes del libro.")
        return None
    letter = get_column_letter(col)
    runs = []
    first = last = rows[0]
    for row in rows[1:] + [None]:
        if row != last + 1:
            runs.append(f"{letter}{first}" if first == last else f"{letter}{first}:{letter}{last}")
            first = row
        last = row
    result = f"={OPERATIONS[op]}({','.join(runs)})"
    if len(runs) > 255 or len(result) > 8192:
        warn("Se conservaron valores por límites de las fórmulas de Excel.")
        return None
    return result
