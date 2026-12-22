"""Column rules run on converted values, without touching the source row."""
from datetime import date

from .formatting import parse_date
from .edit_types import ValidationError


def empty(value):
    return value is None or (isinstance(value, str) and not value.strip())


def validate(column, key, raw, value, row, invalid=False):
    def error(code, message):
        return ValidationError(key, column.key, raw, code, column.error_message or message)

    if column.required and empty(raw):
        return error("required", "Campo obligatorio.")
    if invalid:
        return error("type", "Formato inválido.")
    if not empty(value):
        comparable = value
        if column.type in ("date", "datetime") and isinstance(value, str):
            if isinstance(column.minimum, date) or isinstance(column.maximum, date):
                comparable = parse_date(value, column.effective_format)
        try:
            if column.minimum is not None and comparable < column.minimum:
                return error("minimum", f"El mínimo es {column.minimum}.")
            if column.maximum is not None and comparable > column.maximum:
                return error("maximum", f"El máximo es {column.maximum}.")
        except TypeError:
            return error("type", "Tipo incompatible con el límite.")
        length_value = raw if column.preserve_display else value
        if column.max_length is not None and len(str(length_value)) > column.max_length:
            return error("max_length", f"Máximo {column.max_length} caracteres.")
    if column.validator:
        message = column.validator(value, {**row, column.key: value})
        if message is False or isinstance(message, str) and message:
            return error("custom", message or "Valor inválido.")
    return None
