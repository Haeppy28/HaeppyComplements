from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import QComboBox, QLabel
from ..features.summaries import BAR_LABELS
from ..core.summary_types import SummaryCalculation, SYMBOLS
from .menu_styles import Popup, label, colors

class Selector(QComboBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(colors(self)["header_indicator"]),1.2,Qt.SolidLine,Qt.RoundCap))
        p.translate(self.width()-17,self.height()//2)
        p.drawLine(-5,-2,0,3)
        p.drawLine(0,3,5,-2)
        p.end()

class Calculation(Popup):
    def __init__(self,g,key):
        super().__init__(g,"Resumen calculado · "+g.column_def(key).title)
        self.key=key
        self.fields=[]
        current=g.summary_calculation(key)
        self.decimals=current.decimals if current else 2
        names=[c for c in g._columns if c.type=="number" and c.key!=key and not g.summary_calculation(c.key)]
        options=[c.key for c in names if g.summary_op(c.key)] or [c.key for c in names] or [None]
        a,op,b,pct=(current.left,current.operation,current.right,current.format=="percentage") if current else (options[-1],"divide",options[0],True)
        for title,initial in [("Primer resumen",a),("Operación",op),("Segundo resumen",b),("Mostrar como",pct)]:
            self.box.addWidget(QLabel(title))
            box=Selector()
            box.setAccessibleName(title)
            if title=="Operación":
                for k,v in zip(SYMBOLS,["Dividir","Multiplicar","Sumar","Restar"]):
                    box.addItem(SYMBOLS[k]+"   "+v,k)
            elif title=="Mostrar como":
                box.addItem("Porcentaje",True)
                box.addItem("Número",False)
            else:
                for c in names:
                    box.addItem(c.title+" · "+BAR_LABELS.get(g.summary_op(c.key),"Sin resumen"),c.key)
            box.setCurrentIndex(max(0,box.findData(initial)))
            self.box.addWidget(box)
            self.fields.append(box)
        self.result=label(self.box,"","font-size:13px;font-weight:600;color:@summary_calculation;background:@accent_soft;border-radius:6px;padding:6px;")
        self.buttons(self.clear)
        for b in self.fields:
            b.currentIndexChanged.connect(self.refresh)
        self.refresh()
    def configuration(self):
        left, op, right, pct = [box.currentData() for box in self.fields]
        if left and right:
            return SummaryCalculation(left, op, right, "percentage" if pct else "number", self.decimals)

    def refresh(self):
        calc = self.configuration()
        self.apply_button.setEnabled(calc is not None)
        value = calc.display(calc.evaluate(self.g.summary_raw_value)) if calc else "—"
        self.result.setText("Resultado     " + value)

    def clear(self):
        self.g.set_summary(self.key, None)
        self.close()

    def apply(self):
        self.g.set_summary_calculation(self.key, self.configuration())
        self.close()
