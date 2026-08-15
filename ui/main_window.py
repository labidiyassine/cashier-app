from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QPushButton, QLabel,
    QStackedWidget, QFrame,
)
from PyQt6.QtGui import QFont
from core import app_settings
from ui.pages.cashier import CashierPage
from ui.pages.products_admin import ProductsAdminPage, SuppliersPage
from config.settings import APP_NAME


class MainWindow(QMainWindow):

    def __init__(self, business_id=1, cashier_id=1):
        super().__init__()
        self.business_id = business_id
        self.cashier_id  = cashier_id
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self._nav_buttons = {}
        self._pages = QStackedWidget()
        self._restaurant_nav_key = "Tables"
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ──────────────────────────────────────────────────────────
        self._sidebar = QFrame()
        self._sidebar.setFixedWidth(180)
        self._sidebar.setStyleSheet("background-color: #1e1e2e;")
        self._sidebar_layout = QVBoxLayout(self._sidebar)
        self._sidebar_layout.setContentsMargins(0, 0, 0, 0)
        self._sidebar_layout.setSpacing(0)

        app_label = QLabel(APP_NAME)
        app_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        app_label.setStyleSheet("color: white; padding: 20px 16px 12px;")
        app_label.setWordWrap(True)
        self._sidebar_layout.addWidget(app_label)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #444;")
        self._sidebar_layout.addWidget(divider)

        # Fixed nav pages
        self._cashier_page = self._make_cashier_page()
        self._products_page = ProductsAdminPage(self.business_id)
        self._suppliers_page = SuppliersPage(self.business_id)
        self._add_nav(self._sidebar_layout, "Cashier", self._cashier_page)
        self._add_nav(self._sidebar_layout, "Products", self._products_page)
        self._add_nav(self._sidebar_layout, "Suppliers", self._suppliers_page)

        self._sidebar_layout.addStretch()

        version = QLabel("v0.1.0")
        version.setStyleSheet("color: #555; padding: 12px;")
        version.setFont(QFont("Arial", 9))
        self._sidebar_layout.addWidget(version)

        root.addWidget(self._sidebar)
        root.addWidget(self._pages, stretch=1)

        # Add restaurant nav if already enabled
        if app_settings.get_restaurant_mode(self.business_id):
            self._add_restaurant_nav()

        self.refresh_translations()

        # Activate first page
        if self._nav_buttons:
            next(iter(self._nav_buttons.values())).click()

    def _add_nav(self, layout, label_key, page):
        btn = QPushButton(app_settings.tr(label_key, self.business_id))
        btn.setFixedHeight(44)
        btn.setCheckable(True)
        btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #aaa;
                border: none;
                text-align: left;
                padding: 0 16px;
                font-size: 13px;
            }
            QPushButton:hover   { background: #2a2a40; color: white; }
            QPushButton:checked { background: #3a3a5c; color: white; font-weight: bold; }
        """)
        idx = self._pages.addWidget(page)
        btn.clicked.connect(lambda _, i=idx: self._switch_page(i))
        layout.addWidget(btn)
        self._nav_buttons[label_key] = btn

    def _add_restaurant_nav(self):
        if self._restaurant_nav_key in self._nav_buttons:
            return
        from modules.restaurant.ui import RestaurantPage
        # Insert before the stretch — find stretch index
        stretch_idx = None
        for i in range(self._sidebar_layout.count()):
            item = self._sidebar_layout.itemAt(i)
            if item.spacerItem():
                stretch_idx = i
                break
        page = RestaurantPage(self.business_id, cashier_id=self.cashier_id)
        btn = QPushButton(app_settings.tr("Tables", self.business_id))
        btn.setFixedHeight(44)
        btn.setCheckable(True)
        btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #aaa;
                border: none;
                text-align: left;
                padding: 0 16px;
                font-size: 13px;
            }
            QPushButton:hover   { background: #2a2a40; color: white; }
            QPushButton:checked { background: #3a3a5c; color: white; font-weight: bold; }
        """)
        idx = self._pages.addWidget(page)
        btn.clicked.connect(lambda _, i=idx: self._switch_page(i))
        if stretch_idx is not None:
            self._sidebar_layout.insertWidget(stretch_idx, btn)
        else:
            self._sidebar_layout.addWidget(btn)
        self._nav_buttons[self._restaurant_nav_key] = btn

    def _remove_restaurant_nav(self):
        btn = self._nav_buttons.pop(self._restaurant_nav_key, None)
        if btn:
            self._sidebar_layout.removeWidget(btn)
            btn.deleteLater()

    def on_restaurant_mode_changed(self, enabled):
        if enabled:
            self._add_restaurant_nav()
        else:
            self._remove_restaurant_nav()
        self.refresh_translations()

    def refresh_translations(self):
        for label_key, btn in self._nav_buttons.items():
            btn.setText(app_settings.tr(label_key, self.business_id))
        if hasattr(self, "_cashier_page") and hasattr(self._cashier_page, "refresh_translations"):
            self._cashier_page.refresh_translations()
        if hasattr(self, "_products_page") and hasattr(self._products_page, "refresh_translations"):
            self._products_page.refresh_translations()
        if hasattr(self, "_suppliers_page") and hasattr(self._suppliers_page, "refresh_translations"):
            self._suppliers_page.refresh_translations()

    def _switch_page(self, index):
        self._pages.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons.values()):
            btn.setChecked(i == index)
        cashier_page = getattr(self, "_cashier_page", None)
        if cashier_page is not None and self._pages.currentWidget() is cashier_page:
            cashier_page.load_products()

    def _make_cashier_page(self):
        page = CashierPage(
            self.business_id,
            self.cashier_id,
            on_language_changed=self.refresh_translations,
            on_restaurant_mode_changed=self.on_restaurant_mode_changed,
        )
        return page
