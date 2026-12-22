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
