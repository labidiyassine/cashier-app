from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidgetItem
from PyQt6.QtCore import Qt

from core import app_settings
from core import sales as sales_core
from ui.pages.dashboard_common import PAGE_BG, ACCENT, TEXT_PRI, TEXT_SEC, CARD_BG, BORDER, lbl, hline, metric_card, make_table, money, make_text_item


class ReportsPage(QWidget):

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
        self.title_lbl = lbl(app_settings.tr("Reports", self.business_id), 19, True)
        top.addWidget(self.title_lbl)
        top.addStretch()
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

        self.recent_lbl = lbl(app_settings.tr("Recent sales", self.business_id), 14, True)
        root.addWidget(self.recent_lbl)
        root.addWidget(hline())

        self.sales_table = make_table(["Sale #", "Date", "Cashier", "Method", "Total"])
        root.addWidget(self.sales_table, stretch=1)

    def refresh_translations(self):
        self.title_lbl.setText(app_settings.tr("Reports", self.business_id))
        self.refresh_btn.setText(app_settings.tr("Refresh", self.business_id))
        self.recent_lbl.setText(app_settings.tr("Recent sales", self.business_id))
        self.sales_table.setHorizontalHeaderLabels([
            app_settings.tr("Sale #", self.business_id),
            app_settings.tr("Date", self.business_id),
            app_settings.tr("Cashier", self.business_id),
            app_settings.tr("Method", self.business_id),
            app_settings.tr("Total", self.business_id),
        ])
        self.refresh()

    def _clear_metrics(self):
        while self.metrics_row.count():
            item = self.metrics_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def refresh(self):
        today_summary = sales_core.get_daily_summary(self.business_id) or {}
        week_summary = sales_core.get_weekly_summary(self.business_id) or {}
        shift_started = app_settings.get_day_started_at(self.business_id)
        shift_summary = sales_core.get_summary_between(self.business_id, shift_started) if shift_started else {}
        recent = sales_core.get_recent(self.business_id, limit=15)

        self._clear_metrics()
        metrics = [
            (f"{app_settings.tr('Today', self.business_id)} sales", str(int(today_summary.get("sale_count", 0))), TEXT_PRI),
            (f"{app_settings.tr('Today', self.business_id)} revenue", money(today_summary.get("revenue", 0)), ACCENT),
            (f"{app_settings.tr('Shift', self.business_id)} sales", str(int(shift_summary.get("sale_count", 0))), "#1D9E75"),
            (f"{app_settings.tr('Week', self.business_id)} revenue", money(week_summary.get("revenue", 0)), TEXT_SEC),
        ]
        for title, value, color in metrics:
            self.metrics_row.addWidget(metric_card(title, value, color=color))
        self.metrics_row.addStretch()

        self.sales_table.setRowCount(0)
        for row_index, sale in enumerate(recent):
            self.sales_table.insertRow(row_index)
            sale_id = str(sale.get("id", ""))
            created_at = sale.get("created_at")
            date_text = created_at.strftime("%Y-%m-%d %H:%M") if hasattr(created_at, "strftime") else str(created_at or "")
            self.sales_table.setItem(row_index, 0, make_text_item(sale_id, bold=True))
            self.sales_table.setItem(row_index, 1, make_text_item(date_text))
            self.sales_table.setItem(row_index, 2, make_text_item(sale.get("cashier_name") or ""))
            self.sales_table.setItem(row_index, 3, make_text_item(str(sale.get("payment_method") or "")))
            self.sales_table.setItem(row_index, 4, make_text_item(money(sale.get("total", 0)), color=ACCENT, bold=True))
