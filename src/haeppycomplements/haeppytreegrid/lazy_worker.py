from PySide6.QtCore import QRunnable, QObject, Signal


class Delivery(QObject):
    ready = Signal(str,object,object)


class Worker(QRunnable):
    def __init__(self, provider, req, delivery, stop):
        super().__init__()
        self.provider, self.req, self.delivery, self.stop = provider,req,delivery,stop

    def run(self):
        if self.stop.is_set():
            return
        try:
            result,error = self.provider(self.req),None
        except Exception as exc:
            result,error = None,str(exc)
        if not self.stop.is_set():
            self.delivery.ready.emit(self.req.request_id,result,error)
