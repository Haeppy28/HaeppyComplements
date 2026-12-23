"""HaeppyComplements - Suite de componentes PySide6 reutilizables.

El primer componente es PowerGrid (tabla avanzada con filtros, resumenes,
subtablas con lazy loading, exportacion a Excel y estilos parametrizables).
Cada componente vive en un subpaquete propio (``haeppycomplements.powergrid``
y futuros ``haeppycomplements.*``) totalmente independiente de los demas.
"""

__version__ = "2.2.1"

# Registro de componentes disponibles (para descubrimiento y utilidades futuras).
COMPONENTS = ("powergrid",)
