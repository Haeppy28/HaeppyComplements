# Acuerdos de HaeppyComplements

## Flujo de trabajo

- Responder en español y de forma breve. Comunicar novedades, decisiones pendientes y resultados. Evitar repetir acuerdos. Actualizar este documento cuando cambien.
- Antes de programar, presentar el plan y obtener aprobación. Detallar previamente los archivos que se crearán, modificarán, renombrarán o eliminarán.
- El usuario autoriza escribir código exclusivamente para prototipos visuales aislados antes de aprobar la maqueta. No modificar la biblioteca hasta que apruebe la maqueta. Usar PySide6 y los componentes reales, mostrar el resultado y ajustarlo hasta su aprobación. Una imagen generada no sirve como referencia exacta.
- Verificar la entrega contra la vista aprobada con los mismos datos, dimensiones, tema, fuentes, escala y entorno.

## Compatibilidad y diseño

- Conservar PowerGrid, el módulo haeppycomplements.powergrid, sus importaciones y la compatibilidad con aplicaciones existentes. Cancelada la migración a HaeppyGrid. Usar Haeppy para los nuevos componentes.
- HaeppyComplements Gallery aprobada para desarrollo progresivo. Mantener blanco, azul y gris, navegación lateral y pestañas Vista previa, Propiedades y Ejemplo. Sin líneas verticales entre columnas. La primera imagen es conceptual y no constituye aprobación visual final.

## Plan aprobado

0. Estabilización y estándares comunes.
1. PowerGrid. PG-01 edición en línea, PG-02 formato condicional, PG-03 vistas, PG-04 agrupaciones y subtotales, PG-05 columnas congeladas, PG-06 encabezados multinivel, PG-07 paginación y carga diferida, PG-08 exportación avanzada a Excel.
2. Árboles y árboles con columnas.
3. Selección, entradas con formato colombiano, periodos, fechas y fórmulas.
4. Pantallas y retroalimentación.
5. Importación y diseño de archivos planos.
6. Calendario, indicadores, gráficos, documentos y plantillas.

## PG-01

- Entrega de PG-01 aprobada por el usuario. Conservar las referencias visuales `prototypes/gallery_preview.py` y `prototypes/gallery_preview.png`.
- Separar el seguimiento interno de cambios de su presentación. Exponer consultas y señales para identificar filas y celdas modificadas, valores originales y actuales, y resultados de validación. Conservar la identidad al filtrar y ordenar.
- La aplicación consumidora decide si muestra marcas, colores, mensajes o botones y cómo los presenta. Evitar imponer indicadores, barras de errores, diálogos, botones o atajos de guardado. La galería puede demostrar estas opciones desde fuera del componente.
- La persistencia corresponde a la aplicación. Ofrecer herramientas para consultar, confirmar y descartar cambios.

## PG-02

- Propuesta funcional y maqueta de formato condicional aprobadas. Conservar `prototypes/conditional_preview.py` y `prototypes/conditional_preview.png` como referencias. Reglas opcionales por celda o fila, comparación entre columnas, condiciones personalizadas, prioridades, actualización dinámica y temas claro y oscuro. Los controles y contadores pertenecen a la galería. Exportación de estilos en PG-08.
- Entrega de PG-02 aprobada por el usuario.

## PG-03

- Propuesta funcional y maqueta aprobadas. Conservar `prototypes/views_preview.py` y `prototypes/views_preview.png` como referencias visuales.
- «He» significa HaeppyComplements. La aplicación consumidora proporciona los nombres por código y gestiona diálogos, usuarios, permisos y persistencia. He devuelve la estructura de la vista serializable a JSON, recibe las vistas almacenadas y las aplica. La barra «Mis vistas» de la galería es opcional y externa a PowerGrid.
- Entrega de PG-03 aprobada. Conservar save_state() v2 por defecto y usar v3 para vistas con filtros.

## PG-04

- Entrega de PG-04 aprobada. Mantener el icono predeterminado `>`, girado hacia abajo al expandir. Referencias en `prototypes/groups_preview.py` y `prototypes/groups_preview.png`.
- Usar la barra de resumen nativa de PowerGrid para el total general. Prever iconos de expansión y contracción suministrados por la aplicación. Verificar el orden Regional → Empresa con Sur abierto y Norte y Centro cerrados (referencia en `prototypes/groups_sur.png`).

