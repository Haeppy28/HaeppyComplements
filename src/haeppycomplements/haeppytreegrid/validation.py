from ..powergrid.core.validation import validate, empty
from ..powergrid.core.model import _INVALID
from .edit_types import ValidationError


class Validation:
    def set_row_validator(self, validator):
        self._set_validator("row", validator)

    def set_branch_validator(self, validator):
        self._set_validator("branch", validator)

    def set_global_validator(self, validator):
        self._set_validator("global", validator)

    def _set_validator(self, scope, validator):
        if validator is not None and not callable(validator):
            raise TypeError("Se requiere una función o None")
        self._validators[scope] = validator
        self.validate_all()

    def _invalid_ids(self):
        return {id for id,key in self._errors if id is not None}

    def has_errors(self):
        return bool(self._errors)

    def get_errors(self):
        return list(self._errors.values())

    def cell_error(self, id, key):
        return self._errors.get((id, key))

    def _publish_errors(self, errors):
        old = self._errors
        self._errors = errors
        for pair in old.keys() - errors.keys():
            self.validationCleared.emit(*pair)
        for pair, error in errors.items():
            if old.get(pair) != error:
                self.validationFailed.emit(error.row_key, error.column, error.value, error.message)
        if errors != old:
            self.errorsChanged.emit(len(errors))

    def _check_cell(self, node, col, raw):
        model = self.model
        row = model.positions[node]
        column = self._columns[col]
        try:
            value = model.values._coerce(col, row, raw) if not empty(raw) else raw
            if column.key == self.tree_column and not isinstance(value, str):
                raise TypeError("El nombre del nodo debe ser texto")
            error = validate(column, node.id, raw, value,
                             model.values.interpreted_row(row) if column.validator else {},
                             invalid=value is _INVALID)
            if column.preserve_display or column.value_parser:
                value = raw
            if empty(raw) and column.type in ("number","date","datetime"):
                value = None
            return value, error
        except Exception as exc:
            return None, ValidationError(node.id, column.key, raw, "validation", str(exc))

    def validate_all(self):
        """Validate the full data set, including collapsed and filtered-out leaves."""
        errors = dict(self._formula_errors)
        model = self.model
        def check(scope, id, *args):
            rule = self._validators.get(scope)
            if rule is None:
                return
            try:
                result = rule(*args)
            except Exception as exc:
                result = str(exc) or "Error de validación"
            if result is False or isinstance(result, str) and result:
                errors[id, None] = ValidationError(id, None, None, scope, result or "Valor inválido")

        columns = [(i,c) for i,c in enumerate(self._columns)
                   if c.editable or c.validator or c.required or c.minimum is not None
                   or c.maximum is not None or c.max_length is not None]
        if not columns and not self._validators and not errors and not self._attempts:
            self._publish_errors({})
            return True
        branches = {n:[] for n in model.branch_rows} if self._validators.get("branch") else {}
        for node in model.records:
            for col, column in columns:
                pair = node.id, column.key
                if pair not in errors:
                    _, error = self._check_cell(node, col, model.cell(node, col))
                    if error:
                        errors[pair] = error
            check("row", node.id, node)
            if branches:
                for parent in self.get_path(node.id)[:-1]:
                    branches[parent].append(node)
        for node, leaves in branches.items():
            check("branch", node.id, node, leaves)
        check("global", None, list(model.records))
        errors.update(self._attempts)
        self._publish_errors(errors)
        return not errors
