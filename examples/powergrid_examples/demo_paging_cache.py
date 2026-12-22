"""Alternar entre páginas para ver los aciertos de la caché."""
from PySide6.QtWidgets import QApplication
from haeppycomplements.powergrid import PageCacheConfig

if __package__:
    from .demo_paging_external import demo as external
else:
    from demo_paging_external import demo as external


def demo():
    grid = external(cache=PageCacheConfig(enabled=True, max_pages=3, ttl_seconds=60))

    def show(info):
        grid.setWindowTitle(f"Caché · {info['pages']} páginas · {info['hits']} aciertos")

    grid.cacheChanged.connect(show)
    show(grid.cache_info())
    return grid


if __name__ == "__main__":
    app = QApplication([])
    window = demo()
    window.show()
    app.exec()
