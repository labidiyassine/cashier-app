from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QScrollArea, QGridLayout, QFrame, QDialog, QLineEdit,
    QMessageBox, QSizePolicy, QButtonGroup,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

from core import products as product_core
from core import sales as sales_core
from core import app_settings
from config.settings import CURRENCY, TAX_RATE as DEFAULT_TAX_RATE
from core.app_settings import get_tax
from modules.restaurant import orders as orders_core
from modules.restaurant import tables as tables_core
from modules.restaurant import categories as categories_core
from ui.dialogs.payment import PaymentDialog
from modules.restaurant.receipt import print_table_bill

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"
THUMB_BG = "#F0F2F8"
GREEN    = "#1D9E75"


def _lbl(text, size=13, bold=False, color=TEXT_PRI):
    w = QLabel(text)
    f = QFont("Arial", size)
    f.setBold(bold)
    w.setFont(f)
    w.setStyleSheet(f"color:{color};background:transparent;")
    return w


def _hline():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"color:{BORDER};")
    return line


class _CatBtn(QPushButton):
    def __init__(self, label, active=False):
        super().__init__(label)
        self.setCheckable(True)
        self.setChecked(active)
        self.setFixedHeight(30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._paint()
        self.toggled.connect(self._paint)

    def _paint(self):
        if self.isChecked():
            self.setStyleSheet(
                f"QPushButton{{background:{ACCENT};color:white;border:none;"
                "border-radius:15px;padding:0 14px;font-size:12px;}}"
            )
        else:
            self.setStyleSheet(
                f"QPushButton{{background:{CARD_BG};color:{TEXT_SEC};"
                f"border:1px solid {BORDER};border-radius:15px;"
                "padding:0 14px;font-size:12px;}}"
                f"QPushButton:hover{{background:#F0F2F8;}}"
            )


class _ProductCard(QFrame):
    def __init__(self, product, on_click):
        super().__init__()
        self._product = product
        self._on_click = on_click
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(90)
        self._ns = f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
        self._hs = f"QFrame{{background:{CARD_BG};border:1px solid {ACCENT};border-radius:12px;}}"
        self.setStyleSheet(self._ns)

        lo = QVBoxLayout(self)
        lo.setContentsMargins(10, 8, 10, 8)
        lo.setSpacing(3)

        name = QLabel(product["name"])
        name.setFont(QFont("Arial", 11, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        name.setWordWrap(True)
        lo.addWidget(name)

        lo.addWidget(_lbl(f"{float(product['price']):.3f} {CURRENCY}", 11, color=ACCENT))

    def enterEvent(self, e):
        self.setStyleSheet(self._hs)

    def leaveEvent(self, e):
        self.setStyleSheet(self._ns)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._product)
        super().mousePressEvent(e)


class _CartRow(QFrame):
    def __init__(self, item, on_inc, on_dec, on_remove):
        super().__init__()
        self.setStyleSheet("background:transparent;border:none;")
        lo = QHBoxLayout(self)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.setSpacing(6)

        info = QVBoxLayout()
        info.setSpacing(1)
        n = QLabel(item["name"])
        n.setFont(QFont("Arial", 11, QFont.Weight.Medium))
        n.setStyleSheet(f"color:{TEXT_PRI};")
        p = QLabel(f"{float(item['unit_price']):.3f} {CURRENCY}")
        p.setFont(QFont("Arial", 10))
        p.setStyleSheet(f"color:{TEXT_SEC};")
        info.addWidget(n)
        info.addWidget(p)
        lo.addLayout(info, stretch=1)

        right = QHBoxLayout()
        right.setSpacing(4)

        def _qty_btn(txt, slot):
            b = QPushButton(txt)
            b.setFixedSize(22, 22)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton{{background:none;border:1px solid {BORDER};"
                f"border-radius:11px;font-size:14px;color:{TEXT_SEC};}}"
                f"QPushButton:hover{{border-color:{ACCENT};color:{ACCENT};}}"
            )
            b.clicked.connect(slot)
            return b

        qty_lbl = QLabel(str(int(item["quantity"])))
        qty_lbl.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        qty_lbl.setStyleSheet(f"color:{TEXT_PRI};")
        qty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qty_lbl.setFixedWidth(22)

        right.addWidget(_qty_btn("−", on_dec))
        right.addWidget(qty_lbl)
        right.addWidget(_qty_btn("+", on_inc))

        sub = QLabel(f"{float(item['subtotal']):.3f}")
        sub.setFont(QFont("Arial", 11, QFont.Weight.Medium))
        sub.setStyleSheet(f"color:{TEXT_PRI};")
        sub.setFixedWidth(52)
        sub.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        right.addWidget(sub)

        rm = QPushButton("✕")
        rm.setFixedSize(20, 20)
        rm.setCursor(Qt.CursorShape.PointingHandCursor)
        rm.setStyleSheet(
            f"QPushButton{{background:#FFE8EB;color:{ACCENT};"
            "border:none;border-radius:10px;font-size:10px;}}"
            f"QPushButton:hover{{background:{ACCENT};color:white;}}"
        )
        rm.clicked.connect(on_remove)
        right.addWidget(rm)

        lo.addLayout(right)


class TableOrderPage(QWidget):
    """Full-screen order page for a single table."""

    def __init__(self, business_id, cashier_id, table, on_back, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self.cashier_id  = cashier_id
        self.table       = table
        self.on_back     = on_back
        self._order_id   = None
        self._all_products = []
        self._active_cat   = None
        self._build_ui()
        self._load_order()

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addLayout(self._mk_left(), stretch=1)
        root.addWidget(self._mk_right())

    def _mk_left(self):
        lo = QVBoxLayout()
        lo.setContentsMargins(20, 16, 12, 16)
        lo.setSpacing(0)

        # Header row
        hdr = QHBoxLayout()
        back_btn = QPushButton("← Tables")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setFixedHeight(32)
        back_btn.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_SEC};border:1px solid {BORDER};"
            "border-radius:8px;padding:0 12px;font-size:12px;}}"
            f"QPushButton:hover{{color:{TEXT_PRI};}}"
        )
        back_btn.clicked.connect(self._go_back)
        hdr.addWidget(back_btn)
        hdr.addSpacing(12)

        self._title_lbl = QLabel()
        self._title_lbl.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        self._title_lbl.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        hdr.addWidget(self._title_lbl)
        hdr.addStretch()

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search products…")
        self._search.setFixedSize(200, 34)
        self._search.setStyleSheet(
            f"QLineEdit{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 10px;font-size:12px;color:{TEXT_PRI};}}"
        )
        hdr.addWidget(self._search)
        lo.addLayout(hdr)
        lo.addSpacing(10)

        # Category pills
        cat_scroll = QScrollArea()
        cat_scroll.setFixedHeight(40)
        cat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cat_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        cat_scroll.setStyleSheet("background:transparent;border:none;")
        cat_scroll.setWidgetResizable(True)
        self._cat_container = QWidget()
        self._cat_container.setStyleSheet("background:transparent;")
        self._cat_lo = QHBoxLayout(self._cat_container)
        self._cat_lo.setContentsMargins(0, 0, 0, 0)
        self._cat_lo.setSpacing(8)
        self._cat_lo.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        cat_scroll.setWidget(self._cat_container)
        lo.addWidget(cat_scroll)
        lo.addSpacing(10)

        # Product grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._grid_widget = QWidget()
        self._grid_widget.setStyleSheet("background:transparent;")
        self._grid_lo = QGridLayout(self._grid_widget)
        self._grid_lo.setContentsMargins(0, 0, 4, 8)
        self._grid_lo.setSpacing(10)
        scroll.setWidget(self._grid_widget)
        lo.addWidget(scroll, stretch=1)

        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._do_search)
        self._search.textChanged.connect(lambda: self._timer.start(250))

        return lo

    def _mk_right(self):
        panel = QFrame()
        panel.setFixedWidth(290)
        panel.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:none;border-left:1px solid {BORDER};}}"
        )
        lo = QVBoxLayout(panel)
        lo.setContentsMargins(16, 16, 16, 16)
        lo.setSpacing(0)

        # Order header
        hdr = QHBoxLayout()
        self._order_hdr = _lbl("Order", 15, bold=True)
        hdr.addWidget(self._order_hdr)
        hdr.addStretch()
        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet(
            f"QPushButton{{background:none;border:none;color:{ACCENT};font-size:11px;padding:0;}}"
            "QPushButton:hover{text-decoration:underline;}"
        )
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self._clear_order)
        hdr.addWidget(clear_btn)
        lo.addLayout(hdr)
        lo.addSpacing(10)

        # Cart scroll
        cart_scroll = QScrollArea()
        cart_scroll.setWidgetResizable(True)
        cart_scroll.setStyleSheet("background:transparent;border:none;")
        self._cart_widget = QWidget()
        self._cart_widget.setStyleSheet("background:transparent;")
        self._cart_lo = QVBoxLayout(self._cart_widget)
        self._cart_lo.setContentsMargins(0, 0, 0, 0)
        self._cart_lo.setSpacing(8)
        self._cart_lo.setAlignment(Qt.AlignmentFlag.AlignTop)
        cart_scroll.setWidget(self._cart_widget)
        lo.addWidget(cart_scroll, stretch=1)

        lo.addWidget(_hline())
        lo.addSpacing(8)

        # Totals
        self._lbl_sub = _lbl(f"0.000 {CURRENCY}", 12)
        self._lbl_tax = _lbl(f"0.000 {CURRENCY}", 12)
        self._lbl_total = _lbl(f"0.000 {CURRENCY}", 14, bold=True, color=ACCENT)

        tax_val = get_tax(self.business_id)
        if tax_val is None:
            tax_val = DEFAULT_TAX_RATE
        for label_txt, val_lbl in [
            (_lbl("Subtotal", 12, color=TEXT_SEC), self._lbl_sub),
            (_lbl(f"Tax ({tax_val*100:.0f}%)", 12, color=TEXT_SEC), self._lbl_tax),
        ]:
            row = QHBoxLayout()
            row.addWidget(label_txt)
            row.addStretch()
            row.addWidget(val_lbl)
            lo.addLayout(row)
            lo.addSpacing(3)

        total_row = QHBoxLayout()
        total_row.addWidget(_lbl("Total", 14, bold=True))
        total_row.addStretch()
        total_row.addWidget(self._lbl_total)
        lo.addLayout(total_row)
        lo.addSpacing(12)

        # Action buttons
        self._btn_bill = QPushButton("🖨  Print Bill")
        self._btn_bill.setFixedHeight(40)
        self._btn_bill.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_bill.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_PRI};border:1px solid {BORDER};"
            "border-radius:10px;font-size:13px;}}"
            f"QPushButton:hover{{background:#F0F2F8;}}"
        )
        self._btn_bill.clicked.connect(self._print_bill)
        lo.addWidget(self._btn_bill)
        lo.addSpacing(6)

        self._btn_pay = QPushButton("💳  Checkout")
        self._btn_pay.setFixedHeight(48)
        self._btn_pay.setFont(QFont("Arial", 13, QFont.Weight.Medium))
        self._btn_pay.setEnabled(False)
        self._btn_pay.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pay.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:12px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
            "QPushButton:disabled{background:#CCCCCC;color:#999;}"
        )
        self._btn_pay.clicked.connect(self._checkout)
        lo.addWidget(self._btn_pay)

        return panel

    # ── Data loading ──────────────────────────────────────────────────────────

    def _load_order(self):
        self._title_lbl.setText(
            f"Table: {self.table['name']}"
            + (f"  ·  {self.table['zone']}" if self.table.get("zone") else "")
        )
        self._order_hdr.setText(f"Order — {self.table['name']}")

        # Resume or open order
        existing = orders_core.get_open_order(self.table["id"])
        if existing:
            self._order_id = existing["id"]
        else:
            self._order_id = orders_core.open_order(
                self.business_id, self.table["id"], self.cashier_id
            )
            tables_core.set_status(self.table["id"], "occupied")

        # Load products and categories
        self._all_products = product_core.get_all(self.business_id)
        self._build_categories()
        self._render_grid(self._all_products)
        self._refresh_cart()

    def _build_categories(self):
        while self._cat_lo.count():
            item = self._cat_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        all_btn = _CatBtn("All", active=True)
        all_btn.clicked.connect(lambda: self._set_cat(None, all_btn))
        self._cat_lo.addWidget(all_btn)

        # Restaurant categories
        rest_cats = {c["name"] for c in categories_core.get_all(self.business_id)}
        # Also product categories
        prod_cats = sorted({p.get("category") or "Other" for p in self._all_products})
        all_cats = sorted(rest_cats | set(prod_cats))

        for cat in all_cats:
            b = _CatBtn(cat)
            b.clicked.connect(lambda _, c=cat, btn=b: self._set_cat(c, btn))
            self._cat_lo.addWidget(b)
        self._cat_lo.addStretch()

    def _set_cat(self, cat, btn):
        self._active_cat = cat
        for i in range(self._cat_lo.count()):
            w = self._cat_lo.itemAt(i).widget()
            if isinstance(w, _CatBtn):
                w.setChecked(w is btn)
        self._do_search()

    def _do_search(self):
        q = self._search.text().strip()
        data = product_core.search(q, self.business_id) if q else list(self._all_products)
        if self._active_cat:
            data = [p for p in data if (p.get("category") or "Other") == self._active_cat]
        self._render_grid(data)

    def _render_grid(self, data):
        while self._grid_lo.count():
            item = self._grid_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        COLS = 4
        for idx, p in enumerate(data):
            self._grid_lo.addWidget(
                _ProductCard(p, self._add_product), idx // COLS, idx % COLS
            )
        rem = len(data) % COLS
        if rem:
            for i in range(COLS - rem):
                sp = QWidget()
                sp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                self._grid_lo.addWidget(sp, len(data) // COLS, rem + i)

    # ── Order actions ─────────────────────────────────────────────────────────

    def _add_product(self, product):
        orders_core.add_item(
            self._order_id,
            product["id"],
            product["name"],
            1,
            float(product["price"]),
        )
        self._refresh_cart()

    def _inc(self, item):
        orders_core.update_item_qty(
            item["id"], item["quantity"] + 1, float(item["unit_price"])
        )
        self._refresh_cart()

    def _dec(self, item):
        if item["quantity"] > 1:
            orders_core.update_item_qty(
                item["id"], item["quantity"] - 1, float(item["unit_price"])
            )
        else:
            orders_core.remove_item(item["id"])
        self._refresh_cart()

    def _remove(self, item):
        orders_core.remove_item(item["id"])
        self._refresh_cart()

    def _clear_order(self):
        items = orders_core.get_order_items(self._order_id)
        for item in items:
            orders_core.remove_item(item["id"])
        self._refresh_cart()

    def _refresh_cart(self):
        while self._cart_lo.count():
            it = self._cart_lo.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        items = orders_core.get_order_items(self._order_id)
        for idx, item in enumerate(items):
            self._cart_lo.addWidget(_CartRow(
                item,
                on_inc=lambda i=item: self._inc(i),
                on_dec=lambda i=item: self._dec(i),
                on_remove=lambda i=item: self._remove(i),
            ))
            if idx < len(items) - 1:
                self._cart_lo.addWidget(_hline())

        subtotal = round(sum(float(i["subtotal"]) for i in items), 3)
        tax_rate = get_tax(self.business_id) or DEFAULT_TAX_RATE
        tax      = round(subtotal * tax_rate, 3)
        total    = round(subtotal + tax, 3)

        self._lbl_sub.setText(f"{subtotal:.3f} {CURRENCY}")
        self._lbl_tax.setText(f"{tax:.3f} {CURRENCY}")
        self._lbl_total.setText(f"{total:.3f} {CURRENCY}")
        self._btn_pay.setEnabled(bool(items))
        self._btn_bill.setEnabled(bool(items))

    # ── Bill & checkout ───────────────────────────────────────────────────────

    def _print_bill(self):
        subtotal, items = orders_core.get_order_total(self._order_id)
        tax_rate = get_tax(self.business_id)
        if tax_rate is None:
            tax_rate = DEFAULT_TAX_RATE
        tax   = round(subtotal * tax_rate, 3)
        total = round(subtotal + tax, 3)
        try:
            print_table_bill(
                self.business_id,
                self.table,
                self._order_id,
                items,
                subtotal,
                tax,
                total,
            )
        except Exception as e:
            from ui.dialogs.styled_message import warning as styled_warning
            styled_warning(self, "Print warning", f"Could not print bill:\n{e}")

    def _checkout(self):
        subtotal, items = orders_core.get_order_total(self._order_id)
        if not items:
            return
        tax_rate = get_tax(self.business_id) or DEFAULT_TAX_RATE
        tax   = round(subtotal * tax_rate, 3)
        total = round(subtotal + tax, 3)

        dialog = PaymentDialog(total=total, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        result = dialog.result_data
        sale_data = {
            "business_id":    self.business_id,
            "cashier_id":     self.cashier_id,
            "items":          [
                {
                    "product_id": i["product_id"],
                    "name":       i["name"],
                    "quantity":   float(i["quantity"]),
                    "unit_price": float(i["unit_price"]),
                    "subtotal":   float(i["subtotal"]),
                }
                for i in items
            ],
            "total":          total,
            "tax":            tax,
            "discount":       0,
            "payment_method": result["method"],
            "cash_given":     result.get("cash_given"),
            "change_due":     result.get("change_due"),
        }
        try:
            sale_id = sales_core.create(sale_data)
            orders_core.close_order(self._order_id)
            tables_core.set_status(self.table["id"], "free", sale_id=None)

            # Print receipt
            from core.receipt import print_sale_receipt
            try:
                print_sale_receipt(self.business_id, sale_id, sale_data)
            except Exception as e:
                from ui.dialogs.styled_message import warning as styled_warning
                styled_warning(
                    self, "Print warning",
                    f"Sale saved, but receipt could not be printed:\n{e}"
                )

            from ui.dialogs.styled_message import information as styled_info
            styled_info(
                self, "Done",
                f"Sale #{sale_id} recorded for {self.table['name']}.\n"
                + (f"Change: {result.get('change_due', 0):.3f} {CURRENCY}"
                   if result["method"] == "cash" else "")
            )
            self.on_back()
        except Exception as e:
            from ui.dialogs.styled_message import critical as styled_critical
            styled_critical(self, "Error", str(e))

    def _go_back(self):
        # If order is empty, close it and free the table
        items = orders_core.get_order_items(self._order_id)
        if not items:
            orders_core.close_order(self._order_id)
            tables_core.set_status(self.table["id"], "free")
        self.on_back()
