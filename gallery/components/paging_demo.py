"""PG-07. Simulated external application with global filters and sorting."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from haeppycomplements.powergrid import ColumnDef, PowerGrid, PagingConfig, PageResult, PageError
from haeppycomplements.powergrid.ui.paging_bar import combo, MUTED
from .frozen_demo import rows


def columns():
    return [
        ColumnDef("id", "Código", width=104, is_key=True, summary="count"),
        ColumnDef("name", "Asesor", width=178),
        ColumnDef("region", "Regional", width=116),
        ColumnDef("company", "Empresa", width=135),
        ColumnDef("sales", "Ventas", type="number", format="$ #,##0", width=176, summary="sum"),
        ColumnDef("fee", "Comisión", type="number", format="$ #,##0", stretch=True, summary="sum"),
    ]


def records():
    result = [[*row[:4], row[5], row[7]] for row in rows()]
    names = "Valeria Mateo Paula Gabriel Isabel Martín Natalia Nicolás Sofía Samuel Daniela Esteban Camila Andrés Mariana Tomás".split()
    surnames = "Torres Moreno Arias Suárez Vélez Salazar Díaz Vargas Rojas García Ramos León Ruiz Cano Peña Gil".split()
    for i in range(len(result), 247):
        sales = (95 + i * 73 % 420) * 10000
        result.append([f"A-{101+i}", names[i % 16] + " " + surnames[i // 16],
                       ("Centro", "Sur", "Norte")[i % 3], ("Andina", "Horizonte")[i % 2],
                       sales, sales // 20])
    return result


def build_paging(self, tabs, page, panel, label):
    self.resize(1232, 844)
    props = QWidget()
    self.tabs.addTab(props, "Propiedades")
    options = QVBoxLayout(props)
    label(options, "Proveedor de prueba", "font-size:20px;font-weight:600;")
    label(options, "247 registros locales. El retraso simula la respuesta de la aplicación.", MUTED)
    self.fail = QCheckBox("Simular un error en la próxima solicitud")
    options.addWidget(self.fail)
    label(options, "Vuelve a Vista previa y solicita otra página o bloque para probar Reintentar.", MUTED)
    options.addStretch()
    example = QLabel("Filtra Regional por Sur y ordena Ventas. Cambia de página para comprobar el orden.\n\n"
                     "En Carga al desplazar, llega al final de la tabla para recibir otro bloque.\n"
                     "En Carga con botón, pulsa Cargar más. Compara ambos alcances del resumen.\n\n"
                     "Copiar y exportar usan las filas recibidas por la tabla.")
    example.setStyleSheet("color:#345579;font-size:15px;")
    self.tabs.addTab(example, "Ejemplo")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 20, 0, 0)
    layout.setSpacing(16)
    outline = "background:white;border:1px solid #d5dfec;border-radius:9px;"
    card = panel(layout, padding=16, style=outline)
    heading = QHBoxLayout()
    card.addLayout(heading)
    label(heading, "Liquidación de comisiones", "font-size:20px;font-weight:600;")
    heading.addStretch()
    label(heading, "Modo", MUTED)
    self.mode = combo(heading, ["Paginación", "Carga al desplazar", "Carga con botón"], 173)
    heading.addSpacing(8)
    label(heading, "Resumen", MUTED)
    self.scope = combo(heading, ["Página actual", "Total filtrado"], 151)
    grid = PowerGrid(columns(), [], summary=True, row_height=32, zebra=False,
                     tokens={"font_size": "11pt"}, frozen_count=2,
                     paging=PagingConfig(mode="paged", source="external", page_size=10))
    self.grid = grid
    card.addWidget(grid, 1)
    layout.addWidget(grid.paging_bar)
    layout.setStretch(0, 1)
    source = PowerGrid(columns(), records(), parent=page, summary=True)
    source.hide()
    mode, scope, fail = self.mode, self.scope, self.fail
    timer = QTimer(page)
    timer.setSingleShot(True)
    pending = None

    def query(req):
        with source.proxy.batch_refresh():
            source.clear_filters()
            for item in req.filters:
                source.set_filter(item.column, item.operator, item.text)
                if item.values is not None:
                    source.proxy.set_value_filter(source.column_keys().index(item.column), item.values)
            if req.sort:
                source.sort_by(req.sort.column, req.sort.order)
            else:
                source.sort_by("", None)

    def deliver():
        req = pending
        if fail.isChecked():
            fail.setChecked(False)
            grid.set_page_error(PageError(req.request_id, "No se pudieron cargar los datos"))
            return
        query(req)
        for key, op in req.summaries.items():
            source.set_summary(key, op)
        indices = source.proxy.source_rows()[req.offset:req.offset + req.limit]
        grid.set_page_result(PageResult(req.request_id, [source.model.row_object(i) for i in indices],
                                        source.visible_row_count(),
                                        summaries={k: source.summary_value(k) for k in req.summaries}))

    def fetch(req):
        nonlocal pending
        pending = req
        if req.request_id == 1:
            deliver()
        else:
            timer.start(420)

    def values(req):
        query(req)
        grid.set_filter_values(req.request_id, source._value_filter_values(
            source.column_keys().index(req.filter_column)))

    def change_mode(index):
        scope.setItemText(0, "Filas cargadas" if index else "Página actual")
        grid.set_paging_mode(("paged", "infinite", "load_more")[index])

    def sync_scope(*_):
        scope.blockSignals(True)
        scope.setCurrentIndex(int(grid.get_paging().summary_scope == "filtered"))
        scope.blockSignals(False)

    timer.timeout.connect(deliver)
    grid.pageRequested.connect(fetch)
    grid.requestCancelled.connect(lambda *_: timer.stop())
    grid.filterValuesRequested.connect(values)
    grid.stateChanged.connect(sync_scope)
    mode.currentIndexChanged.connect(change_mode)
    scope.currentIndexChanged.connect(lambda i: grid.set_summary_scope("filtered" if i else "current"))
    grid.reload_data()
