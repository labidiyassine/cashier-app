from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QFrame, QScrollArea, QDateEdit,
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QFont

from modules.restaurant import analytics as analytics_core
from core import app_settings
from config.settings import CURRENCY

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"


def _card(title, value, color=TEXT_PRI):
    f = QFrame()
    f.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
    lo = QVBoxLayout(f)
    lo.setContentsMargins(16, 12, 16, 12)
    lo.setSpacing(4)
    t = QLabel(title)
    t.setStyleSheet(f"color:{TEXT_SEC};font-size:11px;background:transparent;")
    v = QLabel(str(value))
    v.setFont(QFont("Arial", 20, QFont.Weight.Medium))
    v.setStyleSheet(f"color:{color};background:transparent;")
    lo.addWidget(t)
    lo.addWidget(v)
    return f


def _bar(label, qty, max_qty, color=ACCENT):
    row = QFrame()
    row.setStyleSheet("background:transparent;border:none;")
    lo = QHBoxLayout(row)
    lo.setContentsMargins(0, 2, 0, 2)
    lo.setSpacing(8)

    lbl = QLabel(label)
    lbl.setFixedWidth(160)
    lbl.setStyleSheet(f"color:{TEXT_PRI};font-size:12px;background:transparent;")
    lo.addWidget(lbl)

    bar_bg = QFrame()
    bar_bg.setFixedHeight(18)
    bar_bg.setStyleSheet(f"background:#F0F2F8;border-radius:9px;border:none;")
    bar_inner = QFrame(bar_bg)
    bar_inner.setFixedHeight(18)
    pct = int((qty / max_qty) * 200) if max_qty else 0
    bar_inner.setFixedWidth(max(pct, 4))
    bar_inner.setStyleSheet(f"background:{color};border-radius:9px;border:none;")
    lo.addWidget(bar_bg, stretch=1)

    qty_lbl = QLabel(str(int(qty)))
    qty_lbl.setFixedWidth(40)
    qty_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    qty_lbl.setStyleSheet(f"color:{TEXT_SEC};font-size:11px;background:transparent;")
    lo.addWidget(qty_lbl)
    return row