## PG-05

- Propuesta funcional y maqueta aprobadas. Conservar `prototypes/frozen_preview.py` y `prototypes/frozen_preview.png`. Mantener redimensionamiento, reordenación dentro de cada zona, un desplegable general y las acciones «Congelar hasta esta columna» y «Descongelar columnas» en ambos encabezados. Plan técnico y barras redondeadas aprobados. Comparar con `prototypes/frozen_scrollbars.png`.
- Entrega de PG-05 aprobada, incluidas las barras redondeadas.

## PG-06

- Propuesta funcional y maqueta de encabezados multinivel aprobadas. Conservar `prototypes/headers_preview.py` y `prototypes/headers_preview.png` como referencias. Mantener filtros, ordenamiento y menús en los títulos de columna. El selector de niveles pertenece a la Gallery. Plan técnico y listado aprobados. Implementación realizada. Las vistas v6 guardan el número de niveles y la visibilidad. La aplicación conserva la jerarquía y los estilos. Entrega de PG-06 aprobada.

## PG-07

- Propuesta funcional, maqueta y caché opcional de paginación y carga diferida aprobadas. Plan técnico y listado aprobados. Caché desactivada por defecto. Entrega de PG-07 aprobada. Las vistas v7 solo guardan modalidad, tamaño y alcance del resumen como preferencias de paginación. Referencias en `prototypes/paging_preview.py` y `prototypes/paging_preview.png`. Datos locales y latencia simulada.

## PG-08

- Ejecutar las pruebas con el extra `dev` instalado, incluido `pytest-qt`, para detectar excepciones en el bucle de eventos de Qt como en GitHub Actions.

- Propuesta funcional y maqueta de exportación avanzada a Excel aprobadas. Plan técnico y listado de 33 archivos aprobados. Entrega de PG-08 aprobada. Fase PowerGrid PG-01 a PG-08 aprobada. Gallery con `--pg08`. La API clásica conserva la hoja plana sin configuración. La exportación avanzada usa `ExcelExportConfig` y `openpyxl` opcional. Maqueta aislada en `prototypes/excel_preview.py`, `prototypes/excel_preview.mjs` y `prototypes/excel_preview.png`. El generador local de muestra usa el entorno de Codex solo para el prototipo.
- PG-08 debe abrir el libro al guardar por defecto y reflejar la agrupación de la tabla. Sin agrupación activa, conservar el orden de detalle sin insertar grupos ni subtotales.
- PG-08 conserva el selector de alcance del resumen y coloca las opciones de Excel en el menú de la tabla. Usar los colores del tema para la barra de resumen y las líneas horizontales, sin bordes verticales.
- PG-08 debe obtener el estilo desde los tokens y las reglas activas de PowerGrid en el momento de exportar. El selector Claro, Oscuro y Personalizado pertenece a la maqueta de Gallery. Referencias en `prototypes/excel_preview.png` y `prototypes/excel_preview_dark.png`.

## Versión 2.1.0

- Publicación de PG-01 a PG-08 aprobada. Usar una única versión para el paquete y PowerGrid. Guía en `docs/guia_haeppycomplements_2_1_0.md`.

## PG-09 · Formato personalizado y ordenamiento independiente

- Propuesta funcional y maqueta aprobadas. Conservar `prototypes/format_preview.py` y `prototypes/format_preview.png` como referencias. Plan técnico, listado de 33 archivos, señal `formattingError` y modos de Excel `typed`, `display` y `raw` aprobados. Entrega de PG-09 y publicación 2.2.0 aprobadas. Gallery con `--pg09`.
- Opciones de ColumnDef: `preserve_display`, `display_formatter`, `sort_key` y `value_parser`. Conservar el comportamiento predeterminado. Los controles comparativos y la columna de valor de orden pertenecen a la demostración.

## Fase 2 · HaeppyTree (HT-01)

