"""Fila de filtro integrada en un QTableView separado (frozen)."""

from PySide6.QtWidgets import QLineEdit, QPushButton, QMenu, QComboBox, QStyledItemDelegate
from PySide6.QtCore import Signal, Qt, QRect, QObject

# Operadores disponibles
OPERADORES = [
    ("contains",     "contains"),
    ("not contains", "not contains"),
    ("=",            "="),
    ("!=",           "!="),
    (">",            ">"),
    ("<",            "<"),
    (">=",           ">="),
    ("<=",           "<="),
    ("between",      "between"),
]

ETIQUETAS_OP = {
    "contains": "c",
    "not contains": "!c",
    "=": "=",
    "!=": "!=",
    ">": ">",
    "<": "<",
    ">=": ">=",
    "<=": "<=",
    "between": "<>",
}


class _ComboItemDelegate(QStyledItemDelegate):
    """Delegate con altura de item fija para popups de QComboBox compactos.

    Garantiza un alto de item razonable aunque el QSS o la version de Qt
    inflen el sizeHint (bug QTBUG-69751 del padding en QComboBox::item).
    """

    ITEM_HEIGHT = 22

    def sizeHint(self, option, index):
        sh = super().sizeHint(option, index)
        sh.setHeight(self.ITEM_HEIGHT)
        return sh


