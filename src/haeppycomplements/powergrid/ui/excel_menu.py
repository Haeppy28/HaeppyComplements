"""Options shared by the main and contextual Excel actions."""
from dataclasses import replace

from PySide6.QtGui import QActionGroup


def add_excel_menu(grid, menu, export):
    options = menu.addMenu("Opciones de Excel")
    options.setObjectName(menu.objectName())
    tokens = grid.tokens()
    checked = tokens.get("accent", "#2463eb")
    if checked == "#2563eb":
        checked = "#2463eb"
    options.setStyleSheet("QMenu#PowerGridOptionsMenu::indicator:checked {"
                          "background:%s;border:3px solid %s;border-radius:4px;}"
                          "QMenu#PowerGridOptionsMenu::indicator:exclusive {border-radius:8px;}"
                          % (checked, tokens.get("band_top_bg", "#dceaff")))
    options.setEnabled(export.isEnabled())
    config = grid.get_excel_config()
    paging = grid.get_paging()
    modes = [("current", "Página actual")]
    if paging.mode in ("infinite", "load_more"):
        modes = [("loaded", "Registros cargados")]
    if paging.mode != "none":
        modes.append(("filtered", "Todos los filtrados"))
    else:
        modes = [("current", "Todos los filtrados")]
    scope = QActionGroup(options)

    def update(**values):
        grid.set_excel_config(replace(grid.get_excel_config(), **values))

    for key, title in modes:
        action = options.addAction(title)
        scope.addAction(action)
        action.setCheckable(True)
        action.setChecked(len(modes) == 1 or (key == "filtered") == (config.scope == "filtered"))
        action.triggered.connect(lambda checked, k=key: update(scope=k))
        if key == "filtered" and paging.source == "external":
            action.setEnabled(grid.has_excel_provider())
    options.addSeparator()
    modes_menu = options.addMenu("Valores de las celdas")
    modes_menu.setObjectName(menu.objectName())
    values = QActionGroup(modes_menu)
    for mode, label in (("typed", "Valores tipados"), ("display", "Texto visible"),
                        ("raw", "Valores originales")):
        action = modes_menu.addAction(label)
        values.addAction(action)
        action.setCheckable(True)
        action.setChecked(config.value_mode == mode)
        action.triggered.connect(lambda checked, m=mode: update(value_mode=m))

    options.addSeparator()
    for name, title, enabled in (
        ("include_multilevel_headers","Encabezados multinivel",grid.header_groups_visible()),
        ("include_conditional_formatting","Formato condicional",bool(grid.get_rules())),
        ("include_summary","Total general",grid.summary_visible()),
    ):
        action = options.addAction(title)
        action.setCheckable(True)
        action.setEnabled(enabled)
        action.setChecked(enabled and getattr(config, name))
        action.toggled.connect(lambda checked, k=name: update(**{k:checked}))
