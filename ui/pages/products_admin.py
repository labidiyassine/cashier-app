from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollArea,
    QGridLayout, QFrame, QPushButton, QLineEdit,
    QLabel, QMessageBox, QDialog, QFormLayout,
    QSpinBox, QDoubleSpinBox, QComboBox, QFileDialog,
    QSizePolicy, QTabWidget,
)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt, QTimer

from core import app_settings
from core import categories as category_core
from core import products as product_core
from core import suppliers as supplier_core
from core import sub_categories as sub_category_core
from core import images as image_core
from core import barcode as barcode_core
from config.settings import CURRENCY
from ui.pages.dashboard_common import lbl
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
        f"QLineEdit:focus,QDoubleSpinBox:focus,QSpinBox:focus,QComboBox:focus{{"
        f"border:2px solid {ACCENT};background:#FFF8F9;}}"
    )


# ── Generic name dialog ──────────────────────────────────────────────────────────

class _NameDialog(QDialog):
    def __init__(self, title, label, existing_name="", parent=None):
        super().__init__(parent)
        self.value = ""
        self.setWindowTitle(title)
        self.setFixedWidth(320)
        self.setStyleSheet(f"background:{CARD_BG};")

        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(10)

        title_lbl = QLabel(label)
        title_lbl.setStyleSheet(f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;")
        lo.addWidget(title_lbl)

        self.inp = QLineEdit(existing_name)
        self.inp.setPlaceholderText(label)
        self.inp.setStyleSheet(_field_style())
        lo.addWidget(self.inp)

        btn_row = QHBoxLayout()
        btn_cancel = _ghost_btn(app_settings.tr("Cancel", parent.business_id if parent else 0))
        btn_cancel.clicked.connect(self.reject)
        btn_save = _accent_btn(app_settings.tr("Create", parent.business_id if parent else 0))
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        lo.addLayout(btn_row)

    def _save(self):
        value = self.inp.text().strip()
        if not value:
            self.inp.setFocus()
            return
        self.value = value
        self.accept()


# ── Supplier dialog ──────────────────────────────────────────────────────────────

class _SupplierDialog(QDialog):
    def __init__(self, existing=None, parent=None):
        super().__init__(parent)
        self.existing = existing
        self.data = {}
        self.setWindowTitle(app_settings.tr("Edit Supplier" if existing else "Add Supplier", parent.business_id if parent else 0))
        self.setFixedWidth(400)
        self.setStyleSheet(f"background:{CARD_BG};")
        self._build_ui()
        if existing:
            self._populate(existing)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        header = QLabel(app_settings.tr("Edit Supplier" if self.existing else "Add Supplier", self.parent().business_id if self.parent() else 0))
        header.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        header.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        root.addWidget(header)
        root.addWidget(_hline())
        root.addLayout(self._build_form())
        root.addWidget(_hline())
        root.addLayout(self._build_buttons())

    def _build_form(self):
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        lbl_style = f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;"

        self.name_input = QLineEdit()
        self.name_input.setStyleSheet(_field_style())
        self.name_input.setPlaceholderText(app_settings.tr("Supplier name", self.parent().business_id if self.parent() else 0))

        self.telephone_input = QLineEdit()
        self.telephone_input.setStyleSheet(_field_style())
        self.telephone_input.setPlaceholderText("+212 600 000 000")

        self.address_input = QLineEdit()
        self.address_input.setStyleSheet(_field_style())
        self.address_input.setPlaceholderText("123 Street, City")

        self.email_input = QLineEdit()
        self.email_input.setStyleSheet(_field_style())
        self.email_input.setPlaceholderText("supplier@example.com")

        for label, widget in [
            (app_settings.tr("Name *", self.parent().business_id if self.parent() else 0), self.name_input),
            (app_settings.tr("Telephone", self.parent().business_id if self.parent() else 0), self.telephone_input),
            (app_settings.tr("Address", self.parent().business_id if self.parent() else 0), self.address_input),
            (app_settings.tr("Email", self.parent().business_id if self.parent() else 0), self.email_input),
        ]:
            lbl_w = QLabel(label)
            lbl_w.setStyleSheet(lbl_style)
            form.addRow(lbl_w, widget)

        return form

    def _build_buttons(self):
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_cancel = _ghost_btn(app_settings.tr("Cancel", self.parent().business_id if self.parent() else 0))
        btn_cancel.clicked.connect(self.reject)
        btn_save = _accent_btn(app_settings.tr("Save supplier", self.parent().business_id if self.parent() else 0))
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        return btn_row

    def _populate(self, s):
        self.name_input.setText(s.get("name") or "")
        self.telephone_input.setText(s.get("telephone") or "")
        self.address_input.setText(s.get("address") or "")
        self.email_input.setText(s.get.get("email") if isinstance(s.get("email"), str) else s.get("email") or "")

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            self.name_input.setFocus()
            return
        self.data = {
            "name": name,
            "telephone": self.telephone_input.text().strip() or None,
            "address": self.address_input.text().strip() or None,
            "email": self.email_input.text().strip() or None,
        }
        self.accept()


# ── Supplier row ─────────────────────────────────────────────────────────────────

class _SupplierRow(QFrame):
    def __init__(self, supplier, on_edit, on_delete):
        super().__init__()
        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
        )
        lo = QHBoxLayout(self)
        lo.setContentsMargins(14, 10, 14, 10)
        lo.setSpacing(8)

        info = QVBoxLayout()
        info.setSpacing(2)
        name = QLabel(supplier["name"])
        name.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        info.addWidget(name)

        details = []
        if supplier.get("telephone"):
            details.append(supplier["telephone"])
        if supplier.get("email"):
            details.append(supplier["email"])
        if details:
            detail_lbl = QLabel(" · ".join(details))
            detail_lbl.setStyleSheet(f"color:{TEXT_SEC};font-size:11px;background:transparent;")
            info.addWidget(detail_lbl)

        lo.addLayout(info, stretch=1)

        edit = _ghost_btn(app_settings.tr("Edit", supplier.get("business_id", 0)))
        edit.clicked.connect(on_edit)
        delete = QPushButton(app_settings.tr("Delete", supplier.get("business_id", 0)))
        delete.setCursor(Qt.CursorShape.PointingHandCursor)
        delete.setFixedHeight(34)
        delete.setStyleSheet(
            "QPushButton{background:#FFF0F2;color:#D03550;border:1px solid #FFDDE2;"
            "border-radius:8px;padding:0 12px;font-size:13px;}"
            "QPushButton:hover{background:#FFE0E5;}"
        )
        delete.clicked.connect(on_delete)
        lo.addWidget(edit)
        lo.addWidget(delete)


