from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog, QMessageBox
from PyQt6.QtCore import Qt

from core import app_settings
from core import sales as sales_core
from core.receipt import save_sale_pdf
from ui.pages.dashboard_common import PAGE_BG, ACCENT, TEXT_PRI, TEXT_SEC, lbl, hline, metric_card, make_table, money, make_text_item


class BillsPage(QWidget):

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
        self.title_lbl = lbl(app_settings.tr("Bills", self.business_id), 19, True)
        top.addWidget(self.title_lbl)
        top.addStretch()
        self.download_btn = QPushButton("Download PDF")
        self.download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_btn.setFixedHeight(34)
        self.download_btn.setStyleSheet(
            f"QPushButton{{background:{TEXT_PRI};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            f"QPushButton:hover{{background:#32364A;}}"
        )
        self.download_btn.clicked.connect(self.download_selected_invoice)
        top.addWidget(self.download_btn)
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

        self.recent_lbl = lbl(app_settings.tr("Recent bills", self.business_id), 14, True)
        root.addWidget(self.recent_lbl)
        root.addWidget(hline())

        self.bills_table = make_table(["Bill #", "Date", "Cashier", "Method", "Total"])
        self.bills_table.setSelectionBehavior(self.bills_table.SelectionBehavior.SelectRows)
        root.addWidget(self.bills_table, stretch=1)

    def _selected_sale_id(self):
        row = self.bills_table.currentRow()
        if row < 0:
            return None
        item = self.bills_table.item(row, 0)
        if not item:
            return None
        try:
            return int(item.text())
        except ValueError:
            return None

    def download_selected_invoice(self):
        sale_id = self._selected_sale_id()
        if sale_id is None:
            QMessageBox.information(self, app_settings.tr("Bills", self.business_id), "Select an invoice first.")
            return

        sale = sales_core.get_by_id(self.business_id, sale_id)
        if not sale:
            QMessageBox.warning(self, app_settings.tr("Bills", self.business_id), "Invoice not found.")
            return

        default_name = f"invoice_{sale_id}.pdf"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Invoice PDF",
            default_name,
            "PDF Files (*.pdf)",
        )
        if not file_path:
            return
        if not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"

        save_sale_pdf(self.business_id, sale_id, sale, file_path)
        QMessageBox.information(self, app_settings.tr("Bills", self.business_id), f"Invoice saved to:\n{file_path}")

    def refresh_translations(self):
        self.title_lbl.setText(app_settings.tr("Bills", self.business_id))
        self.refresh_btn.setText(app_settings.tr("Refresh", self.business_id))
        self.recent_lbl.setText(app_settings.tr("Recent bills", self.business_id))
        self.bills_table.setHorizontalHeaderLabels([
            app_settings.tr("Bill #", self.business_id),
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
        recent = sales_core.get_recent(self.business_id, limit=25)
        total_sales = len(recent)
        total_amount = sum(float(item.get("total", 0)) for item in recent)
        cash_sales = sum(1 for item in recent if (item.get("payment_method") or "").lower() == "cash")
        card_sales = total_sales - cash_sales

        self._clear_metrics()
        for title, value, color in [
            (app_settings.tr("Bills", self.business_id), str(total_sales), TEXT_PRI),
            ("Total value", money(total_amount), ACCENT),
            (app_settings.tr("Cash", self.business_id), str(cash_sales), "#1D9E75"),
            ("Other", str(card_sales), TEXT_SEC),
        ]:
            self.metrics_row.addWidget(metric_card(title, value, color=color))
        self.metrics_row.addStretch()

        self.bills_table.setRowCount(0)
        for row_index, sale in enumerate(recent):
            self.bills_table.insertRow(row_index)
            created_at = sale.get("created_at")
            date_text = created_at.strftime("%Y-%m-%d %H:%M") if hasattr(created_at, "strftime") else str(created_at or "")
            self.bills_table.setItem(row_index, 0, make_text_item(str(sale.get("id", "")), bold=True))
            self.bills_table.setItem(row_index, 1, make_text_item(date_text))
            self.bills_table.setItem(row_index, 2, make_text_item(sale.get("cashier_name") or ""))
            self.bills_table.setItem(row_index, 3, make_text_item(str(sale.get("payment_method") or "")))
            self.bills_table.setItem(row_index, 4, make_text_item(money(sale.get("total", 0)), color=ACCENT, bold=True))
