"""Resúmenes - Suma, conteo, promedio, min, max."""


def compute_summary(data, columns, operations):
    """Calcula resúmenes para las columnas especificadas.

    Args:
        data: Lista de filas.
        columns: Lista de ColumnDef.
        operations: Lista de operaciones o dict {col_index: operation}.

    Returns:
        Dict: {col_index: {operation: value}}
    """
    results = {}

    # Convertir operations a dict si es lista
    if isinstance(operations, list):
        ops_dict = {}
        for col_idx, col_def in enumerate(columns):
            if col_def.summary:
                ops_dict[col_idx] = col_def.summary
        operations = ops_dict

    for col_idx, op in operations.items():
        if col_idx >= len(columns):
            continue

        col_def = columns[col_idx]
        values = []
        non_empty = 0
        for row in data:
            if col_idx >= len(row):
                continue
            raw = row[col_idx]
            if raw is not None and str(raw) != "":
                non_empty += 1
            try:
                v = float(raw) if raw else 0.0
                values.append(v)
            except (ValueError, TypeError):
                pass

        col_results = {}
        ops = [op] if isinstance(op, str) else op

        for o in ops:
            if o == "sum":
                if values:
                    col_results["sum"] = sum(values)
            elif o == "count":
                # Cuenta celdas NO vacias (semantica COUNTA), sin exigir que
                # el valor sea numerico: permite contar codigos alfanumericos.
                col_results["count"] = non_empty
            elif o == "avg":
                if values:
                    col_results["avg"] = sum(values) / len(values)
            elif o == "min":
                if values:
                    col_results["min"] = min(values)
            elif o == "max":
                if values:
                    col_results["max"] = max(values)

        if col_results:
            results[col_idx] = col_results

    return results


def format_summary_value(value, operation, col_def=None):
    """Formatea un valor de resumen para mostrar."""
    fmt = col_def.format if col_def else None

    if operation == "count":
        return str(int(value))

    if operation in ("sum", "avg", "min", "max"):
        if fmt:
            try:
                return f"{value:{fmt}}"
            except:
                pass
        return f"{value:,.2f}"

    return str(value)


def label_for_operation(op):
    """Retorna la etiqueta para una operación."""
    labels = {
        "sum": "Total",
        "count": "Conteo",
        "avg": "Promedio",
        "min": "Mínimo",
        "max": "Máximo",
    }
    return labels.get(op, op.capitalize())