class FilterRowManager(QObject):
    """
    Gestiona los QLineEdit de filtro dentro de la tabla de filtros (frozen).
    Los widgets se posicionan como hijos del viewport de la tabla de filtros.
    """

    filterChanged = Signal(int, str, str)  # col, operador, texto
    checkFilterChanged = Signal(int, object)  # col, estado: None=Todo, True=Marcado, False=Desmarcado

    def __init__(self, filter_table, header, columns, visible=True, row_height=24):
        super().__init__(filter_table)
        self._filter_table = filter_table
        self._header = header
        self._columns = columns
        self._edits = {}
        self._op_buttons = {}
        self._operators = {}
        self._combos = {}  # col -> QComboBox (solo columnas type="checkbox")
        self._visible = visible
        self._row_height = row_height

        # Crear widgets para cada columna
        for col, col_def in enumerate(columns):
            self._create_filter_widgets(col, col_def)

        self._posicionar_filtros()

        # Reposicionar al redimensionar columnas
        header.sectionResized.connect(self._on_section_resized)
        header.sectionMoved.connect(self._posicionar_filtros)
        header.geometriesChanged.connect(self._posicionar_filtros)

    def _create_filter_widgets(self, col, col_def):
        """Crea los widgets de filtro para una columna.

        Para columnas type="checkbox" se crea un QComboBox con
        Todos / Marcado / Desmarcado. Para el resto, boton de operador + QLineEdit.
        """
        if col_def.type == "checkbox":
            combo = QComboBox(self._filter_table)
            combo.addItems(["Todos", "Marcado", "Desmarcado"])
            combo.setToolTip("Filtro: Todos / Marcado / Desmarcado")
            # Popup compacto y deterministico: como maximo las 3 opciones y
            # items de altura fija (evita el popup a pantalla completa).
            combo.setMaxVisibleItems(3)
            combo.setItemDelegate(_ComboItemDelegate(combo))
            combo.currentIndexChanged.connect(lambda i, c=col: self._emit_check_filter(c, i))
            self._combos[col] = combo
            return

        op_default = col_def.filter_operator
        btn_op = QPushButton(self._filter_table)
        btn_op.setText(ETIQUETAS_OP.get(op_default, op_default))
        #btn_op.setFixedSize(22, 24)
        btn_op.setToolTip(f"Operador: {op_default}")
        btn_op.clicked.connect(lambda checked, c=col: self._mostrar_menu_operador(c))
        self._op_buttons[col] = btn_op
        self._operators[col] = op_default

        edit = QLineEdit(self._filter_table)
        edit.setPlaceholderText(col_def.name)
        edit.setClearButtonEnabled(True)
        edit.textChanged.connect(lambda text, c=col: self._emit_filter(c))
        self._edits[col] = edit

    def _posicionar_filtros(self):
        """Posiciona los filtros en la fila 0 de la tabla de filtros."""
        hdr = self._header
        for col in range(len(self._columns)):
            x = hdr.sectionViewportPosition(col)
            w = hdr.sectionSize(col)
            visible = self._visible and not hdr.isSectionHidden(col)

            # Combo de filtro para columnas checkbox
            if col in self._combos:
                combo = self._combos[col]
                combo.setVisible(visible)
                if visible:
                    xcombo = x + 16
                    combo.setGeometry(xcombo, 0, max(20, w), self._row_height)
                continue

            if col in self._edits and col in self._op_buttons:
                self._edits[col].setVisible(visible)
                self._op_buttons[col].setVisible(visible)

                if visible:
                    """
                    ===============================================================================================
                    --- xop_button = x + n ---
                    x: Posicion horizontal del borde izquierdo de la columna
                    n: Corresponde a la separación inicial de los filtros del borde izquierdo
                    20260730: Corresponde a la separación inicial de los filtros del borde izquierdo
                    Los demas valores de posicionamiento se calculan en base al ancho de la columna y el ancho del boton de operador
                    ===============================================================================================
                    --- setGeometry(PositionX, PositionY, Width, Height) ---
                    PositionX: Posicion horizontal del widget (QLineEdit o QPushButton)
                    PositionY: Posicion vertical del widget (QLineEdit o QPushButton)
                    Width: Ancho del widget (QLineEdit o QPushButton)
                    Height: Alto del widget (QLineEdit o QPushButton)
                    ===============================================================================================
                    --- wop_buttons ---
                    wop_buttons: Ancho del boton de operador (QPushButton)
                    ===============================================================================================
                    --- edit_w ---
                    edit_w: Ancho del QLineEdit
                    ===============================================================================================
                    """
                    xop_button = x + 16                                  
                    self._op_buttons[col].setGeometry(xop_button , 0, 24, self._row_height)         
                    wop_buttons = self._op_buttons[col].width()
                    edit_w = max(20, w - wop_buttons) 
                    self._edits[col].setGeometry(xop_button + wop_buttons, 0, edit_w, self._row_height) 

    def _on_section_resized(self, col, old, new):
        self._posicionar_filtros()

    def _mostrar_menu_operador(self, col):
        menu = QMenu(self._filter_table)
        actual = self._operators.get(col, "contains")
        for key, label in OPERADORES:
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(key == actual)
            action.setData(key)
        btn = self._op_buttons[col]
        action = menu.exec(btn.mapToGlobal(btn.rect().bottomLeft()))
        if action:
            nuevo_op = action.data()
            self._operators[col] = nuevo_op
            self._op_buttons[col].setText(ETIQUETAS_OP.get(nuevo_op, nuevo_op))
            self._op_buttons[col].setToolTip(f"Operador: {nuevo_op}")
            self._emit_filter(col)

    def _emit_filter(self, col):
        op = self._operators.get(col, "contains")
        text = self._edits[col].text()
        self.filterChanged.emit(col, op, text)

    def _emit_check_filter(self, col, index):
        """Traduce el indice del combo a estado: 0->None, 1->True, 2->False."""
        state = {0: None, 1: True, 2: False}.get(index)
        self.checkFilterChanged.emit(col, state)

    def set_visible(self, visible):
        self._visible = visible
        self._posicionar_filtros()

    def is_visible(self):
        return self._visible

    def clear(self):
        for edit in self._edits.values():
            edit.blockSignals(True)
            edit.clear()
            edit.blockSignals(False)
        for combo in self._combos.values():
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        for col, col_def in enumerate(self._columns):
            if col in self._op_buttons:
                self._operators[col] = col_def.filter_operator
                self._op_buttons[col].setText(ETIQUETAS_OP.get(col_def.filter_operator, col_def.filter_operator))
        for col in list(self._edits.keys()):
            self._emit_filter(col)
        for col in list(self._combos.keys()):
            self.checkFilterChanged.emit(col, None)