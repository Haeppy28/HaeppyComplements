"""PowerTableView - Tabla de datos + filtros dentro de QScrollArea, scroll nativo."""

import os
import re
import tempfile

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea, QTableView, QHeaderView,
    QAbstractItemView, QStyle, QStyleOptionViewItem, QStyleOptionHeader,
    QSplitter, QMenu, QLabel, QPushButton, QSizePolicy, QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QEvent, QPoint, QRectF, QTimer
from PySide6.QtGui import QImage, QPainter, QGuiApplication
try:
    from PySide6.QtSvg import QSvgRenderer
except ImportError:  # dependencia opcional: si falta, el check se dibuja sin icono
    QSvgRenderer = None

from ..core.model import TableModel
from ..core.proxy import FilterProxyModel
from ..core.delegates import DateDelegate, NumberDelegate, ComboDelegate
from ..core.column_def import ColumnDef
from .filter_row import FilterRowManager
from .filter_menu import FilterContextMenu, HeaderContextMenu
from .summary_bar import SummaryBar


"""
===========================================================================================================
    CÓDIGO PARA RENDERIZAR ICONOS UTILIZADOS EN POWERGRID
===========================================================================================================
"""
# Icono de la palomita del estado marcado (checkbox en celdas del QTableView).
# El token __CHECK_ICON__ en la hoja de estilos se reemplaza en runtime con la
# ruta de un PNG generado a partir del SVG, para no depender del directorio de
# trabajo de la aplicacion.
_CHECK_ICON_PATH = os.path.join(os.path.dirname(__file__), "..", "resources", "check_white.svg")
_CHECK_ICON_TOKEN = "__CHECK_ICON__"

# Icono de flecha hacia abajo para botones expandible (QComboBox, QMenu). 
# Se usa un PNG plano para evitar problemas de renderizado de SVG en algunos builds.
_ROW_DOWN_ICON_PATH = os.path.join(os.path.dirname(__file__), "..", "resources", "row_down_white.svg")
_ROW_DOWN_ICON_TOKEN = "__ROW_DOWN_ICON__"

# Paleta de color por tokens: cada __TOKEN__ presente en el .qss se reemplaza
# aqui en set_style(). Centraliza la identidad cromatica de default_style.qss:
# editar este dict (o la cabecera del .qss) retematiza todo PowerGrid.
_QSS_COLOR_TOKENS = {
    "__BRAND_DEEP__": "#7A8396",
    "__BRAND_MID__": "#A1A8B9",
    "__BRAND_PRESSED__": "#5E6474",
    "__BRAND_ACCENT__": "#8F97AB",
    "__SURFACE_BASE__": "#FAFCFC",
    "__SURFACE_ALT__": "#F6F7F8",
    "__SURFACE_HOVER__": "#E8F2F2",
    "__SURFACE_SEL__": "#CCCFD8",
    "__SURFACE_FOCUS__": "#A1A8B9",
    "__SURFACE_MENU__": "#A1A8B9",
    "__BORDER_STRONG__": "#F2F2F2",
    "__BORDER_MID__": "#F0F1F1",
    "__BORDER_SUBTLE__": "#F6F7F8",
    "__TEXT_PRIMARY__": "#1B1C1F",
    "__TEXT_ON_BRAND__": "#FFFFFF",
    "__TEXT_ON_SEL__": "#1B1C1F",
    "__TEXT_MUTED__": "#CCCFD8",
    "__SCROLL_TRACK__": "#EEF4F4",
    "__SCROLL_THUMB__": "#CCCFD8",
    "__SCROLL_HOVER__": "#A1A8B9",
    "__SCROLL_BTN__": "#DDE9EA",
    "__TOOLTIP_BG__": "#8F97AB",
    "__TOOLTIP_TEXT__": "#EEF4F4",
    "__TOOLTIP_BORDER__": "#F2F2F2",
    "__DANGER__": "#C0392B",
    "__SCROLL_PRESSED__": "#A8B6B9",
}

# Estilos default incluidos en PowerGrid (carpeta styles/).
# setup_table(style_preset=...) o grid.set_style_preset(...) los seleccionan.
_STYLE_PRESETS = {
    "modern_gray": "default_style.qss",
    "modern_blue": "modern_blue.qss",
    "modern_teal": "modern_teal.qss",
    "dark_blue": "dark_blue.qss",
    "violaceo_blue" : "violaceo_blue.qss"
}
_STYLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "styles")


def _parse_color_tokens(qss):
    """Lee la paleta ``__TOKEN__ = #hex`` declarada en el propio .qss."""
    return dict(re.findall(r"(__[A-Z0-9_]+__)\s*=\s*(#[0-9a-fA-F]{6})", qss or ""))

# Placeholders {Columna} para el titulo dinamico de las subtablas.
_TITLE_PATTERN = re.compile(r'[{]([^}]+)[}]')

def _render_svg_to_png(svg_path, png_name):
    """Renderiza un SVG a un PNG temporal y devuelve su ruta plana.

    Qt Style Sheets NO soporta SVG en la propiedad image/border-image en
    algunos builds, por lo que el SVG se rasteriza con QSvgRenderer.
    """
    if QSvgRenderer is None:
        return ""
    renderer = QSvgRenderer(os.path.abspath(svg_path))
    if not renderer.isValid():
        return ""
    size = renderer.defaultSize()
    w = max(size.width(), 1)
    h = max(size.height(), 1)
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    cache_dir = os.path.join(tempfile.gettempdir(), "PowerGrid")
    os.makedirs(cache_dir, exist_ok=True)
    png_path = os.path.join(cache_dir, png_name)
    img.save(png_path, "PNG")
    return png_path.replace("\\", "/")


def _check_icon_url():
    """Renderiza check_white.svg a un PNG temporal y devuelve su ruta plana."""
    return _render_svg_to_png(_CHECK_ICON_PATH, "check_white.png")


def _row_down_icon_url():
    """Renderiza row_down_white.svg a un PNG temporal y devuelve su ruta plana."""
    return _render_svg_to_png(_ROW_DOWN_ICON_PATH, "row_down_white.png")


_RESOURCES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources")

# Flechas del scrollbar (tokens de imagen sustituidos en set_style).
_SCROLL_ICON_TOKENS = {
    "__SCROLL_UP_ICON__": ("scroll_up_white.svg", "scroll_up_white.png"),
    "__SCROLL_DOWN_ICON__": ("row_down_white.svg", "scroll_down_white.png"),
    "__SCROLL_LEFT_ICON__": ("scroll_left_white.svg", "scroll_left_white.png"),
    "__SCROLL_RIGHT_ICON__": ("scroll_right_white.svg", "scroll_right_white.png"),
}