- PG-09 fusionado. Propuesta funcional y maqueta de HaeppyTree aprobadas. Plan técnico, API, archivos, save_state(), restore_state() y validador de movimientos aprobados. Entrega de HT-01 aprobada. Conservar las referencias en `prototypes/tree_preview.py`, `prototypes/tree_preview.png` y `prototypes/tree_preview_search.png`.
- La maqueta usa datos en memoria de organización y permisos. El panel lateral pertenece a Gallery. La búsqueda conserva la ruta y pausa el movimiento. Marcar una rama afecta también a sus hojas ocultas.
- Maqueta ampliada con Filtrar, Resaltar y Filtrar y resaltar (predeterminado). La Gallery permite cambiar fondo, color del texto, negrita, cursiva y subrayado de las coincidencias.

## Fase 2 · HaeppyTreeGrid (HTG-01)

- Propuesta funcional, división por fases y maqueta ampliada de HTG-01 aprobadas. Plan técnico, API, listado y ajustes internos de HaeppyTree aprobados. Entrega de HTG-01 aprobada. Conservar las referencias en `prototypes/treegrid_preview.py`, `prototypes/treegrid_preview.png` y `prototypes/treegrid_preview_distribution.png`.
- Maqueta aislada sobre HaeppyTree con centros de costo y distribución contable en memoria. Orden entre hermanos, consolidación de hojas sin duplicidades y porcentajes editables en el segundo escenario.
- HTG-01 jerarquía, columnas, filtros y operadores, menús, ordenamiento y barra de resumen de PowerGrid. Los filtros se aplican a las hojas conservando sus antecesores. Total filtrado por defecto y Total general opcional.
- HTG-02 edición, validaciones, cambios y agregaciones personalizadas. HTG-03 formato condicional, columnas congeladas y encabezados multinivel. HTG-04 vistas, persistencia y movimientos. HTG-05 Excel. HTG-06 carga diferida y optimización.
- HTG-01 separa consolidación y resumen. visible_nodes() respeta la expansión y filtered_leaves() incluye hojas contraídas. Gallery con `--htg01`. La edición de porcentajes, las barras y los colores condicionales son personalizaciones de los ejemplos.

## HTG-02 · Edición y agregaciones personalizadas

- Propuesta funcional y maqueta aprobadas con las barras redondeadas de PowerGrid en ambos ejes. Plan técnico, API, archivos, dependencias de columnas calculadas e integración de PowerGrid 2.2.1 aprobados. Entrega de HTG-02 aprobada. Conservar las referencias en `prototypes/treegrid_edit_preview.py`, `prototypes/treegrid_edit_preview.png` y `prototypes/treegrid_edit_error.png`.
- La demostración usa distribución de nómina en memoria. Las marcas, mensajes, reglas de negocio y controles de confirmación pertenecen a la Gallery.

- Gallery con `--htg02`. Conservar las dos referencias a 1420 × 940. Las validaciones de rama y lote incluyen las hojas ocultas. Las agregaciones siguen el alcance del resumen.
- PowerGrid 2.2.1 publicado, verificado e integrado desde la etiqueta v2.2.1. Mantener las pruebas de Escape, geometría del editor y destrucción de la tabla.

## HTG-03 · Formato condicional, columnas congeladas y encabezados multinivel

- Propuesta funcional y maqueta aprobadas. Plan técnico, API pública, listado de archivos, ProgressStyle y congelación inicial de la columna jerárquica aprobados. Conservar las referencias en `prototypes/treegrid_format_preview.py`, `prototypes/treegrid_format_preview.png` y `prototypes/treegrid_format_scroll.png`.
- Maqueta aislada con presupuesto por centro de costo, controles de reglas en Gallery, dos columnas congeladas inicialmente y selector de uno a tres niveles.
- Implementación en Gallery con `--htg03`. Verificar ambas capturas a 1450 × 990. Las demos anteriores usan cero columnas congeladas para conservar sus referencias.

- Entrega de HTG-03 aprobada.

## HTG-04 · Vistas, persistencia y movimientos

- Propuesta funcional y maqueta aprobadas. Plan técnico y listado de archivos aprobados. Referencias en `prototypes/treegrid_views_preview.py`, `prototypes/treegrid_views_preview.png` y `prototypes/treegrid_views_moved.png`.
- La Gallery guarda vistas JSON en memoria. La vista conserva preferencias y navegación. Los traslados y su historial son independientes de las vistas. La demo pausa movimientos con búsqueda, filtros u orden activos.
- Gallery con `--htg04`. Comparar ambas capturas a 1450 × 1050. Conservar lectura del estado v1 de HaeppyTree y separar el historial de movimientos de los cambios de edición.
- Entrega de HTG-04 aprobada.

