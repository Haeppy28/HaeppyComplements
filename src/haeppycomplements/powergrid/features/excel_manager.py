"""Export jobs have their own request IDs, query and lifecycle, independent of PG-07."""
from copy import copy
import itertools
import os
import tempfile
from dataclasses import replace
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot

from ..core.excel_snapshot import ExcelSnapshot
from ..core.paging_query import request
from ..core.paging_edits import write_value

_serial = itertools.count(1)


class Writer(QRunnable):
    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        job = self.job
        try:
            from .excel_export import write_book
            write_book(job.snap, job.temp, job.stop, job.progress.emit)
            error = None
        except Exception as exc:
            error = exc
        job.completed.emit(error)


class ExcelJob(QObject):
    completed = Signal(object)
    progress = Signal(int, int)

    def __init__(self, grid, path, config):
        super().__init__()
        self.grid = grid
        self.path = os.path.abspath(path)
        self.config = config
        self.stop = Event()
        self.temp = None
        self.waiting = None
        self.page = 1
        self.total = None
        self.writing = False
        self.completed.connect(self.finish)
        self.progress.connect(self.report)
        grid.destroyed.connect(self.stop.set)

    @Slot(int, int)
    def report(self, done, total):
        if not self.stop.is_set():
            self.grid.exportProgress.emit(done, total)

    def start(self):
        self.grid.exportStarted.emit(self.path)
        if self.stop.is_set():
            return
        try:
            self.snap = ExcelSnapshot(self.grid, self.config)
            if self.snap.external:
                if not self.grid.has_excel_provider():
                    raise ValueError("Conecta exportDataRequested para exportar todos los filtrados")
                QTimer.singleShot(0, self.ask)
            else:
                self.write()
        except Exception as exc:
            self.finish(exc)

    def ask(self):
        if self.stop.is_set():
            return
        cfg = replace(self.snap.paging, page_size=self.config.block_size)
        self.waiting = next(_serial)
        query = request(self.snap.query, cfg, self.waiting, self.page, "export")
        self.grid.exportDataRequested.emit(query)

    def receive(self, result):
        if self.waiting is None or result.request_id != self.waiting:
            return False
        self.waiting = None
        try:
            if hasattr(result, "message"):
                raise ValueError(result.message)
            if result.total_rows is not None:
                if self.total is not None and self.total != result.total_rows:
                    raise ValueError("El total cambió durante la exportación")
                self.total = result.total_rows
            block = result.rows
            size = self.config.block_size
            for record in block:
                obj = copy(record)
                if self.snap.pending:
                    key = self.grid.model._extract(obj)[self.snap.key_col]
                    for col, value in self.snap.pending.get(key, {}).items():
                        obj = write_value(obj, self.snap.columns[col].key, col, value)
                self.snap.records.append(obj)
            n = len(self.snap.records)
            if n >= 1048576:
                raise ValueError("Se superó el límite de filas de Excel")
            more = result.has_more
            if more is None:
                more = n < self.total if self.total is not None else len(block) == size
            if (len(block) > size or (more and len(block) != size)
                    or (self.total is not None and (n > self.total or more != (n < self.total)))):
                raise ValueError("Bloque de exportación incompleto o inconsistente")
            if more:
                self.page += 1
                QTimer.singleShot(0, self.ask)
            else:
                self.write()
        except Exception as exc:
            self.finish(exc)
        return True

    def write(self):
        if self.stop.is_set():
            return
        with tempfile.NamedTemporaryFile(dir=os.path.dirname(self.path), suffix=".xlsx", delete=False) as f:
            self.temp = f.name
        self.writing = True
        QThreadPool.globalInstance().start(Writer(self))

    def cancel(self):
        self.stop.set()
        if not self.writing:
            self.finish(None)

    @Slot(object)
    def finish(self, error):
        self.waiting = None
        try:
            if not self.stop.is_set() and error is None:
                os.replace(self.temp, self.path)
        except OSError as exc:
            error = exc
        finally:
            if self.temp and os.path.exists(self.temp):
                try:
                    os.unlink(self.temp)
                except OSError as exc:
                    error = exc
        grid = self.grid
        from shiboken6 import isValid
        if not isValid(grid):
            return
        grid._excel_job = None
        grid.destroyed.disconnect(self.stop.set)
        if self.stop.is_set():
            grid.exportCancelled.emit()
        elif error is not None:
            grid.exportFailed.emit(str(error))
        else:
            grid.exportFinished.emit(self.path)
            if self.config.open_file:
                from .excel_export import open_excel_file
                try:
                    open_excel_file(self.path)
                except OSError as exc:
                    grid.exportFailed.emit(str(exc))
        self.deleteLater()