class AnalyticsPage(QWidget):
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

        # Header
        top = QHBoxLayout()
        title = QLabel('<span style="color:#1A1C2A;font-size:19px;font-weight:500;">Restaurant </span>'
                       '<span style="color:#E8445A;font-size:19px;font-weight:500;">Analytics</span>')
        top.addWidget(title)
        top.addStretch()

        self.period_box = QComboBox()
        for label, val in [("Today", "today"), ("This Week", "week"), ("This Shift", "shift"), ("Custom", "custom")]:
            self.period_box.addItem(label, val)
        self.period_box.currentIndexChanged.connect(self._on_period_change)
        top.addWidget(self.period_box)

        self.date_from = QDateEdit(QDate.currentDate())
        self.date_from.setCalendarPopup(True)
        self.date_from.setVisible(False)
        top.addWidget(self.date_from)

        self.date_to = QDateEdit(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        self.date_to.setVisible(False)
        top.addWidget(self.date_to)

        btn_refresh = QPushButton("Refresh")
        btn_refresh.setFixedHeight(34)
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        btn_refresh.clicked.connect(self.refresh)
        top.addWidget(btn_refresh)
        root.addLayout(top)

        # Summary cards row
        self._summary_row = QHBoxLayout()
        self._summary_row.setSpacing(12)
        root.addLayout(self._summary_row)

        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        self._content = QWidget()
        self._content.setStyleSheet("background:transparent;")
        self._content_lo = QVBoxLayout(self._content)
        self._content_lo.setContentsMargins(0, 0, 0, 0)
        self._content_lo.setSpacing(20)
        scroll.setWidget(self._content)
        root.addWidget(scroll, stretch=1)

    def _on_period_change(self):
        is_custom = self.period_box.currentData() == "custom"
        self.date_from.setVisible(is_custom)
        self.date_to.setVisible(is_custom)

    def _period_kwargs(self):
        period = self.period_box.currentData()
        kwargs = {"period": period}
        if period == "shift":
            kwargs["shift_start"] = app_settings.get_day_started_at(self.business_id)
        if period == "custom":
            kwargs["start_dt"] = self.date_from.date().toPyDate()
            kwargs["end_dt"] = self.date_to.date().toPyDate()
        return kwargs

    def refresh(self):
        # Clear summary
        while self._summary_row.count():
            item = self._summary_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Clear content
        while self._content_lo.count():
            item = self._content_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        kwargs = self._period_kwargs()
        summ = analytics_core.summary(self.business_id, **kwargs)
        by_cat = analytics_core.sales_by_category(self.business_id, **kwargs)
        by_prod = analytics_core.sales_by_product(self.business_id, **kwargs)
        top5 = by_prod[:5]

        # Summary cards
        for title, value, color in [
            ("Orders", str(int(summ.get("order_count", 0))), TEXT_PRI),
            ("Items Sold", str(int(summ.get("total_items", 0))), "#1D9E75"),
            ("Revenue", f"{float(summ.get('total_revenue', 0)):.3f} {CURRENCY}", ACCENT),
            ("Best Seller", top5[0]["product_name"] if top5 else "—", "#C77D00"),
        ]:
            self._summary_row.addWidget(_card(title, value, color))
        self._summary_row.addStretch()

        # Top 5 bar chart
        if top5:
            self._content_lo.addWidget(self._section("Top 5 Products"))
            chart = QFrame()
            chart.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
            chart_lo = QVBoxLayout(chart)
            chart_lo.setContentsMargins(16, 12, 16, 12)
            chart_lo.setSpacing(6)
            max_qty = max(float(r["total_qty"]) for r in top5)
            colors = [ACCENT, "#C77D00", "#1D9E75", "#5B8DEF", "#888CA0"]
            for i, row in enumerate(top5):
                chart_lo.addWidget(_bar(row["product_name"], float(row["total_qty"]), max_qty, colors[i % len(colors)]))
            self._content_lo.addWidget(chart)

        # By category
        if by_cat:
            self._content_lo.addWidget(self._section("Sales by Category"))
            cat_frame = QFrame()
            cat_frame.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
            cat_lo = QVBoxLayout(cat_frame)
            cat_lo.setContentsMargins(16, 12, 16, 12)
            cat_lo.setSpacing(4)
            for row in by_cat:
                r = QHBoxLayout()
                name = QLabel(row["category"])
                name.setStyleSheet(f"color:{TEXT_PRI};font-size:12px;background:transparent;")
                qty = QLabel(f"{int(row['total_qty'])} items")
                qty.setStyleSheet(f"color:{TEXT_SEC};font-size:12px;background:transparent;")
                rev = QLabel(f"{float(row['total_revenue']):.3f} {CURRENCY}")
                rev.setStyleSheet(f"color:{ACCENT};font-size:12px;font-weight:bold;background:transparent;")
                r.addWidget(name, stretch=1)
                r.addWidget(qty)
                r.addSpacing(16)
                r.addWidget(rev)
                cat_lo.addLayout(r)
            self._content_lo.addWidget(cat_frame)

        # By product (full list)
        if by_prod:
            self._content_lo.addWidget(self._section("All Products"))
            prod_frame = QFrame()
            prod_frame.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
            prod_lo = QVBoxLayout(prod_frame)
            prod_lo.setContentsMargins(16, 12, 16, 12)
            prod_lo.setSpacing(4)
            for row in by_prod:
                r = QHBoxLayout()
                name = QLabel(row["product_name"])
                name.setStyleSheet(f"color:{TEXT_PRI};font-size:12px;background:transparent;")
                cat = QLabel(row["category"])
                cat.setStyleSheet(f"color:{TEXT_SEC};font-size:11px;background:transparent;")
                qty = QLabel(f"{int(row['total_qty'])} sold")
                qty.setStyleSheet(f"color:{TEXT_SEC};font-size:12px;background:transparent;")
                rev = QLabel(f"{float(row['total_revenue']):.3f} {CURRENCY}")
                rev.setStyleSheet(f"color:{ACCENT};font-size:12px;font-weight:bold;background:transparent;")
                r.addWidget(name, stretch=1)
                r.addWidget(cat)
                r.addSpacing(16)
                r.addWidget(qty)
                r.addSpacing(16)
                r.addWidget(rev)
                prod_lo.addLayout(r)
            self._content_lo.addWidget(prod_frame)

        if not by_prod and not by_cat:
            empty = QLabel("No restaurant sales data for this period.")
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._content_lo.addWidget(empty)

        self._content_lo.addStretch()

    def _section(self, title):
        lbl = QLabel(title)
        lbl.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        lbl.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        return lbl