# ── Suppliers management page ────────────────────────────────────────────────────

class SuppliersPage(QWidget):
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
        self.title_lbl = QLabel(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">Suppliers</span>'
        )
        top.addWidget(self.title_lbl)
        top.addStretch()

        self.btn_add = _accent_btn(app_settings.tr("+ Add Supplier", self.business_id))
        self.btn_add.clicked.connect(self._open_add_dialog)
        top.addWidget(self.btn_add)
        root.addLayout(top)
        root.addSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list_widget = QWidget()
        self._list_widget.setStyleSheet("background:transparent;")
        self._list_lo = QVBoxLayout(self._list_widget)
        self._list_lo.setContentsMargins(0, 0, 0, 0)
        self._list_lo.setSpacing(8)
        scroll.setWidget(self._list_widget)
        root.addWidget(scroll, stretch=1)

    def _render_list(self, suppliers):
        while self._list_lo.count():
            item = self._list_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not suppliers:
            empty = QLabel(app_settings.tr("No suppliers yet. Add your first supplier.", self.business_id))
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;background:transparent;")
            self._list_lo.addWidget(empty)
            return

        for supplier in suppliers:
            supplier["business_id"] = self.business_id
            self._list_lo.addWidget(
                _SupplierRow(
                    supplier,
                    on_edit=lambda _, s=supplier: self._open_edit_dialog(s),
                    on_delete=lambda _, s=supplier: self._delete(s),
                )
            )

    def refresh(self):
        suppliers = supplier_core.get_all(self.business_id)
        self._render_list(suppliers)

    def refresh_translations(self):
        self.title_lbl.setText(f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">{app_settings.tr("Suppliers", self.business_id)}</span>')
        self.btn_add.setText(app_settings.tr("+ Add Supplier", self.business_id))
        self.refresh()

    def _open_add_dialog(self):
        dlg = _SupplierDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                supplier_core.create(self.business_id, **dlg.data)
                self.refresh()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _open_edit_dialog(self, supplier):
        dlg = _SupplierDialog(existing=supplier, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                supplier_core.update(supplier["id"], **dlg.data)
                self.refresh()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _delete(self, supplier):
        from ui.dialogs.styled_message import question as styled_question
        if styled_question(self, app_settings.tr("Delete", self.business_id), f"{app_settings.tr('Delete', self.business_id)} '{supplier['name']}'?"):
            try:
                supplier_core.delete(supplier["id"])
                self.refresh()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))


# ── Category dialog ──────────────────────────────────────────────────────────────