class PowerHeader(QHeaderView):
    """Header con soporte para menu contextual y checkbox "marcar/desmarcar todo".

    En las columnas con type="checkbox" se dibuja un indicador de checkbox en el
    encabezado (estado tri-estado) y al hacer clic en la seccion se marca o
    desmarca toda la columna.
    """

    valueFilterChanged = Signal(int, list)

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setSectionsClickable(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self._source_model = None
        self._owner_view = None
        self._table = None  # PowerTableView dueno (para acciones del menu)

    def set_source_model(self, model):
        self._source_model = model
        if model is not None:
            model.dataChanged.connect(self._on_model_data_changed)
            model.rowsInserted.connect(self._on_model_data_changed)
            model.rowsRemoved.connect(self._on_model_data_changed)
        self.update()

    def set_owner_view(self, view):
        """QTableView que posee este header (para resolver el QSS del indicador)."""
        self._owner_view = view

    def set_table(self, table):
        """PowerTableView dueno: permite al menu del header invocar acciones
        (ordenar, copiar, alternar fila de filtros)."""
        self._table = table

    def _on_model_data_changed(self, *args):
        self.update()

    # ---------------------- Checkbox "marcar/desmarcar todo" ----------------------

    def _header_check_state(self, col):
        """Estado del checkbox del header: Checked / Unchecked / PartiallyChecked."""
        model = self._source_model
        if model is None:
            return Qt.CheckState.Unchecked
        n = model.rowCount()
        if n == 0:
            return Qt.CheckState.Unchecked
        checked = sum(1 for r in range(n) if bool(model.get_raw_value(r, col)))
        if checked == n:
            return Qt.CheckState.Checked
        if checked == 0:
            return Qt.CheckState.Unchecked
        return Qt.CheckState.PartiallyChecked

    def _toggle_all_checked(self, col):
        """Marca todas las filas si no estan todas marcadas; si lo estan, desmarca."""
        model = self._source_model
        if model is None:
            return
        n = model.rowCount()
        all_checked = all(bool(model.get_raw_value(r, col)) for r in range(n)) if n else False
        model.set_all_checkbox(col, not all_checked)

    def paintSection(self, painter, rect, logicalIndex):
        if self._source_model is not None and logicalIndex in self._source_model.checkbox_cols:
            col_def = self._source_model.get_column(logicalIndex)
            if col_def is not None and not col_def.checkable:
                # Checkbox de solo lectura: se pinta la seccion normal (nombre).
                super().paintSection(painter, rect, logicalIndex)
                return
            painter.save()
            try:
                # Fondo de la seccion (sin texto, el checkbox lo reemplaza)
                opt = QStyleOptionHeader()
                self.initStyleOption(opt)
                opt.rect = rect
                opt.text = ""
                self.style().drawControl(QStyle.ControlElement.CE_Header, opt, painter, self)

                # Indicador de checkbox centrado, consistente con las celdas (QSS
                # "PowerTableView QTableView::indicator"). Se pasa el QTableView
                # como widget para que el QSS se resuelva igual que en las celdas.
                widget = self._owner_view if self._owner_view is not None else self
                state = self._header_check_state(logicalIndex)
                ivo = QStyleOptionViewItem()
                ivo.initFrom(self)
                ivo.rect = rect
                ivo.features = QStyleOptionViewItem.ViewItemFeature.HasCheckIndicator
                ivo.checkState = state
                if state == Qt.CheckState.Checked:
                    ivo.state = (QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Item
                                 | QStyle.StateFlag.State_On)
                elif state == Qt.CheckState.Unchecked:
                    ivo.state = (QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Item
                                 | QStyle.StateFlag.State_Off)
                else:
                    ivo.state = (QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Item
                                 | QStyle.StateFlag.State_NoChange)
                cr = self.style().subElementRect(
                    QStyle.SubElement.SE_ItemViewItemCheckIndicator, ivo, widget
                )
                ivo.rect = cr
                self.style().drawPrimitive(
                    QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck, ivo, painter, widget
                )
                # El QSS no dibuja el guion del estado indeterminado (lo reemplaza por
                # completo), asi que se pinta manualmente un guion blanco centrado.
                if state == Qt.CheckState.PartiallyChecked:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(Qt.GlobalColor.white)
                    dash_h = max(2, cr.height() // 4)
                    dash_w = max(4, cr.width() - 6)
                    painter.drawRoundedRect(
                        QRectF(cr.center().x() - dash_w / 2.0,
                               cr.center().y() - dash_h / 2.0,
                               dash_w, dash_h), 1.0, 1.0
                    )
            finally:
                painter.restore()
        else:
            super().paintSection(painter, rect, logicalIndex)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._source_model is not None:
            pos = event.position().toPoint()
            col = self.logicalIndexAt(pos)
            # No interceptar si el clic cae sobre el borde de redimension de la seccion
            if col >= 0 and col in self._source_model.checkbox_cols:
                col_def = self._source_model.get_column(col)
                if col_def is not None and not col_def.checkable:
                    # Checkbox de solo lectura: comportamiento por defecto (ej. ordenar)
                    super().mousePressEvent(event)
                    return
                if (self.logicalIndexAt(pos + QPoint(-2, 0)) != col
                        or self.logicalIndexAt(pos + QPoint(2, 0)) != col):
                    super().mousePressEvent(event)
                    return
                self._toggle_all_checked(col)
                event.accept()
                return
        super().mousePressEvent(event)

    def _get_unique_values(self, col):
        if not self._source_model:
            return []
        # Como Excel: la lista de una columna muestra los valores disponibles
        # tras aplicar los filtros de las DEMAS columnas (sin los de esta).
        proxy = getattr(self._table, "_proxy", None) if self._table is not None else None
        if proxy is not None:
            rows = proxy.visible_source_rows(ignore_col=col)
        else:
            rows = range(self._source_model.rowCount())
        values = set()
        for row in rows:
            idx = self._source_model.index(row, col)
            val = idx.data(Qt.ItemDataRole.DisplayRole)
            if val:
                values.add(val)
        return sorted(values, key=str)

    def _show_context_menu(self, pos):
        col = self.logicalIndexAt(pos)
        if col < 0:
            return
        col_name = self._source_model.get_headers()[col] if self._source_model else str(col)
        values = self._get_unique_values(col)

        # Estado de orden actual (para marcar Ascendente/Descendente en el menu)
        current_sort = None
        if self.isSortIndicatorShown():
            current_sort = (self.sortIndicatorSection(), self.sortIndicatorOrder())

        # Estado de la fila de filtros y visibilidad de la seccion de filtro
        filter_row_visible = None
        filter_section = bool(values)
        selected_values = None
        col_def = self._source_model.get_column(col) if self._source_model else None
        if self._table is not None:
            filter_row_visible = self._table.is_filter_visible()
            if not getattr(self._table, "_context_filters", False):
                filter_section = False
            # Seleccion actual del filtro contextual de esta columna
            # (para marcar los checks al reabrir el menu, como Excel).
            selected_values = self._table._proxy.get_value_filter(col)

        menu = HeaderContextMenu(
            col, col_name, values, self,
            current_sort=current_sort,
            filter_row_visible=filter_row_visible,
            filter_section=filter_section,
            selected_values=selected_values,
            col_type=col_def.type if col_def else "text",
            date_format=col_def.format if col_def else None,
            menu_icons=self._table.menu_icons if self._table is not None else None,
        )
        menu.valueFilterChanged.connect(self.valueFilterChanged.emit)
        if self._table is not None:
            menu.sortRequested.connect(self._table.sort_by_column)
            menu.copyTableRequested.connect(self._table.copy_table)
            menu.filterRowToggleRequested.connect(self._table.set_filter_visible)
            menu.exportExcelRequested.connect(self._table.export_excel)
            menu.clearFilterRequested.connect(self._table.clear_column_value_filter)
        menu.exec(self.mapToGlobal(pos))


class PowerTableView(QWidget):
    """Widget con tabla de datos y filtros frozen, dentro de QScrollArea."""

    # Emitida en modo lazy loading: pide al codigo externo los datos de la
    # subtabla para la clave de la fila que se acaba de expandir. El codigo
    # externo consulta esa clave y responde con load_subtable_data(rows, key).
    subtableKeyRequested = Signal(object)

    def __init__(
        self,
        columns=None,
        headers=None,
        data=None,
        parent=None,
        pos=(0, 0),
        anchor="parent",
        margins=(0, 0, 0, 0),
        filters=True,
        filters_position="top",
        filter_type="both",
        filter_visible=True,
        filter_style=None,
        filter_modes=None,
        stretch_last_section=True,
        multi_filter_separator=";",
        summaries=None,
        summaries_position="bottom",
        summary_style=None,
        colors=None,
        font=None,
        header_font=None,
        row_height=6,
        header_height=6,
        zebra=True,
        grid_lines=False,
        editable=True,
        sortable=True,
        resizable=True,
        grouping=False,
        context_menu=True,
        fixed_width=None,
        fixed_height=None,
        style: str = None,
        filter_row_height: int = 26,
        edit_triggers=None,
        menu_icons=None,
        style_preset=None,
    ):
        super().__init__(parent)
        self._parent = parent

        if columns is None and headers:
            columns = [ColumnDef(h, type="text", width=100) for h in headers]
        self._columns = columns or []
        self._data = data or []

        self._filters_enabled = bool(filters)
        self._filter_type = filter_type
        self._filter_visible = filter_visible
        self._multi_filter_separator = multi_filter_separator
        self._summaries_enabled = summaries
        self._summaries_position = summaries_position
        self._summary_style = summary_style
        self._colors = colors or {}
        self._row_height = row_height
        self._header_height = header_height
        self._stretch_last_section = stretch_last_section
        self._zebra = zebra
        self._grid_lines = grid_lines
        self._sortable = sortable
        self._resizable = resizable
        self._style = style
        self._style_preset = style_preset
        self._filter_row_height = filter_row_height
        self._editable = editable
        self._edit_triggers = edit_triggers
        self._context_menu = context_menu
        self._menu_icons = dict(menu_icons or {})

        # Subtables (PowerTableView anidado, creado perezosamente en el primer uso).
        # Al ser un PowerTableView hijo, hereda el estilo y ofrece filtros,
        # resumenes, header checkbox, edicion, ordenamiento, etc., con su propia
        # parametrizacion (columnas, resumenes, filtros).
        self._sub_grid = None       # PowerTableView anidado reutilizado
        self._sub_container = None  # contenedor (barra de titulo + x) de la subtabla
        self._sub_slot = None       # placeholder del panel en el splitter
        self._sub_columns = None    # ColumnDef de la subtabla (None = derivar de headers)
        self._sub_config = {}       # opciones individuales de la subtabla
        self._subtable_data = {}    # fila -> datos de subtabla
        self._expandable = False
        self._current_sub_row = -1
        self._sub_loader = None       # callback(key) -> rows para lazy loading
        self._pending_sub_data = None # filas pendientes (lazy asincrono)
        self._pending_sub_key = None  # clave a la que pertenecen las pendientes
        self._sub_open = False        # subtabla abierta (no depende de isVisible)
        self._sub_title = None        # template/callable del titulo dinamico
        self._sub_title_label = None  # QLabel "subTableTitle" de la barra

        self._build_ui()

    def _get_total_width(self):
        """Ancho real del contenido de la tabla: header vertical + columnas + margen."""
        total = 0
        if hasattr(self, '_data_table') and self._data_table is not None:
            total += self._data_table.verticalHeader().width()
        count = 0
        for i in range(self._header.count()):
            if not self._header.isSectionHidden(i):
                total += self._header.sectionSize(i)
                count += 1
        # margen general + borde de redimension entre secciones
        return total + 10 + max(0, count - 1)

    def _build_ui(self):
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        usar_boxes = self._filters_enabled and self._filter_type in ("boxes", "both")
        usar_menu = self._filter_type in ("menu", "both")
        self._context_filters = usar_menu

        # --- Resumenes arriba ---
        if self._summaries_enabled and self._summaries_position == "top":
            self._summary_bar = SummaryBar(self._columns)
            outer_layout.addWidget(self._summary_bar)

        # --- Modelo y Proxy ---
        self._model = TableModel(self._columns, self._data, self)
        self._proxy = FilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.set_multi_separator(self._multi_filter_separator)

        # --- HEADER ---
        self._header = PowerHeader(Qt.Orientation.Horizontal)
        self._header.set_source_model(self._model)
        self._header.set_table(self)
        self._header.setMinimumHeight(self._header_height)
        if usar_menu:
            self._header.valueFilterChanged.connect(self._on_value_filter)
        self._header.sectionResized.connect(self._on_header_resized)

        # --- Contenedor interno (dentro del QScrollArea) ---
        self._container = QWidget()
        container_layout = QVBoxLayout(self._container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        self._update_container_size()

        # --- Tabla de filtros (frozen) ---
        self._filter_table = QTableView()
        self._filter_table.setModel(self._proxy)
        self._filter_table.horizontalHeader().hide()
        self._filter_table.verticalHeader().hide()
        self._filter_table.setShowGrid(False)
        self._filter_table.setFixedHeight(self._filter_row_height)
        self._filter_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._filter_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        # Sin scrollbars en la tabla de filtros (el scroll lo maneja QScrollArea)
        self._filter_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._filter_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Hacer la tabla de filtros invisible (solo sirve como contenedor guía)
        self._filter_table.setObjectName("filterTable")
        self._filter_table.setStyleSheet("""
            QTableView {
                background-color: transparent;
                border: none;
                gridline-color: transparent;
            }
            QTableView::item {
                background-color: transparent;
                border: none;
                color: transparent;
            }
        """)

        if usar_boxes:
            self._filter_manager = FilterRowManager(
                self._filter_table, self._header, self._columns,
                visible=self._filter_visible,
                row_height=self._filter_row_height,
            )
            self._filter_manager.filterChanged.connect(self._on_quick_filter)
            self._filter_manager.checkFilterChanged.connect(self._on_checkbox_filter)

        container_layout.addWidget(self._filter_table)

        # --- Tabla de datos (con header) ---
        self._data_table = QTableView()
        self._data_table.setModel(self._proxy)
        self._data_table.setHorizontalHeader(self._header)
        self._header.set_owner_view(self._data_table)
        # Re-aplicar anchos de columna: resizeSection antes del attach no tiene
        # efecto sobre las secciones (el header las inicializa con el default).
        if self._resizable:
            self._header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        else:
            self._header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        for col, col_def in enumerate(self._columns):
            self._header.resizeSection(col, col_def.width)
        self._header.setStretchLastSection(self._stretch_last_section)
        self._data_table.setAlternatingRowColors(self._zebra)
        self._data_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._data_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._data_table.setSortingEnabled(self._sortable)
        self._data_table.setShowGrid(self._grid_lines)
        self._data_table.verticalHeader().setDefaultSectionSize(self._row_height)
        # Scroll horizontal: lo maneja el QScrollArea.
        # Scroll vertical: lo maneja la propia QTableView (solo desplaza los
        # datos dentro de la tabla; el header y la fila de filtros quedan fijos).
        self._data_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._data_table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # Al cambiar el rango de la barra vertical (aparece/desaparece), se
        # reajusta el ancho del contenedor para que no tape el handle de la
        # ultima columna.
        self._data_table.verticalScrollBar().rangeChanged.connect(
            lambda _mn, _mx: self._update_container_size()
        )

        # --- Menu contextual en los datos (clic derecho, estilo Windows) ---
        if self._context_menu:
            self._data_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            self._data_table.customContextMenuRequested.connect(self._show_data_context_menu)

        # Configurar triggers de edicion
        if not self._editable:
            self._data_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        elif self._edit_triggers is not None:
            self._data_table.setEditTriggers(self._edit_triggers)

        self._apply_colors()
        self._setup_delegates()

        container_layout.addWidget(self._data_table, 1)

        # --- QScrollArea ---
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidget(self._container)
        self._scroll_area.setWidgetResizable(False)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # El alto del contenedor siempre coincide con el viewport: el scroll
        # vertical lo hace la propia tabla de datos, nunca el QScrollArea.
        self._scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Conectar viewport resize para actualizar tamaño del contenedor
        self._scroll_area.viewport().installEventFilter(self)
        # Re-ejecutar una vez que el layout este asentado: el rango/ancho de la
        # barra vertical de la tabla recien es valido tras el primer layout.
        QTimer.singleShot(0, self._update_container_size)

        # --- Splitter vertical: tabla principal + sub tabla (alto redimensionable) ---
        self._splitter = QSplitter(Qt.Orientation.Vertical)
        self._splitter.setChildrenCollapsible(False)  # el arrastre no colapsa los paneles
        self._splitter.addWidget(self._scroll_area)
        # La subtabla es un PowerTableView anidado creado perezosamente; se inserta
        # un placeholder que se reemplaza en el primer uso (_ensure_sub_grid).
        self._sub_slot = QWidget()
        self._sub_slot.setMinimumHeight(60)
        self._sub_slot.setVisible(False)
        self._splitter.addWidget(self._sub_slot)
        outer_layout.addWidget(self._splitter, 1)

        # --- Resumenes abajo ---
        if self._summaries_enabled and self._summaries_position == "bottom":
            self._summary_bar = SummaryBar(self._columns)
            outer_layout.addWidget(self._summary_bar)

        if self._summaries_enabled:
            self._update_summaries()

        # --- Aplicar estilo CSS personalizado ---
        if self._style:
            self.setStyleSheet(self._style)
        else:
            qss_path = self._resolve_preset(self._style_preset) or os.path.join(
                os.path.dirname(__file__), "..", "styles", "default_style.qss")
            if os.path.exists(qss_path):
                self.load_style_from_file(qss_path)
            else:
                self.setStyleSheet(PowerTableView.DEFAULT_STYLE)

    def set_menu_icons(self, icons):
        """Configura iconos personalizados para el menú del encabezado.

        Args:
            icons: dict {accion: {estado: especificacion}}. El formato de cada
                   especificación se documenta en PowerGrid.ui.filter_menu:
                   - str        : SVG de PowerGrid/resources o ruta absoluta.
                   - (str, str) : SVG + color hex para tintarlo.
                   - None       : restaurar el default.

        Ejemplo:
            grid.set_menu_icons({
                "asc":  {"normal": "sort_up.svg", "checked": "check.svg"},
                "copy": {"normal": ("clipboard.svg", "#3b82f6")},
            })
        """
        self._menu_icons = dict(icons or {})

    @property
    def menu_icons(self):
        """Configuración actual de iconos del menú (dict de acciones)."""
        return self._menu_icons

    def _update_container_size(self):
        """Ajusta el contenedor para que coincida con el viewport del QScrollArea."""
        if not hasattr(self, '_scroll_area') or not hasattr(self, '_header'):
            return
        vp = self._scroll_area.viewport()
        col_width = self._get_total_width()
        # Reservar el ancho de la barra vertical de la tabla de datos (si estara
        # visible) para que el handle de la ultima columna quede accesible.
        vsb = self._data_table.verticalScrollBar()
        if vsb is not None and vsb.maximum() > 0:
            col_width += vsb.width() if vsb.width() > 0 else vsb.sizeHint().width()

        # Ancho: el mayor entre columnas y viewport
        w = max(col_width, vp.width())
        self._container.setFixedWidth(w)

        # Alto: siempre igual al viewport (en ambas direcciones). Como la tabla
        # de datos tiene stretch=1 en el layout, ocupa exactamente el alto que
        # sobra tras la fila de filtros. Asi el QScrollArea nunca genera scroll
        # vertical y el header/filtros quedan siempre visibles.
        self._container.setFixedHeight(vp.height())

    def eventFilter(self, obj, event):
        """Detecta resize del viewport del QScrollArea y del contenedor de la subtabla."""
        if obj == self._scroll_area.viewport() and event.type() == QEvent.Type.Resize:
            self._update_container_size()
        elif obj == self._sub_container and event.type() == QEvent.Type.Resize:
            self._sync_sub_grid_size()
        return super().eventFilter(obj, event)

    def _on_header_resized(self, col, old, new):
        """Al redimensionar columna, actualiza el ancho del contenedor."""
        self._update_container_size()

    def _apply_colors(self):
        # Si hay un estilo CSS personalizado, ignorar colores individuales
        if self._style:
            return
        colors = self._colors
        if not colors:
            return
        css = ""
        scroll_bg = "#fafafa"
        if "header_bg" in colors or "header_fg" in colors:
            bg = colors.get("header_bg", "#2d2d30")
            fg = colors.get("header_fg", "#ffffff")
            css += f"""
                QHeaderView::section {{
                    background-color: {bg};
                    color: {fg};
                    font-weight: bold;
                    padding: 4px;
                    border: 1px solid #555;
                }}
            """
        if "grid_bg" in colors:
            scroll_bg = colors["grid_bg"]
            css += f"""QTableView {{ background-color: {scroll_bg}; }}"""
        if "selection_bg" in colors or "selection_fg" in colors:
            sbg = colors.get("selection_bg", "#0078d7")
            sfg = colors.get("selection_fg", "#ffffff")
            css += f"""
                QTableView::item:selected {{
                    background-color: {sbg};
                    color: {sfg};
                }}
            """
        # Aplicar solo a la tabla de datos (la tabla de filtros tiene su propio estilo inline)
        if css:
            self._data_table.setStyleSheet(css)

        # Fondo del QScrollArea y viewport para que coincida
        if hasattr(self, '_scroll_area'):
            self._scroll_area.setStyleSheet(
                f"QScrollArea {{ background-color: {scroll_bg}; }} "
                f"QScrollArea > QWidget > QWidget {{ background-color: {scroll_bg}; }}"
            )

    def _setup_delegates(self):
        for col, col_def in enumerate(self._columns):
            if col_def.type == "date":
                self._data_table.setItemDelegateForColumn(col, DateDelegate(self._data_table))
            elif col_def.type == "number":
                self._data_table.setItemDelegateForColumn(col, NumberDelegate(self._data_table))
            elif col_def.type == "combo":
                self._data_table.setItemDelegateForColumn(col, ComboDelegate(
                    col_def.items, self._data_table
                ))

    def _on_quick_filter(self, col, operator, text):
        self._proxy.set_text_filter(col, operator, text)
        self._update_summaries()

    def _on_checkbox_filter(self, col, state):
        """Filtro de columnas checkbox: state None (todas), True (marcadas), False (desmarcadas)."""
        self._proxy.set_checkbox_filter(col, state)
        self._update_summaries()

    def _on_value_filter(self, col, selected_values):
        # Como Excel: si estan marcados todos los valores disponibles de la
        # columna (tras los filtros de las demas), no hay filtro en esta;
        # si no, se aplica la seleccion (incluso vacia = sin filas).
        available = set(self._header._get_unique_values(col))
        if set(selected_values) == available:
            self._proxy.set_value_filter(col, None)
        else:
            self._proxy.set_value_filter(col, selected_values)
        self._update_summaries()

    def clear_column_value_filter(self, col):
        """Quita por completo el filtro contextual de valores de una columna."""
        self._proxy.set_value_filter(col, None)
        self._update_summaries()

    def _update_summaries(self):
        if not self._summaries_enabled or not hasattr(self, '_summary_bar'):
            return
        data = []
        for row in range(self._proxy.rowCount()):
            source_row = self._proxy.mapToSource(self._proxy.index(row, 0)).row()
            data.append(self._model._data[source_row])
        self._summary_bar.update(data)

    # ===================== ESTILO CSS =====================

    DEFAULT_STYLE = """
        /* =============================================================
           ESTILO PREDETERMINADO - Apariencia clasica VBA / Windows
           Sin bordes redondeados, colores planos estilo MS Access/VBA.
           ============================================================= */

        /* --- Tabla de datos --- */
        PowerTableView QTableView {
            background-color: white;
            gridline-color: #c0c0c0;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
            border: 1px solid #808080;
        }

        /* --- Celdas --- */
        PowerTableView QTableView::item {
            padding: 2px 4px;
            color: #000000;
        }

        /* --- Celda seleccionada (clasico VBA: azul oscuro) --- */
        PowerTableView QTableView::item:selected {
            background-color: #000080;
            color: #ffffff;
        }

        /* --- Encabezados de columna (estilo VBA: gris plateado con 3D) --- */
        PowerTableView QHeaderView::section {
            background-color: #c0c0c0;
            color: #000000;
            padding: 3px 6px;
            border: none;
            border-right: 1px solid #808080;
            border-bottom: 1px solid #808080;
            font-weight: normal;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
        }
        PowerTableView QHeaderView::section:hover {
            background-color: #d4d0c8;
        }
        PowerTableView QHeaderView::section:pressed {
            background-color: #a0a0a0;
        }

        /* --- Inputs de filtro (QLineEdit) estilo Windows clasico --- */
        PowerTableView QLineEdit {
            border: 1px solid #808080;
            border-radius: 0px;
            padding: 1px 3px;
            background: white;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8pt;
            color: #000000;
        }
        PowerTableView QLineEdit:focus {
            border: 1px solid #000080;
        }

        /* --- Botones de filtro (QPushButton) estilo VBA clasico --- */
        PowerTableView QPushButton {
            background: #c0c0c0;
            border: 1px solid #808080;
            border-radius: 0px;
            padding: 1px 6px;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8pt;
            color: #000000;
        }
        PowerTableView QPushButton:hover {
            background: #d4d0c8;
        }
        PowerTableView QPushButton:pressed {
            background: #a0a0a0;
        }

        /* --- Barra de resumenes estilo VBA --- */
        PowerTableView SummaryBar {
            background-color: #e0e0e0;
            border-top: 1px solid #808080;
            padding: 2px 4px;
            font-weight: normal;
        }
        PowerTableView SummaryBar QLabel {
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
            color: #000000;
            padding: 1px 4px;
        }

        /* --- ScrollArea estilo clasico --- */
        PowerTableView QScrollArea {
            background-color: #f0f0f0;
            border: 1px solid #808080;
        }
        PowerTableView QScrollArea > QWidget > QWidget {
            background-color: #f0f0f0;
        }

        /* --- Barras de scroll estilo Windows clasico --- */
        PowerTableView QScrollBar:vertical {
            background-color: #f0f0f0;
            width: 16px;
            border: none;
        }
        PowerTableView QScrollBar::handle:vertical {
            background-color: #c0c0c0;
            border: 1px solid #808080;
            min-height: 16px;
        }
        PowerTableView QScrollBar::handle:vertical:hover {
            background-color: #d4d0c8;
        }
        PowerTableView QScrollBar:horizontal {
            background-color: #f0f0f0;
            height: 16px;
            border: none;
        }
        PowerTableView QScrollBar::handle:horizontal {
            background-color: #c0c0c0;
            border: 1px solid #808080;
            min-width: 16px;
        }
        PowerTableView QScrollBar::handle:horizontal:hover {
            background-color: #d4d0c8;
        }

        /* --- Sub-tabla expandible (QTreeView) estilo VBA --- */
        PowerTableView QTreeView {
            background-color: white;
            border: 1px solid #808080;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
            color: #000000;
        }
        PowerTableView QTreeView::item:selected {
            background-color: #000080;
            color: #ffffff;
        }
        PowerTableView QTreeView QHeaderView::section {
            background-color: #c0c0c0;
            color: #000000;
            padding: 3px 6px;
            border: none;
            border-right: 1px solid #808080;
            border-bottom: 1px solid #808080;
            font-weight: normal;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
        }

        /* --- Menu contextual (FilterContextMenu) estilo VBA --- */
        PowerTableView QMenu {
            background-color: #f0f0f0;
            border: 1px solid #808080;
            padding: 2px 0px;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8.25pt;
            color: #000000;
        }
        PowerTableView QMenu::item {
            padding: 3px 20px;
        }
        PowerTableView QMenu::item:selected {
            background-color: #000080;
            color: #ffffff;
        }

        /* --- Tooltip estilo VBA --- */
        PowerTableView QToolTip {
            background-color: #ffffe0;
            color: #000000;
            border: 1px solid #808080;
            padding: 2px 4px;
            font-family: "Microsoft Sans Serif", "Segoe UI", Arial, sans-serif;
            font-size: 8pt;
        }
    """

    def set_style(self, style: str):
        """Cambia el estilo CSS en caliente.

        Args:
            style: String con CSS. Si es None o vacío, restaura el estilo por defecto.
        """
        if style:
            if _CHECK_ICON_TOKEN in style:
                style = style.replace(_CHECK_ICON_TOKEN, _check_icon_url())
            if _ROW_DOWN_ICON_TOKEN in style:
                style = style.replace(_ROW_DOWN_ICON_TOKEN, _row_down_icon_url())
            # Paleta de tokens: la define el propio .qss; si no, la de codigo.
            tokens = _parse_color_tokens(style) or _QSS_COLOR_TOKENS
            for token, color in tokens.items():
                if token in style:
                    style = style.replace(token, color)
            for token, (svg_name, png_name) in _SCROLL_ICON_TOKENS.items():
                if token in style:
                    style = style.replace(
                        token, _render_svg_to_png(
                            os.path.join(_RESOURCES_DIR, svg_name), png_name))
            self._style = style
        else:
            self._style = None
        if self._style:
            self.setStyleSheet(self._style)
        else:
            qss_path = self._resolve_preset(self._style_preset) or os.path.join(
                os.path.dirname(__file__), "..", "styles", "default_style.qss")
            if os.path.exists(qss_path):
                self.load_style_from_file(qss_path)
            else:
                self.setStyleSheet(PowerTableView.DEFAULT_STYLE)

    def load_style_from_file(self, filepath: str):
        """Carga y aplica un estilo desde un archivo .qss.

        Args:
            filepath: Ruta al archivo de estilo.
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                css = f.read()
            self.set_style(css)
        except FileNotFoundError:
            print(f"Error: Archivo de estilo no encontrado: {filepath}")
        except Exception as e:
            print(f"Error al cargar archivo de estilo: {e}")

    def _resolve_preset(self, name):
        """Resuelve un preset (clave o ruta) a la ruta del archivo .qss."""
        if not name:
            return None
        if name in _STYLE_PRESETS:
            return os.path.join(_STYLE_DIR, _STYLE_PRESETS[name])
        if isinstance(name, str) and os.path.exists(name):
            return name
        return None

    def set_style_preset(self, name):
        """Cambia en caliente a uno de los estilos default de PowerGrid.

        Args:
            name: clave del preset ("modern_gray", "modern_blue",
                  "modern_teal", "dark_blue", "violaceo_blue") o ruta a un
                  archivo .qss propio.

        Returns:
            Ruta del archivo aplicado, o None si no se encontro.
        """
        path = self._resolve_preset(name)

        if not path:
            return None
        self._style_preset = name
        self._style = None
        self.load_style_from_file(path)
        return path

    @property
    def style_preset(self):
        """Preset de estilo actual (clave o ruta), o None si es un estilo propio."""
        return self._style_preset

    # ===================== API PUBLICA =====================

    @property
    def model(self):
        return self._model

    @property
    def proxy(self):
        return self._proxy

    @property
    def table_view(self):
        return self._data_table

    def get_data(self):
        return self._model.get_data_copy()

    def get_visible_data(self):
        data = []
        for row in range(self._proxy.rowCount()):
            source_row = self._proxy.mapToSource(self._proxy.index(row, 0)).row()
            data.append(self._model._data[source_row])
        return data

    def add_row(self, row_data=None):
        self._model.appendRow(row_data)
        self._update_summaries()

    def remove_row(self, row):
        if 0 <= row < self._model.rowCount():
            self._model.removeRow(row)
            self._update_summaries()

    def delete_selected_row(self):
        idx = self._data_table.currentIndex()
        if not idx.isValid():
            return
        source_row = self._proxy.mapToSource(idx).row()
        self._model.removeRow(source_row)
        self._update_summaries()

    def clear_filters(self):
        self._proxy.clear_all_filters()
        if hasattr(self, '_filter_manager'):
            self._filter_manager.clear()
        self._update_summaries()

    def set_filter_visible(self, visible):
        if hasattr(self, '_filter_manager'):
            self._filter_manager.set_visible(visible)
            self._filter_visible = visible
            h = self._filter_row_height if visible else 0
            self._filter_table.setFixedHeight(h)

    def is_filter_visible(self):
        return self._filter_visible

    def toggle_filters(self):
        self.set_filter_visible(not self._filter_visible)

    def sort_by_column(self, col, order=Qt.SortOrder.AscendingOrder):
        """Ordena la tabla por la columna indicada.

        Args:
            col: indice de columna.
            order: Qt.SortOrder.AscendingOrder / DescendingOrder, o None
                para quitar el orden y restaurar el orden original.
        """
        if not self._sortable:
            return
        if order is None:
            self._proxy.sort(-1, Qt.SortOrder.AscendingOrder)
            self._header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        else:
            self._data_table.sortByColumn(col, order)

    def copy_table(self, only_visible=True):
        """Copia la tabla al portapapeles como TSV (encabezados + filas).

        Args:
            only_visible: True copia solo las filas visibles (filtradas);
                False copia todas las filas del modelo.
        """
        TAB = chr(9)
        NL = chr(10)
        headers = [c.name for c in self._columns]
        lines = [TAB.join(headers)]
        if only_visible:
            rows = []
            for r in range(self._proxy.rowCount()):
                src = self._proxy.mapToSource(self._proxy.index(r, 0)).row()
                rows.append(self._model.get_data_copy()[src])
        else:
            rows = self._model.get_data_copy()
        for row in rows:
            lines.append(TAB.join(self._cell_to_text(v) for v in row))
        QGuiApplication.clipboard().setText(NL.join(lines))

    def export_excel(self, path=None, save_dialog=False, open_file=True):
        """Exporta la vista actual de la tabla a un archivo Excel (.xlsx).

        Solo se exportan las columnas visibles y las filas que cumplen los
        filtros actuales, respetando los tipos de ColumnDef y el estilo de la
        hoja de estilos cargada (default_style.qss o una personalizada).

        Args:
            path: Ruta destino. Si es None se abre el diálogo de guardado.
            save_dialog: True fuerza el diálogo de guardado.
            open_file: True abre el archivo con la aplicación predeterminada.

        Returns:
            Ruta del archivo generado, o None si se canceló o falló.
        """
        if path is None or save_dialog:
            default_name = (self.windowTitle() or "PowerGrid").replace("/", "_") + ".xlsx"
            path, _ = QFileDialog.getSaveFileName(
                self, "Exportar a Excel", default_name, "Archivos Excel (*.xlsx)")
            if not path:
                return None
            if not path.lower().endswith(".xlsx"):
                path += ".xlsx"

        try:
            from ..features.excel_export import export_table_to_excel
            result = export_table_to_excel(self, path)
        except ImportError:
            QMessageBox.warning(
                self, "Exportar a Excel",
                "No se pudo exportar: falta la librería 'openpyxl'.\n"
                "Instálala con: pip install openpyxl")
            return None
        except Exception as e:
            QMessageBox.critical(
                self, "Exportar a Excel",
                f"Error al generar el archivo Excel:\n{e}")
            return None

        if result and open_file:
            from ..features.excel_export import open_excel_file
            open_excel_file(result)
        return result

    @staticmethod
    def _cell_to_text(value):
        """Convierte un valor de celda a texto para copiar (TSV)."""
        if value is None:
            return ""
        if isinstance(value, bool):
            return "Verdadero" if value else "Falso"
        if isinstance(value, float):
            return f"{value:g}"
        return str(value)

    def set_expandable(self, value):
        self._expandable = value
        if not value:
            self._close_subtable()
        else:
            self._ensure_sub_grid()
        # Nota: la activacion de la subtabla ya no es por doble clic sino desde
        # el menu contextual ("Mostrar detalle"), disponible si expandable=True.

    def is_expandable(self):
        return self._expandable

    """
    =========================================================================================
    FUNCIONES DE SUBTABLA (PowerTableView anidado, creado perezosamente en el primer uso)
    CREADA: 20260812
    =========================================================================================
    """
    def _toggle_subtable(self, source_row):
        """Muestra u oculta la subtabla de la fila fuente indicada.

        Modo normal (datos precargados con set_subtable_data): carga la
        subtabla de esa fila desde el diccionario interno.

        Modo lazy (set_subtable_loader o sin datos precargados): no se ha
        consultado nada al inicializar; al expandir se emite
        subtableKeyRequested(key) para que el codigo externo consulte y
        devuelva las filas con load_subtable_data(rows, key=key).
        """
        if not self._expandable:
            return
        if (self._current_sub_row == source_row and self._sub_open):
            self._close_subtable()
            return
        if self._sub_open:
            self._close_subtable()   # cierra la expansion actual y sus anidadas
        self._current_sub_row = source_row
        grid = self._ensure_sub_grid()

        lazy = self._sub_loader is not None or not self._subtable_data
        if lazy:
            # Lazy loading: sin datos preconsultados; se piden solo ahora.
            grid.load_data([])
            self._pending_sub_data = None
            self._pending_sub_key = None
            key = self._get_row_key(source_row)
            if self._sub_loader is not None:
                rows = self._sub_loader(key)
                if rows is not None:
                    grid.load_data(rows)
            else:
                self.subtableKeyRequested.emit(key)
            if self._pending_sub_data is not None:
                grid.load_data(self._pending_sub_data)
                self._pending_sub_data = None
                self._pending_sub_key = None
        else:
            sub_data = self._subtable_data.get(source_row, [])
            grid.load_data(sub_data)
        if self._sub_title_label is not None:
            self._sub_title_label.setText(self._resolve_sub_title(source_row))
        self._sub_open = True
        self._sub_container.setVisible(True)

    def _on_double_click(self, index):
        # Mantenido por compatibilidad; la activacion principal es el menu contextual.
        if not self._expandable or not index.isValid():
            return
        self._toggle_subtable(self._proxy.mapToSource(index).row())

    def _close_subtable(self):
        """Cierra la subtabla y, en cascada, todas sus subtablas anidadas
        (sub-subtablas, sub-sub-subtablas, ...)."""
        if self._sub_grid is not None:
            self._sub_grid._close_subtable()   # primero las dependientes
        self._sub_open = False
        if self._sub_container is not None:
            self._sub_container.setVisible(False)
                        
    def _sync_sub_grid_size(self):
        """Ajusta el alto del grid de la subtabla al espacio disponible del
        contenedor (contenedor - barra de titulo). Evita que tras reabrir la
        subtabla la barra tape el grid o quede espacio sin usar.

        Se fija el alto (para llenar) pero se baja el minimo a 60: asi el
        QSplitter puede encoger el panel de la subtabla (si el minimo quedara
        igual al alto fijado, el handle solo permitiria crecer).
        """
        if self._sub_container is None or self._sub_grid is None:
            return
        bar = self._sub_container.findChild(QWidget, "subTableBar")
        bar_h = bar.height() if bar is not None else 0
        h = max(60, self._sub_container.height() - bar_h)
        self._sub_grid.setFixedHeight(h)
        self._sub_grid.setMinimumHeight(60)

    def _show_data_context_menu(self, pos):
        """Menu contextual en la tabla de datos (clic derecho, estilo Windows)."""
        menu = self._build_data_context_menu(pos)
        if menu is None or not menu.actions():
            return
        menu.exec(self._data_table.viewport().mapToGlobal(pos))

    def _build_data_context_menu(self, pos):
        """Construye el QMenu contextual de la tabla de datos.

        Incluye "Mostrar/Ocultar detalle" (solo si set_expandable(True)) y
        opciones utiles (copiar, seleccionar todo). Las subclases pueden
        sobreescribirlo para anadir opciones propias.
        """
        menu = QMenu(self._data_table)
        idx = self._data_table.indexAt(pos)
        source_row = self._proxy.mapToSource(idx).row() if idx.isValid() else -1

        if self._expandable and source_row >= 0:
            if (self._current_sub_row == source_row
                    and self._sub_container is not None and self._sub_container.isVisible()):
                menu.addAction("Ocultar detalle", lambda: self._toggle_subtable(source_row))
            else:
                menu.addAction("Mostrar detalle", lambda: self._toggle_subtable(source_row))
            menu.addSeparator()

        menu.addAction("Copiar", lambda: self._copy_row(source_row))
        return menu

    def _copy_row(self, source_row):
        """Copia la fila fuente indicada al portapapeles (TSV)."""
        if source_row < 0 or source_row >= self._model.rowCount():
            return
        values = []
        for c in range(self._model.columnCount()):
            val = self._model.index(source_row, c).data(Qt.ItemDataRole.DisplayRole)
            values.append(str(val) if val is not None else "")
        QGuiApplication.clipboard().setText("\t".join(values))

    def set_subtable_data(self, sub_data, sub_headers=None, title=None):
        """Establece los datos de la subtabla por fila.

        Compatible con la API anterior:
        - sub_headers como strings -> se autoconstruyen ColumnDef de texto.
        - sub_headers como ColumnDef (igual que los HEADERS de la tabla
          principal) -> se usan tal cual (tipos, anchos, formatos, etc.).
        - sin sub_headers -> columnas genericas segun el primer registro.
        Si ya se configuraron columnas con set_subtable_config(), se respetan.

        Modo lazy loading: si sub_data es None (o {}), la subtabla solo define
        los encabezados y NO se consulta ningun registro. Al expandir una fila
        se emite subtableKeyRequested(key) o se invoca el callback registrado
        con set_subtable_loader(); el codigo externo responde con
        load_subtable_data(rows, key=key).

        Args:
            title: plantilla del titulo dinamico (opcional). Ver
                set_subtable_title(). None no modifica un titulo previo.
        """
        self._subtable_data = sub_data
        if title is not None:
            self._sub_title = title or None
        if self._sub_columns is None and sub_headers:
            if all(isinstance(h, ColumnDef) for h in sub_headers):
                self._sub_columns = list(sub_headers)
            else:
                self._sub_columns = [ColumnDef(h, type="text", width=120) for h in sub_headers]
        elif self._sub_columns is None and sub_data:
            first = next(iter(sub_data.values()), [])
            n = max((len(r) for r in first), default=0)
            self._sub_columns = [ColumnDef(f"Col {i+1}", type="text", width=120) for i in range(n)]

    def set_subtable_config(self, columns, summaries=None, filters=True,
                            filter_type="both", title=None, **kwargs):
        """Configura la subtabla de forma individual (como la tabla principal).

        Args:
            columns: Lista de ColumnDef propios de la subtabla.
            summaries: Operaciones de resumen de la subtabla.
            filters: Mostrar fila de filtros en la subtabla.
            filter_type: "boxes", "menu", "both" o "none".
            title: plantilla del titulo dinamico (opcional). Ver
                set_subtable_title(). None no modifica un titulo previo.
            **kwargs: cualquier otro parametro de PowerTableView (editable, zebra, etc.).
        """
        self._sub_columns = columns
        if title is not None:
            self._sub_title = title or None
        self._sub_config = {
            "summaries": summaries,
            "filters": filters,
            "filter_type": filter_type,
            "stretch_last_section":False,
        }
        self._sub_config.update(kwargs)

    def set_subtable_loader(self, callback):
        """Configura el modo lazy loading de la subtabla.

        Al expandir una fila se invoca callback(key) con la clave de la fila:
        el valor de la columna marcada con is_key=True en su ColumnDef (si
        ninguna columna esta marcada, el indice de fila fuente). El callback
        puede:
          - devolver directamente las filas (listas) para la subtabla, o
          - devolver None y cargarlas despues con load_subtable_data(rows, key).

        Con callback=None se desactiva el modo lazy y se vuelve al modo normal
        (datos precargados con set_subtable_data).
        """
        self._sub_loader = callback

    def set_subtable_title(self, template):
        """Define el titulo dinamico de la subtabla.

        Args:
            template: string con placeholders {Columna} o un callable.
                Placeholders soportados:
                - {KEY}: valor de la columna is_key de la fila padre (o el
                  indice de fila si ninguna columna esta marcada como is_key).
                - {NombreColumna} / {key}: valor de cualquier columna de la
                  fila padre (resolucion case-insensitive por ColumnDef.name
                  o ColumnDef.key), mostrado con su formato de visualizacion.
                Callable: recibe la fila padre como lista de valores y debe
                devolver el texto del titulo.
            Con None o "" se restaura el titulo por defecto "Detalle".
        """
        self._sub_title = template or None

    def sub_grid(self):
        """Devuelve el PowerTableView anidado de la subtabla, creandolo si es
        necesario. Permite configurar la subtabla desde el codigo externo:
        columnas (set_subtable_config), filtros, o un lazy loading anidado
        (una subtabla dentro de otra).
        """
        return self._ensure_sub_grid()

    def load_subtable_data(self, rows, key=None):
        """Carga filas en la subtabla actualmente abierta (modo lazy).

        Se usa despues de recibir subtableKeyRequested(key): el codigo externo
        consulta la base de datos con esa clave y envia aqui las filas.

        Args:
            rows: lista de filas (listas) para la subtabla.
            key: clave de la fila expandida. Si se indica y no coincide con la
                fila actualmente expandida, la carga se ignora (respuesta
                obsoleta de una expansion anterior).
        """
        if key is not None and key != self._get_row_key(self._current_sub_row):
            return
        if self._sub_grid is not None and self._sub_open:
            self._sub_grid.load_data(rows or [])
        else:
            self._pending_sub_data = rows or []
            self._pending_sub_key = key

    def _get_row_key(self, source_row):
        """Devuelve la clave identificadora de una fila fuente.

        Usa el valor de la columna marcada con is_key=True en su ColumnDef.
        Si ninguna columna esta marcada, usa el indice de fila fuente
        (compatibilidad con la antigua clave de set_subtable_data).
        """
        if source_row is None or source_row < 0:
            return None
        for i, c in enumerate(self._columns):
            if getattr(c, "is_key", False):
                return self._model.get_raw_value(source_row, i)
        return source_row

    def _get_title_values(self, source_row):
        """Construye el mapa columna -> valor (display) de la fila fuente,
        para resolver los placeholders del titulo dinamico."""
        key = self._get_row_key(source_row)
        values = {"key": key if key is not None else ""}
        if source_row is not None and 0 <= source_row < self._model.rowCount():
            for i, c in enumerate(self._columns):
                val = self._model.index(source_row, i).data(Qt.ItemDataRole.DisplayRole)
                if val is None:
                    val = ""
                values[c.name.lower()] = val
                values[c.key.lower()] = val
        return values

    def _resolve_sub_title(self, source_row):
        """Resuelve el titulo dinamico de la subtabla para la fila expandida."""
        template = self._sub_title
        if not template:
            return "Detalle"
        if callable(template):
            ncols = self._model.columnCount()
            row = [self._model.get_raw_value(source_row, c) for c in range(ncols)]
            result = template(row)
            return str(result) if result is not None else "Detalle"
        values = self._get_title_values(source_row)
        return _TITLE_PATTERN.sub(
            lambda m: str(values.get(m.group(1).strip().lower(), "")), template)

    def _ensure_sub_grid(self):
        """Crea (una sola vez) el PowerTableView anidado de la subtabla y lo
        reutiliza en cada doble clic. Al ser un PowerTableView hijo, hereda el
        estilo del QSS y ofrece filtros, resumenes, header checkbox, edicion, etc.
        Hereda la configuracion basica de la tabla principal (alto de filas,
        alto de la fila de filtros, zebra, etc.) y se parametriza individualmente
        con set_subtable_config()."""
        if self._sub_grid is None:
            cfg = {
                # Hereda configuracion basica de la tabla principal
                "row_height": self._row_height,
                "header_height": self._header_height,
                "filter_row_height": self._filter_row_height,
                "zebra": self._zebra,
                "grid_lines": self._grid_lines,
                "sortable": self._sortable,
                "resizable": self._resizable,
                "editable": self._editable,
                "edit_triggers": self._edit_triggers,
                "colors": self._colors,
                "filter_visible": self._filter_visible,
                "multi_filter_separator": self._multi_filter_separator,
                "summary_style": self._summary_style,
                # La subtabla NO estira sus encabezados: evita que al
                # redimensionar una columna el ancho total crezca sin control.
                "stretch_last_section": False,
                "summaries": None,
                "filters": True,
                "filter_type": "both",
            }
            # La configuracion individual (set_subtable_config) tiene prioridad
            cfg.update(self._sub_config)
            cfg.setdefault("summaries", None)
            cfg.setdefault("filters", True)
            cfg.setdefault("filter_type", "both")
            cfg.setdefault("stretch_last_section", False)
            self._sub_grid = PowerTableView(
                columns=self._sub_columns,
                data=[],
                parent=self,
                **cfg,
            )
            # Contenedor de la subtabla: barra superior (titulo + boton cerrar) + grid
            self._sub_container = QWidget()
            sub_lay = QVBoxLayout(self._sub_container)
            sub_lay.setContentsMargins(0, 0, 0, 0)
            sub_lay.setSpacing(0)
            bar = QWidget()
            bar.setObjectName("subTableBar")
            bar_lay = QHBoxLayout(bar)
            bar_lay.setContentsMargins(8, 2, 4, 2)
            title = QLabel("Detalle")
            title.setObjectName("subTableTitle")
            self._sub_title_label = title
            btn_close = QPushButton("✕")
            btn_close.setObjectName("subCloseButton")
            btn_close.setFixedSize(20, 20)
            btn_close.setToolTip("Cerrar detalle")
            btn_close.clicked.connect(self._close_subtable)
            bar_lay.addWidget(title)
            bar_lay.addStretch(1)
            bar_lay.addWidget(btn_close)
            sub_lay.addWidget(bar)
            sub_lay.addWidget(self._sub_grid, 1)
            self._sub_grid.setMinimumHeight(60)
            # sizePolicy vertical "Ignored": permite que el QSplitter encoga el
            # panel de la subtabla. Sin esto, el minimo real del grid (por su
            # layout interno, ~141px) deja el panel en su minimo y el handle
            # solo permite crecer (no encoger).
            self._sub_grid.setSizePolicy(
                QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
            )
            # La barra no debe crecer (evita que tape la subtabla tras reabrir);
            # el grid se sincroniza con el resize del contenedor.
            bar.setMaximumHeight(bar.sizeHint().height())
            self._sub_container.installEventFilter(self)
            idx = self._splitter.indexOf(self._sub_slot)
            if idx >= 0:
                old = self._splitter.replaceWidget(idx, self._sub_container)
                if old is not None:
                    old.deleteLater()
            self._sub_container.setVisible(False)
        return self._sub_grid

    def load_data(self, data):
        self._model.set_all_rows(data)
        self._update_summaries()