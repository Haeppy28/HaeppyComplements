"""Reusable paging footer. All data operations are delegated to PowerGrid."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSpinBox

CONTROL = """QComboBox,QSpinBox {background:white;color:#163560;border:1px solid #c5d4e9;
border-radius:6px;padding:6px 10px;font-size:14px;}
QComboBox:hover,QSpinBox:focus {border-color:#6697ef;}"""
BUTTON = """QPushButton {background:white;color:#205bc4;border:1px solid #cedbee;
border-radius:6px;padding:5px 9px;font-size:15px;font-weight:600;}
QPushButton:hover {background:#eff6ff;}
QPushButton:disabled {background:#f7f9fc;color:#98a9c0;border-color:#e4eaf2;}"""
MUTED = "font-size:14px;color:#52657e;"


def combo(layout, items, width):
    box = QComboBox()
    box.addItems(items)
    box.setFixedWidth(width)
    box.setStyleSheet(CONTROL)
    layout.addWidget(box)
    return box


def button(layout, text, hint, action):
    btn = QPushButton(text)
    btn.setAccessibleName(hint)
    btn.setToolTip(hint)
    btn.setStyleSheet(BUTTON)
    btn.clicked.connect(lambda checked=False: action())
    layout.addWidget(btn)
    return btn


def label(layout, text, style):
    widget = QLabel(text)
    widget.setStyleSheet(style)
    layout.addWidget(widget)
    return widget


class PagingBar(QFrame):
    def __init__(self, grid):
        super().__init__(grid)
        self.setObjectName("PowerGridPagingBar")
        foot = QHBoxLayout(self)
        foot.setContentsMargins(13, 13, 13, 13)
        foot.setSpacing(7)
        self.status = label(foot, "", MUTED)
        foot.addStretch()
        self.size_label = label(foot, "Filas por página", MUTED)
        self.size = combo(foot, ["10", "25", "50", "100"], 80)
        foot.addSpacing(12)
        self.first = button(foot, "«", "Primera página", grid.first_page)
        self.prev = button(foot, "‹", "Página anterior", grid.previous_page)
        self.page_label = label(foot, "Página", MUTED)
        self.jump = QSpinBox()
        self.jump.setButtonSymbols(QSpinBox.NoButtons)
        self.jump.setAlignment(Qt.AlignCenter)
        self.jump.setFixedWidth(54)
        self.jump.setStyleSheet(CONTROL)
        self.jump.setAccessibleName("Ir a página")
        foot.addWidget(self.jump)
        self.pages = label(foot, "", MUTED)
        self.next = button(foot, "›", "Página siguiente", grid.next_page)
        self.last = button(foot, "»", "Última página", grid.last_page)
        self.nav = (self.first, self.prev, self.page_label, self.jump, self.pages, self.next, self.last)
        self.more = button(foot, "Cargar más", "Solicitar otro bloque", grid.load_more)
        self.retry = button(foot, "Reintentar", "Repetir la solicitud", grid.retry_request)
        self.size.currentIndexChanged.connect(
            lambda i: grid.set_page_size(int(self.size.itemText(i))) if i >= 0 else None)
        self.jump.editingFinished.connect(lambda: self.jump.value() != grid.current_page()
                                          and grid.go_to_page(self.jump.value()))
        self.apply_tokens(grid.tokens())

    def apply_tokens(self, tokens):
        self.muted = tokens.get("paging_text", "#52657e")
        self.danger = tokens.get("paging_error", "#b42318")
        self.setStyleSheet("QFrame#PowerGridPagingBar {background:%s;border:1px solid %s;border-radius:9px;}"
                           % (tokens.get("surface", "white"), tokens.get("paging_border", "#d5dfec")))
        controls = CONTROL.replace("white", tokens.get("surface", "white")).replace(
            "#163560", tokens.get("paging_control", "#163560")).replace("#c5d4e9", tokens.get("paging_input_border", "#c5d4e9"))
        for widget in (self.jump, self.size):
            widget.setStyleSheet(controls)
        for widget in (self.size_label, self.page_label, self.pages, self.status):
            widget.setStyleSheet(MUTED.replace("#52657e", self.muted))
        for widget in (self.first, self.prev, self.next, self.last, self.more, self.retry):
            widget.setStyleSheet(BUTTON.replace("white", tokens.get("surface", "white"))
                                 .replace("#205bc4", tokens.get("paging_action", "#205bc4"))
                                 .replace("#f7f9fc", tokens.get("paging_disabled", "#f7f9fc"))
                                 .replace("#eff6ff", tokens.get("paging_hover", "#eff6ff")))

    def render(self, info, config):
        self.setVisible(config.mode != "none" and config.show_navigation)
        lazy = info.mode in ("infinite", "load_more")
        page, count, total = info.page, info.loaded_rows, info.total_rows
        available = not info.loading and not (info.error and config.show_errors)
        sizes = list(config.page_sizes)
        if config.page_size not in sizes:
            sizes.append(config.page_size)
        blocked = self.size.blockSignals(True)
        if [self.size.itemText(i) for i in range(self.size.count())] != list(map(str, sizes)):
            self.size.clear()
            self.size.addItems(list(map(str, sizes)))
        self.size.setCurrentText(str(config.page_size))
        self.size.blockSignals(blocked)
        self.size_label.setText("Filas por bloque" if lazy else "Filas por página")
        self.size_label.setVisible(config.show_page_size)
        self.size.setVisible(config.show_page_size)
        for widget in self.nav:
            widget.setVisible(not lazy)
        for widget in (self.page_label, self.jump, self.pages):
            widget.setVisible(not lazy and config.show_page_input)
        maximum = min(2147483647, info.total_pages or page)
        self.jump.setFixedWidth(max(54, 26 + self.jump.fontMetrics().horizontalAdvance(str(maximum))))
        self.jump.setRange(0 if total == 0 else 1, maximum)
        self.jump.setValue(0 if total == 0 else min(page, maximum))
        self.jump.setEnabled(available and total != 0)
        self.pages.setText("" if total is None else f"de {info.total_pages}")
        self.first.setEnabled(available and page > 1)
        self.prev.setEnabled(available and page > 1)
        self.next.setEnabled(available and info.has_more)
        self.last.setEnabled(available and total is not None and info.has_more)
        self.more.setVisible(info.mode == "load_more" and info.has_more and not info.error)
        self.more.setEnabled(available)
        self.retry.setVisible(bool(info.error and config.show_errors))
        self.status.setVisible(config.show_record_count or (info.loading and config.show_loading)
                               or bool(info.error and config.show_errors))
        self.status.setStyleSheet("font-size:14px;color:%s;" % (
            self.danger if info.error and config.show_errors else self.muted))
        suffix = "" if total is None else f" de {total}"
        if info.error and config.show_errors:
            text = info.error.message
        elif info.loading and config.show_loading:
            text = "Cargando registros…"
        elif not count:
            text = "0 registros"
        elif lazy:
            text = f"{count}{suffix} registros cargados"
            if not info.has_more:
                text += "   ·   Fin de los resultados"
        else:
            start = (page - 1) * info.page_size + 1
            text = f"{start}–{start + count - 1}{suffix} registros"
        self.status.setTextFormat(Qt.PlainText)
        self.status.setText(text)
