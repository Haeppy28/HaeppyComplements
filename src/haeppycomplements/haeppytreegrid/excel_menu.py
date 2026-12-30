from dataclasses import replace
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu

SCOPES = {"tree":"Árbol filtrado con ramas plegables", "visible":"Solo filas visibles",
          "leaves":"Solo centros filtrados"}
MODES = {"typed":"Valores numéricos", "display":"Texto mostrado", "raw":"Datos originales"}


class ExcelMenu:
    def _excel_choose(self,key,value):
        self.set_excel_config(replace(self.get_excel_config(), **{key:value}))

    def _export_dialog(self):
        self.export_excel_async()

    def _excel_options(self,menu):
        def choices(key,items,current):
            group = QActionGroup(menu)
            for value,title in items:
                a = menu.addAction(title)
                a.setCheckable(True)
                a.setChecked(value==current)
                group.addAction(a)
                a.triggered.connect(lambda _,v=value:self._excel_choose(key,v))
        if self.get_lazy_config().enabled:
            choices("data_source", [("loaded","Datos cargados"),("provider","Proveedor completo")],
                    self.get_excel_config().data_source)
            menu.addSeparator()
        choices("scope",SCOPES.items(),self.get_excel_config().scope)
        menu.addSeparator()
        choices("value_mode",MODES.items(),self.get_excel_config().value_mode)
        menu.addSeparator()
        for key,title in [("include_multilevel_headers","Encabezados multinivel"),
                          ("include_conditional_formatting","Formato condicional"),
                          ("include_progress_bars","Barras de progreso"),
                          ("include_formulas","Fórmulas de consolidación"),
                          ("include_path","Ruta de cada centro"),
                          ("preserve_expansion","Conservar ramas contraídas"),
                          ("include_summary","Incluir resumen de la tabla"),
                          ("freeze_headers","Inmovilizar encabezados"),
                          ("freeze_columns","Inmovilizar columnas congeladas"),
                          ("open_file","Abrir al guardar")]:
            a=menu.addAction(title)
            a.setCheckable(True)
            if key=="include_path":
                a.setEnabled(self.get_excel_config().scope=="leaves")
            if key=="preserve_expansion":
                a.setEnabled(self.get_excel_config().scope=="tree")
            a.setChecked(getattr(self.get_excel_config(),key))
            a.triggered.connect(lambda checked,k=key:self._excel_choose(k,checked))
        menu.addSeparator()
        menu.addAction("Exportar a Excel…",self._export_dialog)

    def _add_excel_menu(self, menu):
        first=menu.actions()[0]
        action=menu.addAction("Exportar a Excel…",self._export_dialog)
        menu.insertAction(first,action)
        sub=QMenu("Opciones de Excel",menu)
        sub.setObjectName("PowerGridOptionsMenu")
        sub.setStyleSheet("QMenu#PowerGridOptionsMenu::indicator:checked {background:#2563eb; border:2px solid #dbeafe; border-radius:4px;}")
        self._excel_options(sub)
        menu.insertMenu(first,sub)
        menu.insertSeparator(first)
        return menu