class _CategoryDialog(QDialog):
    def __init__(self, existing_name="", parent=None):
        super().__init__(parent)
        self.value = ""
        self.category_id = None
        self.setWindowTitle(app_settings.tr("Add Category", parent.business_id if parent else 0))
        self.setFixedWidth(320)
        self.setStyleSheet(f"background:{CARD_BG};")

        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(10)

        title = QLabel(app_settings.tr("Category name", parent.business_id if parent else 0))
        title.setStyleSheet(f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;")
        lo.addWidget(title)

        self.inp = QLineEdit(existing_name)
        self.inp.setPlaceholderText(app_settings.tr("Category name", parent.business_id if parent else 0))
        self.inp.setStyleSheet(_field_style())
        lo.addWidget(self.inp)

        btn_row = QHBoxLayout()
        btn_cancel = _ghost_btn(app_settings.tr("Cancel", parent.business_id if parent else 0))
        btn_cancel.clicked.connect(self.reject)
        btn_save = _accent_btn(app_settings.tr("Create Category", parent.business_id if parent else 0))
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        lo.addLayout(btn_row)

    def _save(self):
        value = self.inp.text().strip()
        if not value:
            self.inp.setFocus()
            return
        self.value = value
        self.accept()


class _CategoryRow(QFrame):
    def __init__(self, category, on_edit, on_delete):
        super().__init__()
        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
        )
        lo = QHBoxLayout(self)
        lo.setContentsMargins(14, 10, 14, 10)
        lo.setSpacing(8)

        name = QLabel(category["name"])
        name.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        lo.addWidget(name, stretch=1)

        edit = _ghost_btn(app_settings.tr("Edit", category.get("business_id", 0)))
        edit.clicked.connect(on_edit)
        delete = QPushButton(app_settings.tr("Delete", category.get("business_id", 0)))
        delete.setCursor(Qt.CursorShape.PointingHandCursor)
        delete.setFixedHeight(34)
        delete.setStyleSheet(
            "QPushButton{background:#FFF0F2;color:#D03550;border:1px solid #FFDDE2;"
            "border-radius:8px;padding:0 12px;font-size:13px;}"
            "QPushButton:hover{background:#FFE0E5;}"
        )
        delete.clicked.connect(on_delete)
        lo.addWidget(edit)
        lo.addWidget(delete)


# ── Sub-category dialog ──────────────────────────────────────────────────────────

