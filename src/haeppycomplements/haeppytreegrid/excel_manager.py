from dataclasses import replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event
from concurrent.futures import CancelledError
from PySide6.QtCore import QObject, Signal, QRunnable, QThreadPool
from PySide6.QtWidgets import QFileDialog
from .excel_types import TreeExcelExportConfig


class Events(QObject):
    finished = Signal(object)
    progress = Signal(int,int)
    warning = Signal(str)


class Job(QRunnable):
    def __init__(self, grid, snap, path):
        super().__init__()
        self.snap = snap
        self.path = path
        self.stop = Event()
        self.events = Events()
        self.events.finished.connect(grid._excel_done)
        self.events.progress.connect(grid.exportProgress)
        self.events.warning.connect(grid.exportWarning)
        grid.destroyed.connect(self.stop.set)

    def check(self):
        if self.stop.is_set():
            raise CancelledError()

    def run(self):
        try:
            from .excel_export import render
            self.check()
            if self.snap.config.data_source=="provider":
                from .excel_provider import render_provider
                data = render_provider(self.snap,self.check,self.events.progress.emit,self.events.warning.emit)
            else:
                data = render(self.snap,self.check,self.events.progress.emit,self.events.warning.emit)
            if self.path:
                target = Path(self.path)
                with NamedTemporaryFile(dir=target.parent,delete=False) as tmp:
                    temp = Path(tmp.name)
                try:
                    temp.write_bytes(data)
                    self.check()
                    temp.replace(target)
                finally:
                    temp.unlink(missing_ok=True)
            result = self.path or data
        except Exception as exc:
            result = exc
        self.events.finished.emit(result)
        return result


class ExcelManager:
    _excel_config = TreeExcelExportConfig()
    _excel_job = None

    def get_excel_config(self):
        return self._excel_config

    def set_excel_config(self, config):
        if not isinstance(config, TreeExcelExportConfig):
            raise TypeError("Se requiere TreeExcelExportConfig")
        self._excel_config = config
        self.excelConfigChanged.emit(config)

    def _excel_value(self,key,value,fmt,config):
        return value,fmt,1

    def export_excel(self,path=None,save_dialog=False,open_file=None,*,config=None):
        return self._start_excel(path,config,open_file,save_dialog,False,False)

    def export_excel_async(self,path=None,*,config=None,open_file=None,as_bytes=False):
        return self._start_excel(path,config,open_file,False,True,as_bytes)

    def export_excel_bytes(self,*,config=None):
        return self._start_excel(None,config,False,False,False,True)

    def cancel_excel_export(self):
        if self._excel_job is None:
            return False
        self._excel_job.stop.set()
        return True

    def _start_excel(self,path,config,open_file,dialog,background,memory):
        if self._excel_job is not None:
            self.exportFailed.emit("Ya hay una exportación en curso")
            return None
        if memory:
            path = None
        elif path is None or dialog:
            default = (self.windowTitle() or "HaeppyTreeGrid").replace("/", "_") + ".xlsx"
            path,_ = QFileDialog.getSaveFileName(self,"Exportar a Excel",default,"Excel (*.xlsx)")
            if not path:
                return None
            if not path.lower().endswith(".xlsx"):
                path += ".xlsx"
        if path is not None:
            path = str(path)
            if not path:
                return None
        try:
            from .excel_snapshot import capture
            cfg = config if config is not None else self.get_excel_config()
            if not isinstance(cfg, TreeExcelExportConfig):
                raise TypeError("Se requiere TreeExcelExportConfig")
            if open_file is not None:
                cfg = replace(cfg,open_file=open_file)
            job = Job(self,capture(self,cfg),path)
        except Exception as exc:
            self.exportFailed.emit(str(exc))
            return None
        self._excel_job = job
        self.exportStarted.emit(path or "")
        if background:
            QThreadPool.globalInstance().start(job)
            return True
        result = job.run()
        return None if isinstance(result,Exception) else result

    def _excel_done(self,result):
        job = self._excel_job
        self._excel_job = None
        self.destroyed.disconnect(job.stop.set)
        if isinstance(result,CancelledError):
            self.exportCancelled.emit()
        elif isinstance(result,Exception):
            self.exportFailed.emit(str(result))
        elif isinstance(result,bytes):
            self.exportBytesReady.emit(result)
        else:
            self.exportFinished.emit(result)
            if job.snap.config.open_file:
                from ..powergrid.features.excel_export import open_excel_file
                try:
                    open_excel_file(result)
                except OSError as error:
                    self.exportWarning.emit(str(error))
