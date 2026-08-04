from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QGridLayout, QFrame, QPushButton, QLineEdit,
    QLabel, QMessageBox, QDialog, QFormLayout,
    QSpinBox, QDoubleSpinBox, QComboBox, QFileDialog,
    QSizePolicy,
)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, QTimer

from core import app_settings
from core import products as product_core
from core import images as image_core
from core import barcode as barcode_core
from config.settings import CURRENCY
from ui.utils import product_pixmap

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"
THUMB_BG = "#F0F2F8"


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


def _accent_btn(text, danger=False):
    color = "#D03550" if danger else ACCENT
    hover = "#B02840" if danger else "#D03550"
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFixedHeight(34)
    btn.setStyleSheet(
        f"QPushButton{{background:{color};color:white;border:none;"
        f"border-radius:8px;padding:0 16px;font-size:13px;}}"
        f"QPushButton:hover{{background:{hover};}}"
    )
    return btn


def _ghost_btn(text):
    btn = QPushButton(text)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setFixedHeight(34)
    btn.setStyleSheet(
        f"QPushButton{{background:transparent;color:{TEXT_SEC};"
        f"border:1px solid {BORDER};border-radius:8px;"
        "padding:0 16px;font-size:13px;}}"
        f"QPushButton:hover{{border-color:#C0C4D0;color:{TEXT_PRI};}}"
    )
    return btn


def _field_style():
    return (
        f"QLineEdit,QDoubleSpinBox,QSpinBox,QComboBox{{"
        f"background:{CARD_BG};border:1px solid {BORDER};"
        f"border-radius:8px;padding:0 10px;font-size:13px;"
        f"color:{TEXT_PRI};height:38px;}}"
        f"QLineEdit:focus,QDoubleSpinBox:focus,QSpinBox:focus{{"
        f"border:2px solid {ACCENT};background:#FFF8F9;}}"
    )


# ── Product card ───────────────────────────────────────────────────────────────

class _AdminCard(QFrame):
    def __init__(self, product, business_id, on_edit, on_delete):
        super().__init__()
        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:14px;}}"
        )
        lo = QVBoxLayout(self)
        lo.setContentsMargins(12, 12, 12, 12)
        lo.setSpacing(8)

        thumb = QFrame()
        thumb.setFixedHeight(100)
        thumb.setStyleSheet(f"background:{THUMB_BG};border-radius:10px;border:none;")
        t_lo = QVBoxLayout(thumb)
        t_lo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px = product_pixmap(product.get("image_path"), size=80) if product.get("image_path") else None
        if px and not px.isNull():
            img_lbl.setPixmap(px)
        else:
            img_lbl.setText("📦")
            img_lbl.setFont(QFont("Segoe UI Emoji", 28))
        img_lbl.setStyleSheet("background:transparent;")
        t_lo.addWidget(img_lbl)
        lo.addWidget(thumb)

        name = QLabel(product["name"])
        name.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        name.setWordWrap(True)
        lo.addWidget(name)

        meta = QHBoxLayout()
        meta.addWidget(_lbl(f"{float(product['price']):.3f} {CURRENCY}", 11, color=ACCENT))
        meta.addStretch()
        stock = product.get("stock", 0)
        stock_color = "#D03550" if stock == 0 else TEXT_SEC
        meta.addWidget(_lbl(
            app_settings.tr("Out of stock", business_id) if stock == 0
            else f"{app_settings.tr('Qty:', business_id)} {stock}",
            10, color=stock_color,
        ))
        lo.addLayout(meta)

        if product.get("barcode"):
            lo.addWidget(_lbl(f"# {product['barcode']}", 10, color=TEXT_SEC))

        lo.addWidget(_hline())

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        edit = _ghost_btn(app_settings.tr("Edit", business_id))
        edit.clicked.connect(on_edit)
        delete = QPushButton(app_settings.tr("Delete", business_id))
        delete.setCursor(Qt.CursorShape.PointingHandCursor)
        delete.setFixedHeight(34)
        delete.setStyleSheet(
            "QPushButton{background:#FFF0F2;color:#D03550;border:1px solid #FFDDE2;"
            "border-radius:8px;padding:0 12px;font-size:13px;}"
            "QPushButton:hover{background:#FFE0E5;}"
        )
        delete.clicked.connect(on_delete)
        btn_row.addWidget(edit, stretch=1)
        btn_row.addWidget(delete, stretch=1)
        lo.addLayout(btn_row)


# ── Admin page ─────────────────────────────────────────────────────────────────

