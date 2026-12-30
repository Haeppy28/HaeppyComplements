from graphlib import TopologicalSorter, CycleError

from .edit_types import ValidationError


class Calculations:
    def set_calculated_column(self, key, function, *, depends_on=()):
        """Register a leaf formula. Reject invalid graphs before replacing the old one."""
        self.column_def(key)
        if key == self.tree_column:
            raise ValueError("La columna del árbol no admite fórmulas")
        if any(key in row for row in self._tracker.originals.values()):
            raise ValueError("Confirme o revierta primero los cambios de esta columna")
        formulas = self._formulas.copy()
        if function is None:
            formulas.pop(key, None)
        else:
            if not callable(function):
                raise TypeError("Se requiere una función")
            deps = tuple(depends_on)
            for dep in deps:
                self.column_def(dep)
            formulas[key] = (function, deps)
        graph = {k: deps for k, (_, deps) in formulas.items()}
        try:
            order = list(TopologicalSorter(graph).static_order())
        except CycleError as exc:
            raise ValueError("Dependencia circular entre columnas") from exc
        self._formulas = {k: formulas[k] for k in order if k in formulas}
        self._formula_errors.clear()
        self._sync_records({n: None for n in self.model.records})

    def _calculate(self, node, changed=None):
        """Evaluate just this leaf, including a newly inserted provider record."""
        if not self._formulas:
            return
        if node.data is None:
            node.data = {}
        for key, (function, deps) in self._formulas.items():
            if changed is not None and deps and changed.isdisjoint(deps):
                continue
            pair = node.id, key
            self._formula_errors.pop(pair, None)
            try:
                node.data[key] = function(node)
            except Exception as exc:
                node.data[key] = None
                self._formula_errors[pair] = ValidationError(node.id, key, None, "calculation", str(exc))
                self.calculationError.emit(node, key, str(exc))
            if changed is not None:
                changed.add(key)
