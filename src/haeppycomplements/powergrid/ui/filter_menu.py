"""Menú contextual del encabezado: ordenar, filtrar tipo Excel y acciones."""

import os
import re
import tempfile

from PySide6.QtCore import QDate, QLocale, Qt, Signal
from PySide6.QtGui import QActionGroup, QIcon
from PySide6.QtWidgets import (
    QMenu, QWidgetAction, QLabel, QLineEdit, QPushButton,
    QHBoxLayout, QVBoxLayout, QWidget, QListWidget, QListWidgetItem,
    QTreeWidget, QTreeWidgetItem,
)


_RESOURCES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources")

# ============================================================================
# ICONOS PARAMETRIZABLES
# ============================================================================
# PowerGrid trae iconos por defecto, pero el desarrollador puede reemplazarlos
# por acción y por estado sin tocar el código de la librería:
#
#   grid.set_menu_icons({
#       "asc":  {"normal": "sort_up.svg", "checked": "check.svg"},
#       "copy": {"normal": ("clipboard.svg", "#3b82f6")},
#   })
#
#   menu.act_asc.icons(normal="sort_up.svg", checked="check.svg")
#
# Cada especificación puede ser:
#   - str        : nombre de un SVG de PowerGrid/resources o ruta absoluta.
#   - (str, str) : SVG + color hex para tintarlo.
#   - None       : restaurar el default del nivel superior.
# ============================================================================

# Claves de acción y estados de icono soportados.
MENU_ACTION_KEYS = ("asc", "desc", "clear", "copy", "filters", "export")
MENU_ICON_STATES = ("normal", "checked", "selected", "selected_checked", "disabled")

# Valores por defecto de PowerGrid (mismos iconos de siempre).
MENU_ICON_DEFAULTS = {
    "asc":     {"normal": "sort_up.svg",       "checked": "sort_up_active.svg"},
    "desc":    {"normal": "sort_down.svg",     "checked": "sort_down_active.svg"},
    "clear":   {"normal": "sort_clear.svg"},
    "copy":    {"normal": "clipboard.svg"},
    "filters": {"normal": "filter_funnel.svg", "checked": "not_filter_funnel.svg"},
    "export":  {"normal": "excel.svg"},
}

_ICON_CACHE_DIR = os.path.join(tempfile.gettempdir(), "PowerGrid", "icons")
_FILL_RE = re.compile(r'fill="#[0-9a-fA-F]{3,8}"')
_tinted_icon_cache = {}


def _normalize_spec(spec):
    """Normaliza una especificación de icono (str | (str, color) | None)."""
    if spec is None:
        return None
    if isinstance(spec, str):
        return (spec, None)
    if isinstance(spec, (tuple, list)) and len(spec) == 2:
        return (str(spec[0]), spec[1])
    raise TypeError(f"Especificación de icono inválida: {spec!r}")


def _resolve_svg_path(name):
    """Resuelve un nombre: primero PowerGrid/resources, si no, la ruta dada."""
    if not os.path.isabs(name):
        builtin = os.path.join(_RESOURCES_DIR, name)
        if os.path.exists(builtin):
            return builtin
    return name


def _tint_svg(svg_path, color):
    """Copia del SVG con su color de relleno cambiado (cacheada en %TEMP%)."""
    os.makedirs(_ICON_CACHE_DIR, exist_ok=True)
    base = os.path.splitext(os.path.basename(svg_path))[0]
    out = os.path.join(_ICON_CACHE_DIR, f"{base}_{color.lstrip('#').lower()}.svg")
    if not os.path.exists(out):
        with open(svg_path, "r", encoding="utf-8") as f:
            text = f.read()
        tinted = _FILL_RE.sub(f'fill="{color}"', text)
        if 'fill="' not in tinted:
            tinted = re.sub(r"<path\b", f'<path fill="{color}"', tinted, count=1)
        with open(out, "w", encoding="utf-8") as f:
            f.write(tinted)
    return out


