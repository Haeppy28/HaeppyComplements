from PySide6.QtCore import QPoint
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu
from ..powergrid.ui.options_menu import ColumnsPanel
from ..powergrid.ui.filter_menu import ColumnMenu
from ..powergrid.ui.icons import svg_icon
from .summary import SummaryScope


from .excel_menu import ExcelMenu


class Menus(ExcelMenu):
    def build_column_menu(self,col):
        c = self._columns[col]
        order = self._sort[1] if self._sort and self._sort[0]==c.key else None
        menu = ColumnMenu(c.title,order,self.model.proxy.column_has_filter(col),
                          c.type!="checkbox",self._tokens,self)
        menu.act_export.setVisible(True)
        menu.act_export.triggered.connect(self._export_dialog)
        menu.act_asc.setEnabled(self._sortable)
        menu.act_desc.setEnabled(self._sortable)
        menu.sortRequested.connect(lambda direction:self.sort_by(c.key,direction))
        menu.valueFilterRequested.connect(lambda:self._open_values(col))
        menu.clearFilterRequested.connect(lambda:self.clear_column_filter(c.key))
        menu.copyRequested.connect(self.copy_table)
        menu.columnsRequested.connect(self.show_columns_panel)
        menu.add_freeze_actions(self.can_freeze_until(c.key), bool(self.pinned))
        menu.act_freeze.triggered.connect(lambda:self.freeze_until(c.key))
        menu.act_unfreeze.triggered.connect(self.unfreeze_columns)
        return clean(menu)

    def _column_menu(self,col,pos):
        self._popup = self.build_column_menu(col)
        self._popup.popup(pos)

    def _anchor(self,widget):
        button = self._header.options_button
        return button.mapToGlobal(QPoint(button.width()-widget.sizeHint().width(),button.height()+4))

    def show_columns_panel(self):
        panel = ColumnsPanel(self,self)
        panel.backRequested.connect(self.show_options_menu)
        panel.adjustSize()
        panel.move(self._anchor(panel))
        self._popup = panel
        panel.show()
        return panel

    def build_options_menu(self):
        menu = QMenu(self)
        menu.setObjectName("PowerGridOptionsMenu")
        color = self._tokens["menu_icon"]
        menu.addAction(svg_icon("clipboard.svg",color),"Copiar la tabla al portapapeles",self.copy_table)
        menu.addAction(svg_icon("filter_funnel.svg",color),
                       "Ocultar filtros" if self.filters_visible() else "Mostrar filtros",
                       lambda:self.set_filters_visible(not self.filters_visible()))
        menu.addAction("Ocultar resumen" if self.summary_visible() else "Mostrar resumen",
                       lambda:self.set_summary_visible(not self.summary_visible()))
        clear = menu.addAction(svg_icon("sort_clear.svg",color),"Quitar todos los filtros",self.clear_filters)
        clear.setEnabled(self.has_filters())
        menu.addSeparator()
        total = len(self._columns)
        count = sum(self.column_visible(key) for key in self._index)
        menu.addAction(f"Columnas ({count}/{total})  ›",self.show_columns_panel)
        menu.addSeparator()
        group = QActionGroup(menu)
        scopes = [(SummaryScope.FILTERED,"Total filtrado"),(SummaryScope.ALL,"Total general")]
        if self._lazy.cfg.enabled:
            scopes[1] = (SummaryScope.LOADED,"Total cargado")
            scopes.append((SummaryScope.PROVIDER,"Total del proveedor"))
        for scope,title in scopes:
            action = menu.addAction(title)
            group.addAction(action)
            action.setCheckable(True)
            action.setChecked(scope==self._scope)
            action.triggered.connect(lambda _,s=scope:self.set_summary_scope(s))
        menu.addSeparator()
        menu.addAction("Expandir todo",self.expand_all)
        menu.addAction("Contraer todo",self.collapse_all)
        menu.addAction("Ocultar casillas" if self.checks else "Mostrar casillas",
                       lambda:self.set_checkable(not self.checks))
        menu.addAction("Recargar datos",self.reloadRequested.emit)
        return clean(self._add_excel_menu(menu))

    def show_options_menu(self):
        self._popup = self.build_options_menu()
        self._popup.popup(self._anchor(self._popup))

from ..powergrid.ui.menu_styles import clean