## HTG-05 · Exportación avanzada a Excel

- Propuesta funcional y maqueta aprobadas, incluidas las opciones adicionales de fórmulas, rutas jerárquicas y generación en memoria. Plan técnico, API, 29 archivos, exportación asíncrona cancelable, path_headers, exportWarning y barras independientes aprobados. Prototipo aislado en `prototypes/treegrid_excel_preview.py`, referencias en `prototypes/treegrid_excel_preview.png`, `prototypes/treegrid_excel_menu.png` y `prototypes/treegrid_excel_sample.xlsx`.
- La demo ofrece árbol filtrado con esquema, filas visibles o centros filtrados. El resumen conserva el alcance elegido en la tabla. Las opciones y la exportación se encuentran en el menú de la tabla.
- Gallery con `--htg05`. Conservar la vista a 1450 × 990 y el libro de referencia. El menú ampliado separa barras y colores e incluye fórmulas, rutas y conservación de ramas contraídas.
- Entrega de HTG-05 aprobada.

## HTG-06 · Carga diferida y optimización

- Propuesta funcional, maqueta y seis extensiones aprobadas. Plan técnico, API pública, 62 archivos y proveedores por señales aprobados. Referencias en `prototypes/treegrid_lazy_preview.py`, `prototypes/treegrid_lazy_preview.png` y `prototypes/treegrid_lazy_error.png`.
- Demo con proveedor simulado de 100.000 centros, carga por bloques al expandir ramas, cancelación, reintento, liberación y caché opcional. Los filtros, la búsqueda y los totales de la demo operan sobre centros cargados.
- Extensiones aprobadas para HTG-06: carga automática al desplazarse, búsqueda y filtros remotos, totales del proveedor, protección de cambios pendientes, exportación completa desde el proveedor y límite de memoria con liberación LRU.
- Gallery con `--htg06`. Comparar los estados inicial y de error a 1450 × 990. Las respuestas deben identificarse por solicitud. No mezclar los totales del proveedor con los locales.

## Versión 2.3.0 · Cierre de la fase 2

- Entrega de HTG-06 y cierre de la fase 2 aprobados. Preparación del PR y de la versión 2.3.0 con HaeppyTree y HaeppyTreeGrid. Guía en `docs/guia_haeppycomplements_2_3_0.md`.
- El flujo de publicación se activa al subir la etiqueta de versión. La preparación del PR no incluye publicar la etiqueta.

## PG-10 y HTG-07 · Resúmenes y filtros

- Propuesta funcional, maqueta, plan técnico, API, archivos y dos extensiones aprobados. Mantener las referencias `prototypes/grid_refinements_preview.py` y `prototypes/grid_refinements_*.png`. Comparar a 1320 × 860 en la Gallery con `--pg10` y `--htg07`.
- Cada celda conserva su ancho. Los cálculos usan dos resúmenes numéricos simples, muestran la operación al pasar el cursor y se integran con vistas y Excel. El tamaño del panel de valores se conserva por instancia durante la sesión.
- Al pasar del texto a valores se preseleccionan las coincidencias. Aplicar reemplaza el filtro de texto de esa columna y cancelar conserva el estado. Guía en `docs/ajustes_powergrid_treegrid.md`.
- Entrega de PG-10 y HTG-07 aprobada. PR y preparación de la versión 2.4.0 autorizados. La etiqueta de publicación se reserva para después de la fusión.

## 2.4.1 · Paletas de PowerGrid y HaeppyTreeGrid

- Maqueta, plan técnico, archivos, API de tokens de HaeppyTreeGrid y generación de colores derivados aprobados. Referencias en `prototypes/grid_palette_preview.py` y `prototypes/grid_palette_preview.png` a 1060 × 620.
- Cada tabla debe mantener su paleta independiente. Respetar las personalizaciones explícitas y actualizar los controles abiertos al cambiar el tema. Mantener las reglas condicionales y los colores semánticos.
- Entrega 2.4.1 aprobada. PR y preparación de la publicación autorizados. Reservar la etiqueta v2.4.1 para después de la fusión.