def _icon_for(spec):
    """Devuelve el QIcon de una especificación (con caché de tintado)."""
    if spec is None:
        return QIcon()
    name, color = spec
    svg_path = _resolve_svg_path(name)
    if not color:
        return QIcon(svg_path)
    key = (os.path.abspath(svg_path), color.lower())
    if key not in _tinted_icon_cache:
        _tinted_icon_cache[key] = _tint_svg(svg_path, color)
    return QIcon(_tinted_icon_cache[key])


def _iter_tree_leaves(item):
    """Itera los items hoja (sin hijos) de un QTreeWidgetItem."""
    for i in range(item.childCount()):
        child = item.child(i)
        if child.childCount():
            yield from _iter_tree_leaves(child)
        else:
            yield child


class _ActionIconProxy:
    """Azúcar sintáctico: menu.act_asc.icons(normal=..., checked=...)."""

    def __init__(self, menu, action_key):
        self._menu = menu
        self._key = action_key

    def icons(self, **states):
        return self._menu.action_icons(self._key, **states)


class HeaderContextMenu(QMenu):
    """Menú contextual del encabezado.

    Secciones:
      - Ordenar (Ascendente / Descendente / Quitar orden)
      - Acciones (copiar tabla, mostrar/ocultar fila de filtros, exportar)
      - Filtrar por {columna} (tipo Excel: buscador + lista de checkboxes)
    """

    valueFilterChanged = Signal(int, list)      # col, valores seleccionados (Aplicar)
    sortRequested = Signal(int, object)         # col, Qt.SortOrder | None (quitar orden)
    copyTableRequested = Signal()
    filterRowToggleRequested = Signal(bool)     # estado deseado de la fila de filtros
    exportExcelRequested = Signal()             # pide exportar la vista a Excel
    clearFilterRequested = Signal(int)          # quita el filtro de valores de la columna

    def __init__(self, col, col_name, values, parent=None,
                 current_sort=None, filter_row_visible=None,
                 filter_section=True, menu_icons=None, selected_values=None,
                 col_type="text", date_format=None):
        super().__init__(parent)
        self._col = col
        self._list = None
        self._tree = None
        self._col_type = col_type
        self._date_format = date_format
        self._updating_tree = False
        # None = sin filtro (todo marcado); set (incluso vacio) = filtro actual
        self._selected_values = None if selected_values is None else set(str(v) for v in selected_values)
        self._icons = {}   # overrides por instancia: clave -> {estado: spec}
        self._table_icons = {
            k: {s: _normalize_spec(sp) for s, sp in v.items()}
            for k, v in (menu_icons or {}).items()
        }
        self._hovered_action = None

        # --- Ordenar ---
        self._add_section("Ordenar")
        self._act_asc = self.addAction("Ascendente")
        self._act_desc = self.addAction("Descendente")
        self._act_clear = self.addAction("Quitar orden")
        self._act_asc.setCheckable(True)
        self._act_desc.setCheckable(True)
        self._act_clear.setEnabled(False)
        if current_sort is not None:
            sec, order = current_sort
            if sec == col:
                if order == Qt.SortOrder.AscendingOrder:
                    self._act_asc.setChecked(True)
                elif order == Qt.SortOrder.DescendingOrder:
                    self._act_desc.setChecked(True)
                self._act_clear.setEnabled(True)
        self._act_asc.triggered.connect(
            lambda: self.sortRequested.emit(col, Qt.SortOrder.AscendingOrder))
        self._act_desc.triggered.connect(
            lambda: self.sortRequested.emit(col, Qt.SortOrder.DescendingOrder))
        self._act_clear.triggered.connect(
            lambda: self.sortRequested.emit(col, None))

        # --- Acciones ---
        self._add_section("Acciones")
        self._act_copy = self.addAction("Copiar tabla al portapapeles")
        self._act_copy.triggered.connect(self.copyTableRequested.emit)
        self._act_filters = self.addAction("Mostrar fila de filtros")
        self._act_filters.setCheckable(True)
        if filter_row_visible is not None:
            self._act_filters.setChecked(bool(filter_row_visible))
            self._act_filters.setText(
                "Ocultar fila de filtros" if filter_row_visible
                else "Mostrar fila de filtros")
        self._act_filters.toggled.connect(self.filterRowToggleRequested.emit)
        # Exportar a Excel: exporta la vista actual (filtros + columnas visibles).
        self._act_export = self.addAction("Exportar a Excel...")
        self._act_export.triggered.connect(self.exportExcelRequested.emit)

        # --- Filtro tipo Excel ---
        if filter_section and values:
            self._build_filter_section(col_name, values, self._selected_values)

        # Asc/Desc son excluyentes: solo un orden activo a la vez.
        self._sort_group = QActionGroup(self)
        self._sort_group.setExclusive(True)
        self._sort_group.addAction(self._act_asc)
        self._sort_group.addAction(self._act_desc)

        self._act_asc.triggered.connect(self._apply_icons)
        self._act_desc.triggered.connect(self._apply_icons)
        self._act_filters.toggled.connect(self._apply_icons)

        # Iconos: defaults de PowerGrid o personalizados (menu_icons / action_icons).
        self._apply_icons()
        self._setup_hover()

    # ----------------------------------------------------------- Proxies
    @property
    def act_asc(self):
        return _ActionIconProxy(self, "asc")

    @property
    def act_desc(self):
        return _ActionIconProxy(self, "desc")

    @property
    def act_clear(self):
        return _ActionIconProxy(self, "clear")

    @property
    def act_copy(self):
        return _ActionIconProxy(self, "copy")

    @property
    def act_filters(self):
        return _ActionIconProxy(self, "filters")

    @property
    def act_export(self):
        return _ActionIconProxy(self, "export")

    def action_icons(self, action_key, **states):
        """Configura iconos personalizados por estado para una acción del menú.

        Args:
            action_key: clave de la acción (asc, desc, clear, copy, filters, export).
            **states: normal=..., checked=..., selected=..., selected_checked=...,
                disabled=...
                Cada valor puede ser:
                  - str: nombre de un SVG de PowerGrid/resources o ruta absoluta.
                  - (str, color): SVG + color hex para tintarlo.
                  - None: restaurar el default del nivel superior.

        Ejemplo:
            menu.act_asc.icons(normal="sort_up.svg", checked="check.svg")
        """
        if action_key not in MENU_ACTION_KEYS:
            raise ValueError(
                f"Acción desconocida: {action_key!r}. "
                f"Válidas: {', '.join(MENU_ACTION_KEYS)}")
        cfg = self._icons.setdefault(action_key, {})
        for state, spec in states.items():
            if state not in MENU_ICON_STATES:
                raise ValueError(
                    f"Estado desconocido: {state!r}. "
                    f"Válidos: {', '.join(MENU_ICON_STATES)}")
            cfg[state] = _normalize_spec(spec)
        self._apply_icons()
        return self

    # ----------------------------------------------------------- Iconos
    def _resolve_icon(self, action_key, state):
        """Resolución con precedencia: instancia > tabla > default."""
        cfg = self._icons.get(action_key) or {}
        if state in cfg and cfg[state] is not None:
            return cfg[state]
        tbl = self._table_icons.get(action_key) or {}
        if state in tbl and tbl[state] is not None:
            return tbl[state]
        defaults = MENU_ICON_DEFAULTS.get(action_key) or {}
        if state in defaults:
            return _normalize_spec(defaults[state])
        return None

    def _current_spec(self, action_key, action):
        """Spec del icono para el estado actual de la accion (incluye hover).

        Precedencia: selected_checked (hover + marcada) > selected (hover) >
        checked > normal.
        """
        hovered = action is self._hovered_action
        if hovered and action.isCheckable() and action.isChecked():
            spec = self._resolve_icon(action_key, "selected_checked")
            if spec is not None:
                return spec
        if hovered:
            spec = self._resolve_icon(action_key, "selected")
            if spec is not None:
                return spec
        if action.isCheckable() and action.isChecked():
            spec = self._resolve_icon(action_key, "checked")
            if spec is not None:
                return spec
        return self._resolve_icon(action_key, "normal")

    def _apply_icons(self):
        """Aplica a cada acción el icono que corresponde a su estado actual."""
        for key in MENU_ACTION_KEYS:
            action = getattr(self, f"_act_{key}", None)
            if action is None:
                continue
            if not action.isEnabled():
                disabled = self._resolve_icon(key, "disabled")
                if disabled is not None:
                    self._set_icon_no_gray(action, disabled)
                else:
                    action.setIcon(_icon_for(self._resolve_icon(key, "normal")))
                continue
            action.setIcon(_icon_for(self._current_spec(key, action)))

    def _set_icon_no_gray(self, action, spec):
        """Icono explícito para estado deshabilitado, sin el grisado de Qt."""
        icon = _icon_for(spec)
        pm = icon.pixmap(16, 16)
        icon.addPixmap(pm, QIcon.Mode.Disabled, QIcon.State.Off)
        action.setIcon(icon)

    def _setup_hover(self):
        """Estado 'selected': icono distinto mientras el mouse pasa por el item."""
        self.hovered.connect(self._on_action_hovered)
        self.aboutToHide.connect(self._reset_hover)

    def _on_action_hovered(self, action):
        if self._hovered_action is not None and self._hovered_action is not action:
            self._hovered_action = None
            self._apply_icons()
        self._hovered_action = action
        for key in MENU_ACTION_KEYS:
            act = getattr(self, f"_act_{key}", None)
            if act is action:
                spec = self._current_spec(key, act)
                if spec is not None:
                    act.setIcon(_icon_for(spec))
                return

    def leaveEvent(self, event):
        """Al salir el mouse del menú se restaura el icono del item hovered."""
        super().leaveEvent(event)
        if self._hovered_action is not None:
            self._reset_hover()

    def _reset_hover(self):
        self._hovered_action = None
        self._apply_icons()

    # ------------------------------------------------------------------ UI
    def _add_section(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet("font-weight: bold; border-radius: 4px; color: #555; padding: 4px 8px 0px 8px;")
        wa = QWidgetAction(self)
        wa.setDefaultWidget(lbl)
        self.addAction(wa)
        self.addSeparator()

    def _build_filter_section(self, col_name, values, selected_values=None):
        """Seccion tipo Excel: buscador + lista/arbol de checks + botones.

        Flujo: Buscar (solo visibilidad) -> Seleccionar -> Aplicar/Cancelar.
        """
        self._add_section(f"Filtrar por {col_name}")
        self._all_values = sorted(values, key=str)
        self._updating_tree = False

        # Caja de busqueda: solo determina QUE valores se muestran.
        self._search = QLineEdit()
        self._search.setPlaceholderText("Buscar valor...")
        sa = QWidgetAction(self)
        sa.setDefaultWidget(self._search)
        self.addAction(sa)
        self._search.textChanged.connect(self._filter_values)

        # Barra 1: seleccion de visibles + quitar filtro
        toolbar = QWidget()
        tl = QHBoxLayout(toolbar)
        tl.setContentsMargins(8, 0, 8, 0)
        btn_all = QPushButton("Seleccionar todo")
        btn_all.setFixedHeight(22)
        btn_all.clicked.connect(self._select_all)
        tl.addWidget(btn_all)
        btn_none = QPushButton("Ninguno")
        btn_none.setFixedHeight(22)
        btn_none.clicked.connect(self._select_none)
        tl.addWidget(btn_none)
        self._btn_clear = QPushButton("Quitar filtro")
        self._btn_clear.setFixedHeight(22)
        self._btn_clear.clicked.connect(self._clear_filter)
        self._btn_clear.setEnabled(selected_values is not None)
        tl.addWidget(self._btn_clear)
        ta2 = QWidgetAction(self)
        ta2.setDefaultWidget(toolbar)
        self.addAction(ta2)

        # Lista plana (texto/número) o arbol jerarquico (fechas)
        if self._col_type == "date":
            self._tree = QTreeWidget()
            self._tree.setHeaderHidden(True)
            self._tree.setColumnCount(1)
            self._tree.setMinimumWidth(220)
            self._tree.setMaximumHeight(240)
            la = QWidgetAction(self)
            la.setDefaultWidget(self._tree)
            self.addAction(la)
            self._build_date_tree(selected_values)
            self._tree.itemChanged.connect(self._on_tree_item_changed)
        else:
            self._list = QListWidget()
            self._list.setMinimumWidth(220)
            self._list.setMaximumHeight(220)
            la = QWidgetAction(self)
            la.setDefaultWidget(self._list)
            self.addAction(la)
            for v in self._all_values:
                item = QListWidgetItem(str(v))
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(
                    Qt.CheckState.Checked
                    if (selected_values is None or str(v) in selected_values)
                    else Qt.CheckState.Unchecked)
                self._list.addItem(item)

        # Barra 2: aplicar / cancelar
        apply_bar = QWidget()
        al = QHBoxLayout(apply_bar)
        al.setContentsMargins(8, 0, 8, 0)
        btn_apply = QPushButton("Aplicar")
        btn_apply.setFixedHeight(24)
        btn_apply.clicked.connect(self._apply_filter)
        al.addWidget(btn_apply)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setFixedHeight(24)
        btn_cancel.clicked.connect(self.close)
        al.addWidget(btn_cancel)
        aa = QWidgetAction(self)
        aa.setDefaultWidget(apply_bar)
        self.addAction(aa)

    # ------------------------------------------------------- Filtro Excel
    def _apply_filter(self):
        """Aplica la seleccion actual al filtro de la columna y cierra el menu."""
        self.valueFilterChanged.emit(self._col, self._collect_selected())
        self.close()

    def _clear_filter(self):
        """Quita por completo el filtro de valores de esta columna."""
        self.clearFilterRequested.emit(self._col)
        self.close()

    def _collect_selected(self):
        """Valores marcados (visibles y ocultos por la busqueda)."""
        if self._tree is not None:
            return [leaf.text(0)
                    for leaf in _iter_tree_leaves(self._tree.invisibleRootItem())
                    if leaf.checkState(0) == Qt.CheckState.Checked]
        if self._list is not None:
            return [self._list.item(i).text()
                    for i in range(self._list.count())
                    if self._list.item(i).checkState() == Qt.CheckState.Checked]
        return []

    def _filter_values(self, text):
        if self._tree is not None:
            self._filter_tree(text)
        elif self._list is not None:
            text = text.lower()
            for i in range(self._list.count()):
                self._list.item(i).setHidden(
                    text not in self._list.item(i).text().lower())

    def _filter_tree(self, text):
        """Busqueda sobre el arbol de fechas: oculta ramas sin coincidencias."""
        text = text.lower()
        root = self._tree.invisibleRootItem()
        for i in range(root.childCount()):
            year_item = root.child(i)
            year_match = text in year_item.text(0).lower()
            year_any = year_match
            for j in range(year_item.childCount()):
                month_item = year_item.child(j)
                month_match = text in month_item.text(0).lower()
                month_any = month_match
                for k in range(month_item.childCount()):
                    date_item = month_item.child(k)
                    date_match = text in date_item.text(0).lower()
                    date_item.setHidden(not date_match)
                    month_any = month_any or date_match
                month_item.setHidden(not month_any)
                month_item.setExpanded(month_any and text != "")
                year_any = year_any or month_any
            year_item.setHidden(not year_any)
            year_item.setExpanded(year_any and text != "")

    def _select_all(self):
        """Selecciona solo los valores VISIBLES segun la busqueda del menu."""
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Checked, only_visible=True)
        else:
            for i in range(self._list.count()):
                item = self._list.item(i)
                if not item.isHidden():
                    item.setCheckState(Qt.CheckState.Checked)

    def _select_none(self):
        if self._tree is not None:
            self._set_tree_leaves_state(Qt.CheckState.Unchecked, only_visible=False)
        else:
            for i in range(self._list.count()):
                self._list.item(i).setCheckState(Qt.CheckState.Unchecked)

    # ------------------------------------------------ Arbol de fechas (date)
    def _build_date_tree(self, selected_values):
        """Arbol jerarquico Ano -> Mes -> Fecha desde los valores disponibles."""
        fmt = self._date_format or "dd/MM/yyyy"
        # None = sin filtro (todas marcadas); set (incluso vacio) = filtro actual
        selected = None if selected_values is None else set(selected_values)
        groups = {}      # year -> month -> [date_str]
        ungrouped = []   # valores no parseables
        for v in self._all_values:
            d = QDate.fromString(str(v), fmt)
            if d.isValid():
                groups.setdefault(d.year(), {}).setdefault(d.month(), []).append(str(v))
            else:
                ungrouped.append(str(v))

        root = self._tree.invisibleRootItem()
        for year in sorted(groups):
            yitem = QTreeWidgetItem([str(year)])
            yitem.setFlags(yitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(yitem)
            for month in sorted(groups[year]):
                mitem = QTreeWidgetItem([self._month_name(month)])
                mitem.setFlags(mitem.flags() | Qt.ItemFlag.ItemIsUserCheckable
                               | Qt.ItemFlag.ItemIsAutoTristate)
                yitem.addChild(mitem)
                for date_str in sorted(groups[year][month]):
                    ditem = QTreeWidgetItem([date_str])
                    ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    ditem.setCheckState(
                        0, Qt.CheckState.Checked
                        if (selected is None or date_str in selected)
                        else Qt.CheckState.Unchecked)
                    mitem.addChild(ditem)
        if ungrouped:
            oitem = QTreeWidgetItem(["Otros"])
            oitem.setFlags(oitem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            root.addChild(oitem)
            for v in sorted(ungrouped):
                ditem = QTreeWidgetItem([v])
                ditem.setFlags(ditem.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                ditem.setCheckState(
                    0, Qt.CheckState.Checked
                    if (selected is None or v in selected)
                    else Qt.CheckState.Unchecked)
                oitem.addChild(ditem)
        self._recompute_all()
        # Contraido por defecto: solo se ven los anios; meses y fechas se
        # expanden a demanda (expandToDepth(0) = raiz visible, sin abrir).
        self._tree.expandToDepth(0)

    @staticmethod
    def _month_name(month):
        name = QLocale().monthName(month)
        return name[:1].upper() + name[1:] if name else str(month)

    def _aggregate_children(self, item):
        """Estado del padre segun sus hijos: Checked, Unchecked o PartiallyChecked."""
        states = [item.child(i).checkState(0) for i in range(item.childCount())]
        if not states:
            return item.checkState(0)
        if all(s == Qt.CheckState.Checked for s in states):
            return Qt.CheckState.Checked
        if all(s == Qt.CheckState.Unchecked for s in states):
            return Qt.CheckState.Unchecked
        return Qt.CheckState.PartiallyChecked

    def _recompute_all(self):
        """Recompone el estado (parcial/check) de todos los padres del arbol."""
        self._updating_tree = True
        try:
            def recompute(item):
                for i in range(item.childCount()):
                    recompute(item.child(i))
                if item.childCount():
                    item.setCheckState(0, self._aggregate_children(item))
            recompute(self._tree.invisibleRootItem())
        finally:
            self._updating_tree = False

    def _set_tree_leaves_state(self, state, only_visible=False):
        """Aplica un estado a las hojas del arbol (opcionalmente solo visibles)."""
        self._updating_tree = True
        try:
            for leaf in _iter_tree_leaves(self._tree.invisibleRootItem()):
                if only_visible and leaf.isHidden():
                    continue
                leaf.setCheckState(0, state)
        finally:
            self._updating_tree = False
        self._recompute_all()

    def _on_tree_item_changed(self, item, column):
        """Propaga la seleccion por la jerarquia de fechas (arriba y abajo)."""
        if self._updating_tree:
            return
        state = item.checkState(0)
        self._updating_tree = True
        try:
            if item.childCount() and state in (Qt.CheckState.Checked,
                                               Qt.CheckState.Unchecked):
                # marcar/desmarcar un padre propaga a toda su descendencia
                for i in range(item.childCount()):
                    child = item.child(i)
                    if child.childCount():
                        for j in range(child.childCount()):
                            child.child(j).setCheckState(0, state)
                    child.setCheckState(0, state)
            # recomponer el estado de los ancestros
            parent = item.parent()
            while parent is not None:
                parent.setCheckState(0, self._aggregate_children(parent))
                parent = parent.parent()
        finally:
            self._updating_tree = False


# Alias de compatibilidad (nombre historico del popup de filtro del header).
FilterContextMenu = HeaderContextMenu
