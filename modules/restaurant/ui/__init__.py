from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QStackedWidget, QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from modules.restaurant.ui.tables_page import TablesPage
from modules.restaurant.ui.categories_page import CategoriesPage
from modules.restaurant.ui.analytics_page import AnalyticsPage

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"

# Stack indexes
_IDX_TABS  = 0   # tabbed view (Table Map / Categories / Analytics)
_IDX_ORDER = 1   # per-table order page


class RestaurantPage(QWidget):
    def __init__(self, business_id, cashier_id=1, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self.cashier_id  = cashier_id
        self._build_ui()

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Outer stack: [0] tabbed view, [1] order page
        self._outer = QStackedWidget()

        # ── Tabbed view ───────────────────────────────────────────────────────
        tabs_widget = QWidget()
        tabs_widget.setStyleSheet(f"background:{PAGE_BG};")
        tabs_root = QVBoxLayout(tabs_widget)
        tabs_root.setContentsMargins(0, 0, 0, 0)
        tabs_root.setSpacing(0)

        tab_bar = QWidget()
        tab_bar.setStyleSheet(f"background:{CARD_BG};border-bottom:1px solid {BORDER};")
        tab_lo = QHBoxLayout(tab_bar)
        tab_lo.setContentsMargins(16, 0, 16, 0)
        tab_lo.setSpacing(4)

        self._inner = QStackedWidget()
        self._tab_btns = []

        self._tables_page = TablesPage(
            self.business_id,
            on_open_table=self._open_table,
        )
        self._categories_page = CategoriesPage(self.business_id)
        self._analytics_page  = AnalyticsPage(self.business_id)

        tabs = [
            ("🗺  Table Map",   self._tables_page),
            ("🍽  Categories",  self._categories_page),
            ("📊  Analytics",   self._analytics_page),
        ]
        for i, (label, page) in enumerate(tabs):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setFixedHeight(40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(self._tab_style(False))
            btn.clicked.connect(lambda _, idx=i: self._switch_tab(idx))
            tab_lo.addWidget(btn)
            self._tab_btns.append(btn)
            self._inner.addWidget(page)

        tab_lo.addStretch()
        tabs_root.addWidget(tab_bar)
        tabs_root.addWidget(self._inner, stretch=1)

        self._outer.addWidget(tabs_widget)   # index 0

        # Order page placeholder — replaced dynamically
        self._order_placeholder = QWidget()
        self._outer.addWidget(self._order_placeholder)  # index 1

        root.addWidget(self._outer, stretch=1)
        self._switch_tab(0)

    # ── Tab helpers ───────────────────────────────────────────────────────────

    def _tab_style(self, active):
        if active:
            return (
                f"QPushButton{{background:transparent;color:{ACCENT};"
                f"border:none;border-bottom:2px solid {ACCENT};"
                "padding:0 16px;font-size:13px;font-weight:bold;}}"
            )
        return (
            f"QPushButton{{background:transparent;color:{TEXT_SEC};"
            "border:none;border-bottom:2px solid transparent;"
            "padding:0 16px;font-size:13px;}}"
            f"QPushButton:hover{{color:{TEXT_PRI};}}"
        )

    def _switch_tab(self, idx):
        self._inner.setCurrentIndex(idx)
        for i, btn in enumerate(self._tab_btns):
            btn.setChecked(i == idx)
            btn.setStyleSheet(self._tab_style(i == idx))

    # ── Table → Order navigation ──────────────────────────────────────────────

    def _open_table(self, table):
        from modules.restaurant.ui.order_page import TableOrderPage

        # Remove old order page if present
        old = self._outer.widget(_IDX_ORDER)
        if old:
            self._outer.removeWidget(old)
            old.deleteLater()

        order_page = TableOrderPage(
            business_id=self.business_id,
            cashier_id=self.cashier_id,
            table=table,
            on_back=self._back_to_tables,
        )
        self._outer.insertWidget(_IDX_ORDER, order_page)
        self._outer.setCurrentIndex(_IDX_ORDER)

    def _back_to_tables(self):
        self._outer.setCurrentIndex(_IDX_TABS)
        self._tables_page.refresh()
        self._switch_tab(0)