class _SubCategoryDialog(QDialog):
    def __init__(self, business_id, selected_category_id=None, existing_name="", parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self.value = ""
        self.selected_category_id = selected_category_id
        self.setWindowTitle(app_settings.tr("Add Sub Category", business_id))
        self.setFixedWidth(360)
        self.setStyleSheet(f"background:{CARD_BG};")

        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(10)

        cat_lbl = QLabel(app_settings.tr("Category", business_id))
        cat_lbl.setStyleSheet(f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;")
        lo.addWidget(cat_lbl)

        self.cat_combo = QComboBox()
        self.cat_combo.setStyleSheet(_field_style())
        for cat in category_core.get_all(business_id):
            self.cat_combo.addItem(cat["name"], cat["id"])
        if selected_category_id:
            idx = self.cat_combo.findData(selected_category_id)
            if idx >= 0:
                self.cat_combo.setCurrentIndex(idx)
        lo.addWidget(self.cat_combo)

        name_lbl = QLabel(app_settings.tr("Sub Category name", business_id))
        name_lbl.setStyleSheet(f"color:{TEXT_PRI};font-size:13px;font-weight:500;background:transparent;")
        lo.addWidget(name_lbl)

        self.inp = QLineEdit(existing_name)
        self.inp.setPlaceholderText(app_settings.tr("Sub Category name", business_id))
        self.inp.setStyleSheet(_field_style())
        lo.addWidget(self.inp)

        btn_row = QHBoxLayout()
        btn_cancel = _ghost_btn(app_settings.tr("Cancel", business_id))
        btn_cancel.clicked.connect(self.reject)
        btn_save = _accent_btn(app_settings.tr("Create", business_id))
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        lo.addLayout(btn_row)

    def _save(self):
        value = self.inp.text().strip()
        if not value:
            self.inp.setFocus()
            return
        self.value = value
        self.selected_category_id = self.cat_combo.currentData()
        self.accept()


class _SubCategoryRow(QFrame):
    def __init__(self, sub_category, on_edit, on_delete):
        super().__init__()
        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
        )
        lo = QHBoxLayout(self)
        lo.setContentsMargins(14, 10, 14, 10)
        lo.setSpacing(8)

        info = QVBoxLayout()
        info.setSpacing(2)
        name = QLabel(sub_category["name"])
        name.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        info.addWidget(name)

        cat_lbl = QLabel(sub_category.get("category_name") or "")
        cat_lbl.setStyleSheet(f"color:{TEXT_SEC};font-size:11px;background:transparent;")
        info.addWidget(cat_lbl)

        lo.addLayout(info, stretch=1)

        edit = _ghost_btn(app_settings.tr("Edit", sub_category.get("business_id", 0)))
        edit.clicked.connect(on_edit)
        delete = QPushButton(app_settings.tr("Delete", sub_category.get("business_id", 0)))
        delete.setCursor(Qt.CursorShape.PointingHandCursor)
        delete.setFixedHeight(34)
        delete.setStyleSheet(
            "QPushButton{background:#FFF0F2;color:#D03550;border:1px solid #FFDDE2;"
            "border-radius:8px;padding:0 12px;font-size:13px;}"
            "QPushButton:hover{background:#FFE0E5;}"
        )
        delete.clicked.connect(on_delete)
        lo.addWidget(edit)
        lo.addWidget(delete)


# ── Product card ─────────────────────────────────────────────────────────────────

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

        category = product.get("category") or ""
        if category:
            cat_lbl = _lbl(category, 10, color=ACCENT)
            cat_lbl.setStyleSheet(
                f"color:{ACCENT};background:#FFF0F2;border:1px solid #FFDDE2;"
                "border-radius:999px;padding:2px 8px;"
            )
            lo.addWidget(cat_lbl)

        if product.get("sub_category"):
            sub_lbl = _lbl(product["sub_category"], 10, color=TEXT_SEC)
            sub_lbl.setStyleSheet(
                f"color:{TEXT_SEC};background:#F4F6FB;border:1px solid {BORDER};"
                "border-radius:999px;padding:2px 8px;"
            )
            lo.addWidget(sub_lbl)

        if product.get("supplier_name_resolved"):
            sup_lbl = _lbl(f"🏢 {product['supplier_name_resolved']}", 10, color=TEXT_SEC)
            lo.addWidget(sup_lbl)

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
        self.search_box.setFixedSize(200, 36)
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
        root.addSpacing(16)

        # Filter row
        filter_row = QHBoxLayout()
        filter_row.setSpacing(8)

        self.filter_supplier = QComboBox()
        self.filter_supplier.setStyleSheet(_field_style())
        self.filter_supplier.setMinimumWidth(140)
        self.filter_supplier.addItem(app_settings.tr("All suppliers", self.business_id), None)
        for sup in supplier_core.get_all(self.business_id):
            self.filter_supplier.addItem(sup["name"], sup["id"])
        self.filter_supplier.currentIndexChanged.connect(self._do_search)

        self.filter_category = QComboBox()
        self.filter_category.setStyleSheet(_field_style())
        self.filter_category.setMinimumWidth(120)
        self.filter_category.addItem(app_settings.tr("All categories", self.business_id), None)
        for cat in category_core.get_all(self.business_id):
            self.filter_category.addItem(cat["name"], cat["id"])
        self.filter_category.currentIndexChanged.connect(self._do_search)

        self.filter_min_price = QDoubleSpinBox()
        self.filter_min_price.setRange(0, 999999)
        self.filter_min_price.setDecimals(3)
        self.filter_min_price.setPrefix(f"{app_settings.tr('Min', self.business_id)}: ")
        self.filter_min_price.setStyleSheet(_field_style())
        self.filter_min_price.valueChanged.connect(self._do_search)

        self.filter_max_price = QDoubleSpinBox()
        self.filter_max_price.setRange(0, 999999)
        self.filter_max_price.setDecimals(3)
        self.filter_max_price.setPrefix(f"{app_settings.tr('Max', self.business_id)}: ")
        self.filter_max_price.setStyleSheet(_field_style())
        self.filter_max_price.valueChanged.connect(self._do_search)

        self.filter_min_stock = QSpinBox()
        self.filter_min_stock.setRange(0, 999999)
        self.filter_min_stock.setPrefix(f"{app_settings.tr('Min stock', self.business_id)}: ")
        self.filter_min_stock.setStyleSheet(_field_style())
        self.filter_min_stock.valueChanged.connect(self._do_search)

        self.filter_max_stock = QSpinBox()
        self.filter_max_stock.setRange(0, 999999)
        self.filter_max_stock.setPrefix(f"{app_settings.tr('Max stock', self.business_id)}: ")
        self.filter_max_stock.setStyleSheet(_field_style())
        self.filter_max_stock.valueChanged.connect(self._do_search)

        filter_row.addWidget(self.filter_supplier)
        filter_row.addWidget(self.filter_category)
        filter_row.addWidget(self.filter_min_price)
        filter_row.addWidget(self.filter_max_price)
        filter_row.addWidget(self.filter_min_stock)
        filter_row.addWidget(self.filter_max_stock)
        filter_row.addStretch()

        root.addLayout(filter_row)
        root.addSpacing(16)

        # Tabs for Categories / Sub-Categories
        self._tabs = QTabWidget()
        self._tabs.setStyleSheet(
            f"QTabWidget::pane{{border:none;background:{PAGE_BG};}}"
            f"QTabBar::tab{{background:{CARD_BG};color:{TEXT_SEC};padding:8px 16px;border:1px solid {BORDER};border-radius:8px;margin-right:4px;font-size:13px;}}"
            f"QTabBar::tab:selected{{background:{ACCENT};color:white;border:none;}}"
        )

        # Categories tab
        cat_widget = QWidget()
        cat_lo = QVBoxLayout(cat_widget)
        cat_lo.setContentsMargins(0, 12, 0, 0)
        cat_lo.setSpacing(12)

        cat_top = QHBoxLayout()
        self.categories_lbl = lbl(app_settings.tr("Categories", self.business_id), 14, True)
        cat_top.addWidget(self.categories_lbl)
        cat_top.addStretch()
        self.btn_add_category = _ghost_btn(app_settings.tr("Add Category", self.business_id))
        self.btn_add_category.clicked.connect(self._open_add_category_dialog)
        cat_top.addWidget(self.btn_add_category)
        cat_lo.addLayout(cat_top)

        self._cat_scroll = QScrollArea()
        self._cat_scroll.setWidgetResizable(True)
        self._cat_scroll.setFixedHeight(112)
        self._cat_scroll.setStyleSheet("background:transparent;border:none;")
        self._cat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._cat_widget = QWidget()
        self._cat_widget.setStyleSheet("background:transparent;")
        self._cat_lo = QVBoxLayout(self._cat_widget)
        self._cat_lo.setContentsMargins(0, 0, 0, 0)
        self._cat_lo.setSpacing(8)
        self._cat_scroll.setWidget(self._cat_widget)
        cat_lo.addWidget(self._cat_scroll)
        cat_lo.addStretch()

        # Sub-categories tab
        sub_cat_widget = QWidget()
        sub_cat_lo = QVBoxLayout(sub_cat_widget)
        sub_cat_lo.setContentsMargins(0, 12, 0, 0)
        sub_cat_lo.setSpacing(12)

        sub_cat_top = QHBoxLayout()
        self.sub_categories_lbl = lbl(app_settings.tr("Sub Categories", self.business_id), 14, True)
        sub_cat_top.addWidget(self.sub_categories_lbl)
        sub_cat_top.addStretch()
        self.btn_add_sub_category = _ghost_btn(app_settings.tr("Add Sub Category", self.business_id))
        self.btn_add_sub_category.clicked.connect(self._open_add_sub_category_dialog)
        sub_cat_top.addWidget(self.btn_add_sub_category)
        sub_cat_lo.addLayout(sub_cat_top)

        self._sub_cat_scroll = QScrollArea()
        self._sub_cat_scroll.setWidgetResizable(True)
        self._sub_cat_scroll.setFixedHeight(112)
        self._sub_cat_scroll.setStyleSheet("background:transparent;border:none;")
        self._sub_cat_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._sub_cat_widget = QWidget()
        self._sub_cat_widget.setStyleSheet("background:transparent;")
        self._sub_cat_lo = QVBoxLayout(self._sub_cat_widget)
        self._sub_cat_lo.setContentsMargins(0, 0, 0, 0)
        self._sub_cat_lo.setSpacing(8)
        self._sub_cat_scroll.setWidget(self._sub_cat_widget)
        sub_cat_lo.addWidget(self._sub_cat_scroll)
        sub_cat_lo.addStretch()

        self._tabs.addTab(cat_widget, app_settings.tr("Categories", self.business_id))
        self._tabs.addTab(sub_cat_widget, app_settings.tr("Sub Categories", self.business_id))

        root.addWidget(self._tabs)
        root.addSpacing(12)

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
        self._refresh_categories()
        self._refresh_sub_categories()
        self._refresh_filters()
        self._rebuild_stats()
        self._render_grid(self._data)

    def _refresh_filters(self):
        # Refresh supplier filter
        current_sup = self.filter_supplier.currentData()
        self.filter_supplier.blockSignals(True)
        self.filter_supplier.clear()
        self.filter_supplier.addItem(app_settings.tr("All suppliers", self.business_id), None)
        for sup in supplier_core.get_all(self.business_id):
            self.filter_supplier.addItem(sup["name"], sup["id"])
        idx = self.filter_supplier.findData(current_sup)
        if idx >= 0:
            self.filter_supplier.setCurrentIndex(idx)
        self.filter_supplier.blockSignals(False)

        # Refresh category filter
        current_cat = self.filter_category.currentData()
        self.filter_category.blockSignals(True)
        self.filter_category.clear()
        self.filter_category.addItem(app_settings.tr("All categories", self.business_id), None)
        for cat in category_core.get_all(self.business_id):
            self.filter_category.addItem(cat["name"], cat["id"])
        idx = self.filter_category.findData(current_cat)
        if idx >= 0:
            self.filter_category.setCurrentIndex(idx)
        self.filter_category.blockSignals(False)

    def _refresh_categories(self):
        while self._cat_lo.count():
            item = self._cat_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        categories = category_core.get_all(self.business_id)
        if not categories:
            empty = QLabel(app_settings.tr("No category", self.business_id))
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;background:transparent;")
            self._cat_lo.addWidget(empty)
            return

        for category in categories:
            category["business_id"] = self.business_id
            self._cat_lo.addWidget(
                _CategoryRow(
                    category,
                    on_edit=lambda _, c=category: self._open_edit_category_dialog(c),
                    on_delete=lambda _, c=category: self._delete_category(c),
                )
            )

    def _refresh_sub_categories(self):
        while self._sub_cat_lo.count():
            item = self._sub_cat_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        sub_categories = sub_category_core.get_all(self.business_id)
        if not sub_categories:
            empty = QLabel(app_settings.tr("No sub category", self.business_id))
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;background:transparent;")
            self._sub_cat_lo.addWidget(empty)
            return

        # Get category names for display
        categories = {c["id"]: c["name"] for c in category_core.get_all(self.business_id)}

        for sub_cat in sub_categories:
            sub_cat["business_id"] = self.business_id
            sub_cat["category_name"] = categories.get(sub_cat["category_id"], "")
            self._sub_cat_lo.addWidget(
                _SubCategoryRow(
                    sub_cat,
                    on_edit=lambda _, sc=sub_cat: self._open_edit_sub_category_dialog(sc),
                    on_delete=lambda _, sc=sub_cat: self._delete_sub_category(sc),
                )
            )

    def _open_add_category_dialog(self):
        dlg = _CategoryDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                category_core.create(self.business_id, dlg.value)
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _open_edit_category_dialog(self, category):
        dlg = _CategoryDialog(existing_name=category["name"], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                category_core.update(category["id"], dlg.value)
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _delete_category(self, category):
        from ui.dialogs.styled_message import question as styled_question
        if styled_question(
            self,
            app_settings.tr("Delete", self.business_id),
            f"{app_settings.tr('Delete', self.business_id)} '{category['name']}'? Products in this category will become uncategorized."
        ):
            try:
                category_core.delete(category["id"])
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _open_add_sub_category_dialog(self):
        dlg = _SubCategoryDialog(self.business_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                sub_category_core.create(self.business_id, dlg.selected_category_id, dlg.value)
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _open_edit_sub_category_dialog(self, sub_cat):
        dlg = _SubCategoryDialog(self.business_id, sub_cat["category_id"], existing_name=sub_cat["name"], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                sub_category_core.update(sub_cat["id"], name=dlg.value, category_id=dlg.selected_category_id)
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _delete_sub_category(self, sub_cat):
        from ui.dialogs.styled_message import question as styled_question
        if styled_question(
            self,
            app_settings.tr("Delete", self.business_id),
            f"{app_settings.tr('Delete', self.business_id)} '{sub_cat['name']}'?"
        ):
            try:
                sub_category_core.delete(sub_cat["id"])
                self.refresh()
                self._refresh_live_pages()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, app_settings.tr("Error", self.business_id), str(e))

    def _refresh_live_pages(self):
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

    def refresh_translations(self):
        parts = app_settings.tr("Product Management", self.business_id).split(" ", 1)
        self.title_lbl.setText(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">{parts[0]} </span>'
            f'<span style="color:{ACCENT};font-size:19px;font-weight:500;">'
            f'{parts[1] if len(parts) > 1 else ""}</span>'
        )
        self.categories_lbl.setText(app_settings.tr("Categories", self.business_id))
        self.sub_categories_lbl.setText(app_settings.tr("Sub Categories", self.business_id))
        self.btn_add_category.setText(app_settings.tr("Add Category", self.business_id))
        self.btn_add_sub_category.setText(app_settings.tr("Add Sub Category", self.business_id))
        self.search_box.setPlaceholderText(app_settings.tr("Search products…", self.business_id))
        self.btn_add.setText(app_settings.tr("+ Add Product", self.business_id))
        self._tabs.setTabText(0, app_settings.tr("Categories", self.business_id))
        self._tabs.setTabText(1, app_settings.tr("Sub Categories", self.business_id))
        self.filter_supplier.setItemText(0, app_settings.tr("All suppliers", self.business_id))
        self.filter_category.setItemText(0, app_settings.tr("All categories", self.business_id))
        self.refresh()

    def _do_search(self):
        q = self.search_box.text().strip()

        supplier_id = self.filter_supplier.currentData()
        category_id = self.filter_category.currentData()
        min_price = self.filter_min_price.value() if self.filter_min_price.value() > 0 else None
        max_price = self.filter_max_price.value() if self.filter_max_price.value() > 0 else None
        min_stock = self.filter_min_stock.value() if self.filter_min_stock.value() > 0 else None
        max_stock = self.filter_max_stock.value() if self.filter_max_stock.value() > 0 else None

        if q:
            results = product_core.search(
                q, self.business_id,
                category_id=category_id,
                supplier_id=supplier_id,
                min_price=min_price,
                max_price=max_price,
                min_stock=min_stock,
                max_stock=max_stock,
            )
        else:
            # Apply filters without search
            if any([supplier_id, category_id, min_price, max_price, min_stock, max_stock]):
                results = product_core.search(
                    "", self.business_id,
                    category_id=category_id,
                    supplier_id=supplier_id,
                    min_price=min_price,
                    max_price=max_price,
                    min_stock=min_stock,
                    max_stock=max_stock,
                )
            else:
                results = product_core.get_all(self.business_id)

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
        self.setFixedWidth(480)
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
        barcode_row = QHBoxLayout()
        barcode_row.setSpacing(8)
        self.barcode_input = QLineEdit()
        self.barcode_input.setStyleSheet(_field_style())
        self.barcode_input.setPlaceholderText("Scan or type barcode…")
        self.barcode_input.returnPressed.connect(self._on_barcode_scanned)
        btn_scan = _ghost_btn("📷")
        btn_scan.setToolTip("Scan barcode with camera")
        btn_scan.setFixedSize(38, 38)
        btn_scan.clicked.connect(self._open_camera_scanner)
        btn_gen = _ghost_btn(app_settings.tr("Generate", self.business_id))
        btn_gen.clicked.connect(self._generate_barcode)
        barcode_row.addWidget(self.barcode_input, stretch=1)
        barcode_row.addWidget(btn_scan)
        barcode_row.addWidget(btn_gen)

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 999999)
        self.price_input.setDecimals(3)
        self.price_input.setStyleSheet(_field_style())

        self.purchase_price_input = QDoubleSpinBox()
        self.purchase_price_input.setRange(0, 999999)
        self.purchase_price_input.setDecimals(3)
        self.purchase_price_input.setStyleSheet(_field_style())

        self.supplier_input = QComboBox()
        self.supplier_input.setStyleSheet(_field_style())
        self.supplier_input.addItem(app_settings.tr("Select Supplier", self.business_id), None)
        self._reload_suppliers()
        self.supplier_input.setEditable(False)
        self.supplier_input.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)

        self.stock_input = QSpinBox()
        self.stock_input.setRange(0, 999999)
        self.stock_input.setStyleSheet(_field_style())

        self.initial_stock_input = QSpinBox()
        self.initial_stock_input.setRange(0, 999999)
        self.initial_stock_input.setStyleSheet(_field_style())

        self.unit_input = QComboBox()
        self.unit_input.addItems(["pcs", "kg", "L", "box", "m"])
        self.unit_input.setStyleSheet(_field_style())

        category_row = QHBoxLayout()
        category_row.setSpacing(8)
        self.category_input = QComboBox()
        self.category_input.setEditable(True)
        self.category_input.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.category_input.setStyleSheet(_field_style())
        if self.category_input.lineEdit():
            self.category_input.lineEdit().setPlaceholderText(app_settings.tr("Select Category", self.business_id))
        self._reload_categories()
        self.btn_add_category = _ghost_btn(app_settings.tr("Add Category", self.business_id))
        self.btn_add_category.clicked.connect(self._create_category)
        category_row.addWidget(self.category_input, stretch=1)
        category_row.addWidget(self.btn_add_category)

        # Sub-category row (dependent on category)
        sub_category_row = QHBoxLayout()
        sub_category_row.setSpacing(8)
        self.sub_category_input = QComboBox()
        self.sub_category_input.setEditable(True)
        self.sub_category_input.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.sub_category_input.setStyleSheet(_field_style())
        if self.sub_category_input.lineEdit():
            self.sub_category_input.lineEdit().setPlaceholderText(app_settings.tr("Select Sub Category", self.business_id))
        self._reload_sub_categories()
        self.btn_add_sub_category = _ghost_btn(app_settings.tr("Add", self.business_id))
        self.btn_add_sub_category.clicked.connect(self._create_sub_category)
        sub_category_row.addWidget(self.sub_category_input, stretch=1)
        sub_category_row.addWidget(self.btn_add_sub_category)

        # Update sub-categories when category changes
        self.category_input.currentTextChanged.connect(self._on_category_changed)

        for label, widget in [
            (app_settings.tr("Name *",   self.business_id), self.name_input),
            (app_settings.tr("Barcode",  self.business_id), barcode_row),
            (f"{app_settings.tr('Price', self.business_id)} ({CURRENCY})", self.price_input),
            (f"{app_settings.tr('Purchase Price', self.business_id)} ({CURRENCY})", self.purchase_price_input),
            (app_settings.tr("Supplier", self.business_id), self.supplier_input),
            (app_settings.tr("Stock",    self.business_id), self.stock_input),
            (app_settings.tr("Initial Stock", self.business_id), self.initial_stock_input),
            (app_settings.tr("Unit",     self.business_id), self.unit_input),
            (app_settings.tr("Category", self.business_id), category_row),
            (app_settings.tr("Sub Category", self.business_id), sub_category_row),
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
        self.purchase_price_input.setValue(float(p.get("purchase_price") or 0.0))
        # Set supplier
        if p.get("supplier_id"):
            idx = self.supplier_input.findData(p["supplier_id"])
            if idx >= 0:
                self.supplier_input.setCurrentIndex(idx)
        self.stock_input.setValue(int(p["stock"]))
        self.initial_stock_input.setValue(int(p.get("initial_stock", 0)))
        idx = self.unit_input.findText(p.get("unit", "pcs"))
        if idx >= 0:
            self.unit_input.setCurrentIndex(idx)
        self.category_input.setCurrentText(p.get("category") or "")
        # Set sub-category
        if p.get("sub_category_id"):
            self._reload_sub_categories(p.get("category"))  # reload based on current category
            idx = self.sub_category_input.findData(p["sub_category_id"])
            if idx >= 0:
                self.sub_category_input.setCurrentIndex(idx)
        self._on_category_changed()

    def _reload_categories(self, selected_name=""):
        current_name = selected_name or self.category_input.currentText().strip()
        self.category_input.blockSignals(True)
        self.category_input.clear()
        for cat in category_core.get_all(self.business_id):
            self.category_input.addItem(cat["name"])
        self.category_input.setCurrentText(current_name)
        self.category_input.blockSignals(False)

    def _reload_suppliers(self):
        self.supplier_input.blockSignals(True)
        self.supplier_input.clear()
        self.supplier_input.addItem(app_settings.tr("Select Supplier", self.business_id), None)
        for sup in supplier_core.get_all(self.business_id):
            self.supplier_input.addItem(sup["name"], sup["id"])
        self.supplier_input.blockSignals(False)

    def _reload_sub_categories(self, category_name=""):
        self.sub_category_input.blockSignals(True)
        self.sub_category_input.clear()

        if category_name:
            # Get category_id
            cat = category_core.get_by_name(self.business_id, category_name)
            if cat:
                sub_cats = sub_category_core.get_by_category(self.business_id, cat["id"])
                for sc in sub_cats:
                    self.sub_category_input.addItem(sc["name"], sc["id"])

        self.sub_category_input.blockSignals(False)

    def _on_category_changed(self):
        """Reload sub-categories when category changes."""
        cat_name = self.category_input.currentText().strip()
        self._reload_sub_categories(cat_name)

    def _create_category(self):
        dlg = _CategoryDialog(existing_name=self.category_input.currentText().strip(), parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            created = category_core.create(self.business_id, dlg.value)
            if created:
                self._reload_categories(created["name"])
                self.category_input.setCurrentText(created["name"])
                self._on_category_changed()

    def _create_sub_category(self):
        current_cat = self.category_input.currentText().strip()
        cat = None
        if current_cat:
            cat = category_core.get_or_create(self.business_id, current_cat)
        dlg = _SubCategoryDialog(self.business_id, cat["id"] if cat else None,
                                 existing_name=self.sub_category_input.currentText().strip(), parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            created = sub_category_core.create(self.business_id, dlg.selected_category_id, dlg.value)
            if created:
                self._reload_sub_categories(self.category_input.currentText().strip())
                idx = self.sub_category_input.findData(created["id"])
                if idx >= 0:
                    self.sub_category_input.setCurrentIndex(idx)

    # ── Barcode scanner support ────────────────────────────────────────────────

    def _open_camera_scanner(self):
        """Open the camera-based barcode scanner dialog."""
        from ui.dialogs.barcode_scanner import BarcodeScannerDialog
        dlg = BarcodeScannerDialog(parent=self, business_id=self.business_id)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            barcode = dlg.get_barcode()
            if barcode:
                self.barcode_input.setText(barcode)
                if not self.name_input.text().strip():
                    self.name_input.setFocus()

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

        # Get category id
        category_name = self.category_input.currentText().strip()
        category = category_core.get_or_create(self.business_id, category_name) if category_name else None
        category_id = category["id"] if category else None

        # Get sub-category id
        sub_category_name = self.sub_category_input.currentText().strip()
        sub_category_id = None
        if sub_category_name and category_id:
            sub_cat = sub_category_core.get_or_create(self.business_id, category_id, sub_category_name)
            sub_category_id = sub_cat["id"] if sub_cat else None

        # Get supplier id
        supplier_id = self.supplier_input.currentData()
        supplier_name = None
        if supplier_id:
            sup = supplier_core.get_by_id(supplier_id)
            supplier_name = sup["name"] if sup else None

        self.data = {
            "business_id": self.business_id,
            "name":        name,
            "barcode":     self.barcode_input.text().strip() or None,
            "price":       self.price_input.value(),
            "purchase_price": self.purchase_price_input.value(),
            "supplier_name": supplier_name,
            "supplier_id": supplier_id,
            "stock":       self.stock_input.value(),
            "initial_stock": self.initial_stock_input.value(),
            "unit":        self.unit_input.currentText(),
            "category":    category_name or None,
            "category_id": category_id,
            "sub_category": sub_category_name or None,
            "sub_category_id": sub_category_id,
            "image_path":  image_path,
        }
        self.accept()
