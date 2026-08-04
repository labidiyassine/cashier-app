from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QMessageBox
from PyQt6.QtCore import Qt

from core import app_settings
from core import products as product_core
from ui.pages.dashboard_common import PAGE_BG, ACCENT, TEXT_PRI, TEXT_SEC, BORDER, lbl, hline, metric_card, make_table, money, make_text_item


class StockPage(QWidget):

    def __init__(self, business_id, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        top = QHBoxLayout()
        self.title_lbl = lbl(app_settings.tr("Stock", self.business_id), 19, True)
        top.addWidget(self.title_lbl)
        top.addStretch()
        self.shift_btn = QPushButton(app_settings.tr("Start day", self.business_id))
        self.shift_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shift_btn.setFixedHeight(34)
        self.shift_btn.setStyleSheet(
            f"QPushButton{{background:{TEXT_PRI};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            "QPushButton:hover{background:#33384D;}"
        )
        self.shift_btn.clicked.connect(self._start_day)
        top.addWidget(self.shift_btn)

        self.end_shift_btn = QPushButton(app_settings.tr("End shift", self.business_id))
        self.end_shift_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.end_shift_btn.setFixedHeight(34)
        self.end_shift_btn.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_SEC};border:1px solid {BORDER};border-radius:8px;padding:0 16px;}}"
        )
        self.end_shift_btn.clicked.connect(self._end_shift)
        top.addWidget(self.end_shift_btn)

        self.refresh_btn = QPushButton(app_settings.tr("Refresh", self.business_id))
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        self.refresh_btn.clicked.connect(self.refresh)
        top.addWidget(self.refresh_btn)
        root.addLayout(top)

        self.metrics_row = QHBoxLayout()
        self.metrics_row.setSpacing(12)
        root.addLayout(self.metrics_row)

        self.inventory_lbl = lbl(app_settings.tr("Inventory", self.business_id), 14, True)
        root.addWidget(self.inventory_lbl)
        root.addWidget(hline())

        self.stock_table = make_table(["Product", "Barcode", "Stock", "Price", "Category"])
        root.addWidget(self.stock_table, stretch=1)

    def refresh_translations(self):
        self.title_lbl.setText(app_settings.tr("Stock", self.business_id))
        self.shift_btn.setText(app_settings.tr("Start day", self.business_id))
        self.end_shift_btn.setText(app_settings.tr("End shift", self.business_id))
        self.refresh_btn.setText(app_settings.tr("Refresh", self.business_id))
        self.inventory_lbl.setText(app_settings.tr("Inventory", self.business_id))
        self.stock_table.setHorizontalHeaderLabels([
            app_settings.tr("Product", self.business_id),
            app_settings.tr("Barcode", self.business_id),
            app_settings.tr("Stock", self.business_id),
            app_settings.tr("Price", self.business_id),
            app_settings.tr("Category", self.business_id),
        ])
        self.refresh()

    def _clear_metrics(self):
        while self.metrics_row.count():
            item = self.metrics_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def refresh(self):
        data = product_core.get_all(self.business_id)

        total = len(data)
        in_stock = sum(1 for item in data if item.get("stock", 0) > 0)
        low_stock = sum(1 for item in data if 0 < item.get("stock", 0) <= 5)
        out_stock = sum(1 for item in data if item.get("stock", 0) == 0)

        self._clear_metrics()
        for title, value, color in [
            (app_settings.tr("Products", self.business_id), str(total), TEXT_PRI),
            (app_settings.tr("In stock", self.business_id), str(in_stock), "#1D9E75"),
            (app_settings.tr("Low stock", self.business_id), str(low_stock), "#C77D00"),
            (app_settings.tr("Out of stock", self.business_id), str(out_stock), "#D03550"),
        ]:
            self.metrics_row.addWidget(metric_card(title, value, color=color))
        self.metrics_row.addStretch()

        self.stock_table.setRowCount(0)
        for row_index, product in enumerate(data):
            self.stock_table.insertRow(row_index)
            stock = int(product.get("stock", 0))
            stock_color = "#D03550" if stock == 0 else "#C77D00" if stock <= 5 else "#1D9E75"

            self.stock_table.setItem(row_index, 0, make_text_item(product.get("name") or "", bold=True))
            self.stock_table.setItem(row_index, 1, make_text_item(product.get("barcode") or "-"))
            self.stock_table.setItem(row_index, 2, make_text_item(str(stock), color=stock_color, bold=True))
            self.stock_table.setItem(row_index, 3, make_text_item(money(product.get("price", 0)), color=ACCENT))
            self.stock_table.setItem(row_index, 4, make_text_item(product.get("category") or "Other"))

    def _start_day(self):
        app_settings.start_day(self.business_id)
        from ui.dialogs.styled_message import information as styled_info
        styled_info(self, app_settings.tr("Day started", self.business_id), app_settings.tr("Shift start saved.", self.business_id))

    def _end_shift(self):
        app_settings.end_shift(self.business_id)
        from ui.dialogs.styled_message import information as styled_info
        styled_info(self, app_settings.tr("Shift ended", self.business_id), app_settings.tr("Shift ended", self.business_id))
