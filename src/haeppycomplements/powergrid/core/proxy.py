"""FilterProxyModel - Motor de filtros avanzados."""

import datetime

from PySide6.QtCore import QModelIndex, QSortFilterProxyModel, Qt


def _qt_fmt_to_strptime(fmt):
    """Convierte un formato Qt (ej: dd/MM/yyyy) a strptime (ej: %d/%m/%Y)."""
    if not fmt:
        return None
    mapping = [
        ("dddd", "%A"), ("dd", "%d"), ("yyyy", "%Y"), ("yy", "%y"),
        ("MMMM", "%B"), ("MMM", "%b"), ("MM", "%m"),
        ("HH", "%H"), ("mm", "%M"), ("ss", "%S"),
    ]
    out = fmt
    for qt, st in mapping:
        out = out.replace(qt, st)
    return out if "%" in out else None


def _try_parse_date(value, qt_fmt=None):
    """Devuelve un datetime.date si value es una fecha (objeto o string).

    Acepta datetime.date, datetime.datetime o strings en el formato del
    ColumnDef (dd/MM/yyyy) o en formatos comunes (ISO, con - o /, etc.).
    """
    if value is None:
        return None
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    s = str(value).strip()
    if not s:
        return None
    formats = []
    st = _qt_fmt_to_strptime(qt_fmt)
    if st:
        formats.append(st)
    formats += [
        "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d",
        "%d/%m/%y", "%d-%m-%y", "%m/%d/%Y", "%d.%m.%Y",
        "%Y%m%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M:%S",
    ]
    for f in formats:
        try:
            return datetime.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