class ProductsAdminPage(QWidget):

    def __init__(self, business_id, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self._data = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(0)

        top = QHBoxLayout()
        self.title_lbl = QLabel(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">Product </span>'
            f'<span style="color:{ACCENT};font-size:19px;font-weight:500;">Management</span>'
        )
        top.addWidget(self.title_lbl)
        top.addStretch()

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(app_settings.tr("Search products…", self.business_id))
        self.search_box.setFixedSize(220, 36)
        self.search_box.setStyleSheet(
            f"QLineEdit{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 12px;font-size:13px;color:{TEXT_PRI};}}"
            "QLineEdit:focus{border-color:#C0C4D0;}"
        )
        top.addWidget(self.search_box)
        top.addSpacing(10)

        self.btn_add = _accent_btn(app_settings.tr("+ Add Product", self.business_id))
        self.btn_add.clicked.connect(self._open_add_dialog)
        top.addWidget(self.btn_add)

        root.addLayout(top)
        root.addSpacing(20)

        self._stats_row = QHBoxLayout()
        self._stats_row.setSpacing(12)
        root.addLayout(self._stats_row)
        root.addSpacing(20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._grid_widget = QWidget()
        self._grid_widget.setStyleSheet("background:transparent;")
        self._grid_lo = QGridLayout(self._grid_widget)
        self._grid_lo.setContentsMargins(0, 0, 0, 8)
        self._grid_lo.setSpacing(12)
        scroll.setWidget(self._grid_widget)
        root.addWidget(scroll, stretch=1)

        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._do_search)
        self.search_box.textChanged.connect(lambda: self._timer.start(280))

    def _rebuild_stats(self):
        while self._stats_row.count():
            item = self._stats_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        total     = len(self._data)
        in_stock  = sum(1 for p in self._data if p.get("stock", 0) > 0)
        out_stock = total - in_stock

        for label, value, color in [
            (app_settings.tr("Total products", self.business_id), str(total),     TEXT_PRI),
            (app_settings.tr("In stock",       self.business_id), str(in_stock),  "#1D9E75"),
            (app_settings.tr("Out of stock",   self.business_id), str(out_stock), "#D03550"),
        ]:
            card = QFrame()
            card.setStyleSheet(
                f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
            )
            clo = QVBoxLayout(card)
            clo.setContentsMargins(16, 12, 16, 12)
            clo.setSpacing(4)
            clo.addWidget(_lbl(label, 11, color=TEXT_SEC))
            val = QLabel(value)
            val.setFont(QFont("Arial", 22, QFont.Weight.Medium))
            val.setStyleSheet(f"color:{color};background:transparent;")
            clo.addWidget(val)
            self._stats_row.addWidget(card)

        self._stats_row.addStretch()

    def _render_grid(self, data):
        while self._grid_lo.count():
            item = self._grid_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        COLS = 4
        for idx, p in enumerate(data):
            card = _AdminCard(
                p, self.business_id,
                on_edit=lambda _, r=idx: self._open_edit_dialog(r),
                on_delete=lambda _, r=idx: self._delete(r),
            )
            self._grid_lo.addWidget(card, idx // COLS, idx % COLS)

        rem = len(data) % COLS
        if rem:
            for i in range(COLS - rem):
                sp = QWidget()
                sp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                self._grid_lo.addWidget(sp, len(data) // COLS, rem + i)

    def refresh(self):
        self._data = product_core.get_all(self.business_id)
        self._rebuild_stats()
        self._render_grid(self._data)

    def refresh_translations(self):
        parts = app_settings.tr("Product Management", self.business_id).split(" ", 1)
        self.title_lbl.setText(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">{parts[0]} </span>'
            f'<span style="color:{ACCENT};font-size:19px;font-weight:500;">'
            f'{parts[1] if len(parts) > 1 else ""}</span>'
        )
        self.search_box.setPlaceholderText(app_settings.tr("Search products…", self.business_id))
        self.btn_add.setText(app_settings.tr("+ Add Product", self.business_id))
        self.refresh()

    def _do_search(self):
        q = self.search_box.text().strip()
        results = product_core.search(q, self.business_id) if q else product_core.get_all(self.business_id)
        self._data = results
        self._render_grid(results)

    def _open_add_dialog(self):
        dlg = ProductDialog(business_id=self.business_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                product_core.create(dlg.data)
                self.refresh()
                # Also refresh cashier and related pages if present (live update)
                try:
                    win = self.window()
                    if hasattr(win, '_cashier_page') and win._cashier_page is not None:
                        try:
                            win._cashier_page.load_products()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_stock_page'):
                                win._cashier_page._stock_page.refresh()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_reports_page'):
                                win._cashier_page._reports_page.refresh()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_bills_page'):
                                win._cashier_page._bills_page.refresh()
                        except Exception:
                            pass
                except Exception:
                    pass
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _open_edit_dialog(self, row):
        product = self._data[row]
        dlg = ProductDialog(business_id=self.business_id, existing=product, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                product_core.update(product["id"], dlg.data)
                self.refresh()
                # Live-update cashier and related pages
                try:
                    win = self.window()
                    if hasattr(win, '_cashier_page') and win._cashier_page is not None:
                        try:
                            win._cashier_page.load_products()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_stock_page'):
                                win._cashier_page._stock_page.refresh()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_reports_page'):
                                win._cashier_page._reports_page.refresh()
                        except Exception:
                            pass
                        try:
                            if hasattr(win._cashier_page, '_bills_page'):
                                win._cashier_page._bills_page.refresh()
                        except Exception:
                            pass
                except Exception:
                    pass
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _delete(self, row):
        product = self._data[row]
        from ui.dialogs.styled_message import question as styled_question
        if styled_question(self, app_settings.tr("Delete product", self.business_id), f"{app_settings.tr('Delete product', self.business_id)} '{product['name']}'? This cannot be undone."):
            product_core.remove(product["id"])
            self.refresh()
            # Live-update cashier and related pages
            try:
                win = self.window()
                if hasattr(win, '_cashier_page') and win._cashier_page is not None:
                    try:
                        win._cashier_page.load_products()
                    except Exception:
                        pass
                    try:
                        if hasattr(win._cashier_page, '_stock_page'):
                            win._cashier_page._stock_page.refresh()
                    except Exception:
                        pass
                    try:
                        if hasattr(win._cashier_page, '_reports_page'):
                            win._cashier_page._reports_page.refresh()
                    except Exception:
                        pass
                    try:
                        if hasattr(win._cashier_page, '_bills_page'):
                            win._cashier_page._bills_page.refresh()
                    except Exception:
                        pass
            except Exception:
                pass


# ── Add / Edit dialog ──────────────────────────────────────────────────────────

class ProductDialog(QDialog):

    def __init__(self, business_id, existing=None, parent=None):
        super().__init__(parent)
        self.business_id          = business_id
        self.existing             = existing
        self.data                 = {}
        self._new_image_path      = None
        self._existing_image_path = existing.get("image_path") if existing else None

        title_key = "Edit Product" if existing else "Add Product"
        self.setWindowTitle(app_settings.tr(title_key, self.business_id))
        self.setFixedWidth(460)
        self.setStyleSheet(f"background:{CARD_BG};")
        self._build_ui()
        if existing:
            self._populate(existing)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(18)

        title_key = "Edit Product" if self.existing else "Add Product"
        header = QLabel(app_settings.tr(title_key, self.business_id))
        header.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        header.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        root.addWidget(header)

        root.addLayout(self._build_image_row())
        root.addWidget(_hline())
        root.addLayout(self._build_form())
        root.addWidget(_hline())
        root.addLayout(self._build_buttons())

    def _build_image_row(self):
        img_row = QHBoxLayout()
        img_row.setSpacing(16)

        self.image_preview = QLabel()
        self.image_preview.setFixedSize(100, 100)
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_preview.setStyleSheet(
            f"background:{THUMB_BG};border:1px dashed {BORDER};border-radius:14px;"
        )
        self._refresh_image_preview()
        img_row.addWidget(self.image_preview)

        img_info = QVBoxLayout()
        img_info.setSpacing(4)
        img_info.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        img_label = QLabel("Product image")
        img_label.setFont(QFont("Arial", 11, QFont.Weight.Medium))
        img_label.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        img_hint = QLabel("PNG, JPG, WEBP · 1:1 ratio best")
        img_hint.setFont(QFont("Arial", 10))
        img_hint.setStyleSheet(f"color:{TEXT_SEC};background:transparent;")
        img_info.addWidget(img_label)
        img_info.addWidget(img_hint)

        img_btns = QHBoxLayout()
        img_btns.setSpacing(8)
        btn_choose = _ghost_btn(app_settings.tr("Choose image…", self.business_id))
        btn_choose.clicked.connect(self._choose_image)
        btn_clear = _ghost_btn(app_settings.tr("Remove", self.business_id))
        btn_clear.clicked.connect(self._clear_image)
        img_btns.addWidget(btn_choose)
        img_btns.addWidget(btn_clear)
        img_info.addLayout(img_btns)

        img_row.addLayout(img_info, stretch=1)
        return img_row

    def _build_form(self):
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_style = f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;"

        self.name_input = QLineEdit()
        self.name_input.setStyleSheet(_field_style())
        self.name_input.setPlaceholderText("Product name")

        # Barcode field — works with keyboard input AND USB barcode scanner
        # (scanners act as HID keyboards and send the code followed by Enter)
        barcode_row = QHBoxLayout()
        barcode_row.setSpacing(8)
        self.barcode_input = QLineEdit()
        self.barcode_input.setStyleSheet(_field_style())
        self.barcode_input.setPlaceholderText("Scan or type barcode…")
        self.barcode_input.returnPressed.connect(self._on_barcode_scanned)
        btn_gen = _ghost_btn(app_settings.tr("Generate", self.business_id))
        btn_gen.clicked.connect(self._generate_barcode)
        barcode_row.addWidget(self.barcode_input, stretch=1)
        barcode_row.addWidget(btn_gen)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setDecimals(3)
        self.price_input.setStyleSheet(_field_style())

        self.stock_input = QSpinBox()
        self.stock_input.setRange(0, 999999)
        self.stock_input.setStyleSheet(_field_style())

        self.unit_input = QComboBox()
        self.unit_input.addItems(["pcs", "kg", "L", "box", "m"])
        self.unit_input.setStyleSheet(_field_style())

        self.category_input = QLineEdit()
        self.category_input.setPlaceholderText("e.g. Electronics, Clothing…")
        self.category_input.setStyleSheet(_field_style())

        for label, widget in [
            (app_settings.tr("Name *",   self.business_id), self.name_input),
            (app_settings.tr("Barcode",  self.business_id), barcode_row),
            (f"{app_settings.tr('Price', self.business_id)} ({CURRENCY})", self.price_input),
            (app_settings.tr("Stock",    self.business_id), self.stock_input),
            (app_settings.tr("Unit",     self.business_id), self.unit_input),
            (app_settings.tr("Category", self.business_id), self.category_input),
        ]:
            lbl_w = QLabel(label)
            lbl_w.setStyleSheet(lbl_style)
            form.addRow(lbl_w, widget)

        return form

    def _build_buttons(self):
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_cancel = _ghost_btn(app_settings.tr("Cancel", self.business_id))
        btn_cancel.clicked.connect(self.reject)
        btn_save = _accent_btn(app_settings.tr("Save product", self.business_id))
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        return btn_row

    def _populate(self, p):
        self.name_input.setText(p["name"])
        self.barcode_input.setText(p.get("barcode") or "")
        self.price_input.setValue(float(p["price"]))
        self.stock_input.setValue(int(p["stock"]))
        idx = self.unit_input.findText(p.get("unit", "pcs"))
        if idx >= 0:
            self.unit_input.setCurrentIndex(idx)
        self.category_input.setText(p.get("category") or "")

    # ── Barcode scanner support ────────────────────────────────────────────────

    def _on_barcode_scanned(self):
        """Called when Enter is pressed in the barcode field (scanner or keyboard)."""
        code = self.barcode_input.text().strip()
        if not code:
            return
        # Move focus to name field if it's empty, so the user can continue filling the form
        if not self.name_input.text().strip():
            self.name_input.setFocus()

    # ── Image handling ─────────────────────────────────────────────────────────

    def _refresh_image_preview(self):
        from PyQt6.QtGui import QPixmap
        if self._new_image_path:
            px = QPixmap(self._new_image_path).scaled(
                80, 80,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.image_preview.setPixmap(px)
        elif self._existing_image_path:
            px = product_pixmap(self._existing_image_path, size=80)
            self.image_preview.setPixmap(px)
        else:
            self.image_preview.setText("📦")
            self.image_preview.setFont(QFont("Segoe UI Emoji", 28))

    def _choose_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose Product Image", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self._new_image_path = path
            self._refresh_image_preview()

    def _clear_image(self):
        self._new_image_path      = None
        self._existing_image_path = None
        self.image_preview.clear()
        self.image_preview.setText("📦")
        self.image_preview.setFont(QFont("Segoe UI Emoji", 28))

    def _generate_barcode(self):
        try:
            code = barcode_core.generate_unique_barcode(product_core.barcode_exists)
            self.barcode_input.setText(code)
        except Exception as e:
            from ui.dialogs.styled_message import critical as styled_critical
            styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            self.name_input.setFocus()
            return

        image_path = self._existing_image_path
        if self._new_image_path:
            try:
                image_path = image_core.save_product_image(self._new_image_path)
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(
                    self, app_settings.tr("Error", self.business_id),
                    f"{app_settings.tr('Could not save image:', self.business_id)}\n{e}"
                )
                return

        self.data = {
            "business_id": self.business_id,
            "name":        name,
            "barcode":     self.barcode_input.text().strip() or None,
            "price":       self.price_input.value(),
            "stock":       self.stock_input.value(),
            "unit":        self.unit_input.currentText(),
            "category":    self.category_input.text().strip() or None,
            "image_path":  image_path,
        }
        self.accept()