class FilterProxyModel(QSortFilterProxyModel):
    """Proxy que aplica filtros:
    1. Rapidos (texto + operador)
    2. Contextuales (valores exactos)
    3. Avanzados (>, <, >=, <=, between, contains, not contains, =, !=)
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._text_filters = {}    # col -> (operador, texto)
        self._value_filters = {}   # col -> set valores permitidos
        self._checkbox_filters = {}  # col -> True (solo marcadas) / False (solo desmarcadas)
        self._multi_separator = ";"  # separador para multiples criterios OR
        self._ignore_col = None    # columna cuyo filtro se ignora al evaluar (dropdown)
        self.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

    def set_multi_separator(self, sep):
        self._multi_separator = sep

    def set_text_filter(self, col, operator, text):
        """Configura filtro por texto con operador."""
        if text:
            self._text_filters[col] = (operator, text)
        else:
            self._text_filters.pop(col, None)
        self.invalidateFilter()

    def set_value_filter(self, col, values):
        """Configura el filtro contextual de valores de una columna.

        Args:
            col: columna.
            values: iterable con los valores permitidos. None elimina el filtro;
                un conjunto vacio deja pasar cero filas (filtrar todo).
        """
        if values is None:
            self._value_filters.pop(col, None)
        else:
            self._value_filters[col] = set(values)
        self.invalidateFilter()

    def set_checkbox_filter(self, col, state):
        """Filtra por estado de checkbox de una columna type="checkbox".

        Args:
            state: None -> todas, True -> solo marcadas, False -> solo desmarcadas.
        """
        if state is None:
            self._checkbox_filters.pop(col, None)
        else:
            self._checkbox_filters[col] = bool(state)
        self.invalidateFilter()

    def clear_all_filters(self):
        self._text_filters.clear()
        self._value_filters.clear()
        self._checkbox_filters.clear()
        self.invalidateFilter()

    def has_active_filters(self):
        return bool(self._text_filters or self._value_filters)

    def get_value_filter(self, col):
        """Valores permitidos actuales del filtro contextual de `col` (None si no hay)."""
        return self._value_filters.get(col)

    def visible_source_rows(self, ignore_col=None):
        """Devuelve las filas fuente que pasan los filtros actuales.

        Con ``ignore_col=col`` se omiten los filtros de esa columna (texto,
        valores y checkbox): útil para calcular los valores disponibles del
        dropdown de una columna (comportamiento tipo Excel).

        Returns:
            Lista de índices de fila del modelo fuente.
        """
        model = self.sourceModel()
        if model is None:
            return []
        self._ignore_col = ignore_col
        try:
            return [r for r in range(model.rowCount())
                    if self.filterAcceptsRow(r, QModelIndex())]
        finally:
            self._ignore_col = None

    def filterAcceptsRow(self, source_row, source_parent):
        model = self.sourceModel()

        # 1. Filtro rapido (texto + operador)
        for col, (operator, search_text) in self._text_filters.items():
            if col == self._ignore_col:
                continue
            idx = model.index(source_row, col, source_parent)
            raw = model.get_raw_value(source_row, col) if hasattr(model, 'get_raw_value') else idx.data(Qt.ItemDataRole.DisplayRole)
            display = str(idx.data(Qt.ItemDataRole.DisplayRole))

            col_def = model.get_column(col) if hasattr(model, "get_column") else None
            is_date = col_def is not None and col_def.type == "date"

            # Obtener valor numerico si aplica
            num_val = None
            try:
                num_val = float(str(raw).replace(",", ""))
            except (ValueError, TypeError):
                pass

            # Para columnas de fecha: valor comparable como datetime.date
            date_val = None
            if is_date:
                date_val = _try_parse_date(raw, getattr(col_def, "format", None))

            if not self._eval_filter(operator, search_text, display, num_val, date_val, is_date):
                return False

        # 2. Filtro contextual (valores exactos)
        for col, allowed_values in self._value_filters.items():
            if col == self._ignore_col:
                continue
            idx = model.index(source_row, col, source_parent)
            val = str(idx.data(Qt.ItemDataRole.DisplayRole))
            if val not in allowed_values:
                return False

        # 3. Filtro de checkbox (columnas type="checkbox")
        for col, state in self._checkbox_filters.items():
            if col == self._ignore_col:
                continue
            idx = model.index(source_row, col, source_parent)
            st = idx.data(Qt.ItemDataRole.CheckStateRole)
            checked = (st == Qt.CheckState.Checked)
            if state is True and not checked:
                return False
            if state is False and checked:
                return False

        return True

    def _eval_filter(self, operator, filter_val, display, num_val,
                    date_val=None, is_date=False):
        """Evalua un filtro con operador.

        Para columnas de fecha (is_date=True) las comparaciones >, <, >=, <=,
        between, = y != se resuelven sobre datetime.date, de modo que el
        usuario puede filtrar escribiendo la fecha (dd/MM/yyyy o ISO).
        """
        fv_lower = filter_val.lower()

        if operator == "contains":
            # Multiples criterios OR separados por ;
            if self._multi_separator in filter_val:
                parts = [p.strip().lower() for p in filter_val.split(self._multi_separator) if p.strip()]
                return any(p in display.lower() for p in parts)
            return fv_lower in display.lower()

        elif operator == "not contains":
            return fv_lower not in display.lower()

        elif operator == "=":
            if is_date:
                fv = _try_parse_date(filter_val)
                if date_val is not None and fv is not None:
                    return date_val == fv
            return display.lower() == fv_lower

        elif operator == "!=":
            if is_date:
                fv = _try_parse_date(filter_val)
                if date_val is not None and fv is not None:
                    return date_val != fv
            return display.lower() != fv_lower

        elif operator in (">", "<", ">=", "<="):
            if is_date:
                if date_val is None:
                    return False
                fv_date = _try_parse_date(filter_val)
                if fv_date is None:
                    return False
                if operator == ">":
                    return date_val > fv_date
                elif operator == "<":
                    return date_val < fv_date
                elif operator == ">=":
                    return date_val >= fv_date
                elif operator == "<=":
                    return date_val <= fv_date
            if num_val is None:
                return False
            try:
                fv_num = float(filter_val)
            except ValueError:
                return False
            if operator == ">":
                return num_val > fv_num
            elif operator == "<":
                return num_val < fv_num
            elif operator == ">=":
                return num_val >= fv_num
            elif operator == "<=":
                return num_val <= fv_num

        elif operator == "between":
            parts = filter_val.split(",")
            if len(parts) == 2:
                if is_date:
                    if date_val is None:
                        return False
                    lo = _try_parse_date(parts[0].strip())
                    hi = _try_parse_date(parts[1].strip())
                    if lo is not None and hi is not None:
                        return lo <= date_val <= hi
                    return False
                if num_val is not None:
                    try:
                        return float(parts[0]) <= num_val <= float(parts[1])
                    except ValueError:
                        return False

        return True