from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLineEdit,
    QPushButton, QLabel, QScrollArea, QGridLayout,
    QFrame, QMessageBox, QDialog, QSizePolicy, QDoubleSpinBox, QCheckBox,
    QButtonGroup, QStackedWidget, QComboBox, QFileDialog,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QKeySequence, QShortcut

from core import app_settings
from core import products as product_core
from core import sales as sales_core
from core import suppliers as supplier_core
from core import categories as category_core
from core import sub_categories as sub_category_core
from config.settings import CURRENCY, TAX_RATE as DEFAULT_TAX_RATE
from core.app_settings import get_tax
from core.db import is_sqlite
from ui.pages.reports import ReportsPage
from ui.pages.stock import StockPage
from ui.pages.bills import BillsPage
from ui.dialogs.payment import PaymentDialog
from core.images import save_logo_image, resolve_image_path
from core.receipt import print_sale_receipt
from ui.utils import product_pixmap

# ── Palette ────────────────────────────────────────────────────────────────────
ACCENT     = "#E8445A"
SIDEBAR_BG = "#1E2235"
SIDEBAR_FG = "#8A90A8"
CARD_BG    = "#FFFFFF"
PAGE_BG    = "#F4F6FB"
TEXT_PRI   = "#1A1C2A"
TEXT_SEC   = "#888CA0"
BORDER     = "#E8EAF0"
THUMB_BG   = "#F0F2F8"


# ── Helpers ────────────────────────────────────────────────────────────────────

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


class _SettingsPage(QWidget):
    def __init__(self, business_id, cashier_id, on_language_changed=None, on_restaurant_mode_changed=None, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self.cashier_id = cashier_id
        self._on_language_changed = on_language_changed
        self._on_restaurant_mode_changed = on_restaurant_mode_changed
        self._pending_logo_source = None
        self._remove_logo = False
        self._settings = app_settings.get_settings(business_id)

        self.setStyleSheet(f"background:{PAGE_BG};")
        lo = QVBoxLayout(self)
        lo.setContentsMargins(24, 20, 24, 20)
        lo.setSpacing(16)

        self.title_lbl = QLabel(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">'
            f'{app_settings.tr("Settings", self.business_id)}</span>'
        )
        lo.addWidget(self.title_lbl)
        lo.addWidget(_hline())

        cards = QHBoxLayout()
        cards.setSpacing(12)

        lang_card = QFrame()
        lang_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        lang_lo = QVBoxLayout(lang_card)
        lang_lo.setContentsMargins(16, 12, 16, 12)
        lang_lo.setSpacing(6)
        self.lang_lbl = _lbl(app_settings.tr("Language", self.business_id), 11, color=TEXT_SEC)
        lang_lo.addWidget(self.lang_lbl)
        self.lang_box = QComboBox()
        for code, label in app_settings.LANGUAGE_OPTIONS:
            self.lang_box.addItem(label, code)
        idx = self.lang_box.findData(app_settings.get_language(self.business_id))
        if idx >= 0:
            self.lang_box.setCurrentIndex(idx)
        self.lang_box.setStyleSheet(
            f"QComboBox{{background:{CARD_BG};border:1px solid {BORDER};border-radius:8px;"
            f"padding:6px 10px;font-size:13px;color:{TEXT_PRI};}}"
        )
        lang_lo.addWidget(self.lang_box)
        cards.addWidget(lang_card)

        logo_card = QFrame()
        logo_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        logo_lo = QVBoxLayout(logo_card)
        logo_lo.setContentsMargins(16, 12, 16, 12)
        logo_lo.setSpacing(6)
        self.logo_lbl = _lbl(app_settings.tr("Logo", self.business_id), 11, color=TEXT_SEC)
        logo_lo.addWidget(self.logo_lbl)
        self.logo_preview = QLabel()
        self.logo_preview.setFixedSize(120, 70)
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview.setStyleSheet(f"background:{THUMB_BG};border-radius:10px;")
        self._refresh_logo_preview()
        logo_lo.addWidget(self.logo_preview)
        logo_btns = QHBoxLayout()
        self.pick_btn = QPushButton(app_settings.tr("Select logo", self.business_id))
        self.pick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pick_btn.clicked.connect(self._pick_logo)
        self.pick_btn.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 12px;height:32px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        self.remove_btn = QPushButton(app_settings.tr("Remove logo", self.business_id))
        self.remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_btn.clicked.connect(self._remove_logo_image)
        self.remove_btn.setStyleSheet(
            f"QPushButton{{background:transparent;color:{TEXT_SEC};border:1px solid {BORDER};border-radius:8px;padding:0 12px;height:32px;}}"
        )
        logo_btns.addWidget(self.pick_btn)
        logo_btns.addWidget(self.remove_btn)
        logo_lo.addLayout(logo_btns)
        cards.addWidget(logo_card)

        company_card = QFrame()
        company_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        company_lo = QVBoxLayout(company_card)
        company_lo.setContentsMargins(16, 12, 16, 12)
        company_lo.setSpacing(6)
        self.company_lbl = _lbl(app_settings.tr("Company details", self.business_id), 11, color=TEXT_SEC)
        company_lo.addWidget(self.company_lbl)
        self.company_name_input = QLineEdit(app_settings.get_company_name(self.business_id))
        self.company_name_input.setPlaceholderText(app_settings.tr("Company name", self.business_id))
        self.company_name_input.setStyleSheet(
            f"QLineEdit{{background:{CARD_BG};border:1px solid {BORDER};border-radius:8px;"
            f"padding:6px 10px;font-size:13px;color:{TEXT_PRI};}}"
        )
        self.fiscal_id_input = QLineEdit(app_settings.get_fiscal_id(self.business_id))
        self.fiscal_id_input.setPlaceholderText(app_settings.tr("Fiscal ID", self.business_id))
        self.fiscal_id_input.setStyleSheet(
            f"QLineEdit{{background:{CARD_BG};border:1px solid {BORDER};border-radius:8px;"
            f"padding:6px 10px;font-size:13px;color:{TEXT_PRI};}}"
        )
        company_lo.addWidget(self.company_name_input)
        company_lo.addWidget(self.fiscal_id_input)
        cards.addWidget(company_card)

        # Restaurant mode card
        rest_card = QFrame()
        rest_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        rest_lo = QVBoxLayout(rest_card)
        rest_lo.setContentsMargins(16, 12, 16, 12)
        rest_lo.setSpacing(6)
        self.rest_lbl = _lbl(app_settings.tr("Restaurant Mode", self.business_id), 11, color=TEXT_SEC)
        rest_lo.addWidget(self.rest_lbl)
        self.rest_toggle = QPushButton()
        self.rest_toggle.setCheckable(True)
        self.rest_toggle.setChecked(app_settings.get_restaurant_mode(self.business_id))
        self._update_rest_toggle_style()
        self.rest_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rest_toggle.setFixedHeight(32)
        self.rest_toggle.toggled.connect(self._on_rest_toggle)
        rest_lo.addWidget(self.rest_toggle)
        cards.addWidget(rest_card)

        # Tax card
        tax_card = QFrame()
        tax_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        tax_lo = QVBoxLayout(tax_card)
        tax_lo.setContentsMargins(16, 12, 16, 12)
        tax_lo.setSpacing(6)
        self.tax_lbl = _lbl(app_settings.tr("Tax", self.business_id), 11, color=TEXT_SEC)
        tax_lo.addWidget(self.tax_lbl)
        # Enable/disable tax checkbox
        current_tax = app_settings.get_tax(self.business_id) or 0.0
        self.tax_enabled = QCheckBox(app_settings.tr("Enable Tax", self.business_id))
        self.tax_enabled.setChecked(bool(float(current_tax) > 0))
        self.tax_enabled.toggled.connect(lambda v: self.tax_input.setEnabled(v))
        tax_lo.addWidget(self.tax_enabled)
        self.tax_input = QDoubleSpinBox()
        self.tax_input.setRange(0, 100)
        self.tax_input.setDecimals(3)
        self.tax_input.setSuffix('%')
        try:
            self.tax_input.setValue(round(float(current_tax) * 100, 3))
        except Exception:
            self.tax_input.setValue(0.0)
        self.tax_input.setEnabled(self.tax_enabled.isChecked())
        self.tax_input.setStyleSheet(
            f"QDoubleSpinBox{{background:{CARD_BG};border:1px solid {BORDER};border-radius:8px; padding:6px 10px;color:{TEXT_PRI};}}"
        )
        tax_lo.addWidget(self.tax_input)
        cards.addWidget(tax_card)

        # SQLite Database card (full database backup/restore)
        sqlite_card = QFrame()
        sqlite_card.setStyleSheet(f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}")
        sqlite_lo = QVBoxLayout(sqlite_card)
        sqlite_lo.setContentsMargins(16, 12, 16, 12)
        sqlite_lo.setSpacing(6)
        self.sqlite_lbl = _lbl(app_settings.tr("Export SQLite Database", self.business_id), 11, color=TEXT_SEC)
        sqlite_lo.addWidget(self.sqlite_lbl)
        self.sqlite_warning = _lbl(app_settings.tr("This will replace ALL data for ALL businesses!", self.business_id), 10, color="#D03550")
        sqlite_lo.addWidget(self.sqlite_warning)
        sqlite_btns = QHBoxLayout()
        self.sqlite_export_btn = QPushButton(app_settings.tr("Export", self.business_id))
        self.sqlite_export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sqlite_export_btn.clicked.connect(self._export_sqlite_db)
        self.sqlite_export_btn.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;height:32px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        self.sqlite_import_btn = QPushButton(app_settings.tr("Import", self.business_id))
        self.sqlite_import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sqlite_import_btn.clicked.connect(self._import_sqlite_db)
        self.sqlite_import_btn.setStyleSheet(
            f"QPushButton{{background:transparent;color:{TEXT_SEC};border:1px solid {BORDER};border-radius:8px;padding:0 16px;height:32px;}}"
        )
        sqlite_btns.addWidget(self.sqlite_export_btn)
        sqlite_btns.addWidget(self.sqlite_import_btn)
        sqlite_lo.addLayout(sqlite_btns)
        cards.addWidget(sqlite_card)

        cards.addStretch()
        lo.addLayout(cards)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.save_btn = QPushButton(app_settings.tr("Save settings", self.business_id))
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.clicked.connect(self._save)
        self.save_btn.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;height:36px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        btn_row.addWidget(self.save_btn)
        lo.addLayout(btn_row)

        lo.addStretch()

    def _update_rest_toggle_style(self):
        if self.rest_toggle.isChecked():
            self.rest_toggle.setText("ON")
            self.rest_toggle.setStyleSheet(
                f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;font-weight:bold;}}"
            )
        else:
            self.rest_toggle.setText("OFF")
            self.rest_toggle.setStyleSheet(
                f"QPushButton{{background:transparent;color:{TEXT_SEC};border:1px solid {BORDER};border-radius:8px;}}"
            )

    def _on_rest_toggle(self, checked):
        self._update_rest_toggle_style()

    def refresh_translations(self):
        self.title_lbl.setText(
            f'<span style="color:{TEXT_PRI};font-size:19px;font-weight:500;">'
            f'{app_settings.tr("Settings", self.business_id)}</span>'
        )
        self.lang_lbl.setText(app_settings.tr("Language", self.business_id))
        self.logo_lbl.setText(app_settings.tr("Logo", self.business_id))
        self.company_lbl.setText(app_settings.tr("Company details", self.business_id))
        self.company_name_input.setPlaceholderText(app_settings.tr("Company name", self.business_id))
        self.fiscal_id_input.setPlaceholderText(app_settings.tr("Fiscal ID", self.business_id))
        self.pick_btn.setText(app_settings.tr("Select logo", self.business_id))
        self.remove_btn.setText(app_settings.tr("Remove logo", self.business_id))
        self.save_btn.setText(app_settings.tr("Save settings", self.business_id))
        self.rest_lbl.setText(app_settings.tr("Restaurant Mode", self.business_id))
        self.tax_lbl.setText(app_settings.tr("Tax", self.business_id))
        self.sqlite_lbl.setText(app_settings.tr("Export SQLite Database", self.business_id))
        self.sqlite_warning.setText(app_settings.tr("This will replace ALL data for ALL businesses!", self.business_id))
        self.sqlite_export_btn.setText(app_settings.tr("Export", self.business_id))
        self.sqlite_import_btn.setText(app_settings.tr("Import", self.business_id))
        # update tax input from settings
        try:
            current = float(app_settings.get_tax(self.business_id) or 0.0)
            self.tax_enabled.setChecked(current > 0)
            self.tax_input.setValue(round(current * 100, 3))
            self.tax_input.setEnabled(self.tax_enabled.isChecked())
        except Exception:
            self.tax_enabled.setChecked(False)
            self.tax_input.setValue(0.0)
            self.tax_input.setEnabled(False)
        # update checkbox translation
        try:
            self.tax_enabled.setText(app_settings.tr("Enable Tax", self.business_id))
        except Exception:
            pass
        self._refresh_logo_preview()

    def _refresh_logo_preview(self):
        from PyQt6.QtGui import QPixmap

        if self._pending_logo_source:
            pixmap = QPixmap(self._pending_logo_source)
        else:
            stored = None if self._remove_logo else app_settings.get_logo_path(self.business_id)
            pixmap = QPixmap(resolve_image_path(stored) or "") if stored else QPixmap()

        if pixmap.isNull():
            self.logo_preview.setText("Logo")
        else:
            self.logo_preview.setPixmap(pixmap.scaled(
                self.logo_preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))

    def _pick_logo(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            app_settings.tr("Select logo", self.business_id),
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if path:
            self._pending_logo_source = path
            self._remove_logo = False
            self._refresh_logo_preview()

    def _remove_logo_image(self):
        self._pending_logo_source = None
        self._remove_logo = True
        self._refresh_logo_preview()

    def _export_sqlite_db(self):
        if not is_sqlite():
            from ui.dialogs.styled_message import critical as styled_critical
            styled_critical(
                self,
                app_settings.tr("SQLite export failed", self.business_id),
                app_settings.tr("SQLite backup only available in SQLite mode.", self.business_id),
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            app_settings.tr("Choose export location", self.business_id),
            "",
            app_settings.tr("SQLite Database (*.db)", self.business_id),
        )
        if path:
            if not path.lower().endswith(".db"):
                path += ".db"
            try:
                app_settings.export_sqlite_db(path)
                from ui.dialogs.styled_message import information as styled_info
                styled_info(
                    self,
                    app_settings.tr("Export successful", self.business_id),
                    app_settings.tr("SQLite DB exported successfully.", self.business_id),
                )
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(
                    self,
                    app_settings.tr("SQLite export failed", self.business_id),
                    str(e),
                )

    def _import_sqlite_db(self):
        if not is_sqlite():
            from ui.dialogs.styled_message import critical as styled_critical
            styled_critical(
                self,
                app_settings.tr("SQLite import failed", self.business_id),
                app_settings.tr("SQLite backup only available in SQLite mode.", self.business_id),
            )
            return

        # Show warning before proceeding
        from ui.dialogs.styled_message import question as styled_question
        reply = styled_question(
            self,
            app_settings.tr("Import SQLite Database", self.business_id),
            app_settings.tr("This will replace ALL data for ALL businesses!", self.business_id),
        )
        if not reply:
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            app_settings.tr("Select backup file to import", self.business_id),
            "",
            app_settings.tr("SQLite Database (*.db)", self.business_id),
        )
        if path:
            try:
                app_settings.import_sqlite_db(path)
                from ui.dialogs.styled_message import information as styled_info
                styled_info(
                    self,
                    app_settings.tr("Import successful", self.business_id),
                    app_settings.tr("SQLite DB imported successfully.", self.business_id),
                )
                self.refresh_translations()
                if self._on_language_changed:
                    self._on_language_changed()
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(
                    self,
                    app_settings.tr("SQLite import failed", self.business_id),
                    str(e),
                )

    def _save(self):
        app_settings.set_company_name(self.business_id, self.company_name_input.text().strip() or None)
        app_settings.set_fiscal_id(self.business_id, self.fiscal_id_input.text().strip() or None)
        app_settings.set_language(self.business_id, self.lang_box.currentData())
        if self._remove_logo:
            app_settings.clear_logo_path(self.business_id)
        elif self._pending_logo_source:
            app_settings.set_logo_path(self.business_id, save_logo_image(self._pending_logo_source))
        new_rest = self.rest_toggle.isChecked()
        old_rest = app_settings.get_restaurant_mode(self.business_id)
        app_settings.set_restaurant_mode(self.business_id, new_rest)
        # Save tax setting (percent -> ratio) BEFORE refreshing other pages
        try:
            if hasattr(self, 'tax_enabled') and not self.tax_enabled.isChecked():
                app_settings.set_tax(self.business_id, 0.0)
            else:
                tax_percent = float(self.tax_input.value())
                app_settings.set_tax(self.business_id, tax_percent / 100.0)
        except Exception:
            pass
        self._settings = app_settings.get_settings(self.business_id)
        self.refresh_translations()
        if self._on_language_changed:
            self._on_language_changed()
        if new_rest != old_rest and self._on_restaurant_mode_changed:
            self._on_restaurant_mode_changed(new_rest)
        from ui.dialogs.styled_message import information as styled_info
        styled_info(self, app_settings.tr("Saved", self.business_id), app_settings.tr("Settings updated.", self.business_id))


# ── Sidebar button ─────────────────────────────────────────────────────────────

class _SidebarBtn(QPushButton):
    _ICONS = {
        "Home": "🏠", "Reports": "📊", "Stock": "📦",
        "Bills": "🧾", "Settings": "⚙️", "Log out": "🚪",
    }

    def __init__(self, label, active=False):
        super().__init__()
        self._label_key = label
        self.setCheckable(True)
        self.setChecked(active)
        self.setFixedSize(64, 62)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(label)

        lo = QVBoxLayout(self)
        lo.setContentsMargins(0, 6, 0, 6)
        lo.setSpacing(3)
        lo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._ico = QLabel(self._ICONS.get(label, "●"))
        self._ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._ico.setFont(QFont("Segoe UI Emoji", 16))
        self._ico.setStyleSheet("background:transparent;")

        self._txt = QLabel(label)
        self._txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._txt.setFont(QFont("Arial", 8))
        self._txt.setStyleSheet("background:transparent;")

        lo.addWidget(self._ico)
        lo.addWidget(self._txt)
        self._paint()
        self.toggled.connect(self._paint)

    def set_label_text(self, text):
        self._txt.setText(text)
        self.setToolTip(text)
        self._paint()

    def _paint(self):
        if self.isChecked():
            self.setStyleSheet(
                f"QPushButton{{background:{ACCENT};border-radius:10px;border:none;}}"
            )
            for w in (self._ico, self._txt):
                w.setStyleSheet("color:white;background:transparent;")
        else:
            self.setStyleSheet(
                "QPushButton{background:transparent;border:none;border-radius:10px;}"
                "QPushButton:hover{background:#2A304A;}"
            )
            for w in (self._ico, self._txt):
                w.setStyleSheet(f"color:{SIDEBAR_FG};background:transparent;")


# ── Category pill ──────────────────────────────────────────────────────────────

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


# ── Product card ───────────────────────────────────────────────────────────────

class _ProductCard(QFrame):
    def __init__(self, product, on_click):
        super().__init__()
        self._product = product
        self._on_click = on_click
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(168)
        self._ns = (
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:14px;}}"
        )
        self._hs = (
            f"QFrame{{background:{CARD_BG};border:1px solid {ACCENT};border-radius:14px;}}"
        )
        self.setStyleSheet(self._ns)

        lo = QVBoxLayout(self)
        lo.setContentsMargins(10, 10, 10, 10)
        lo.setSpacing(5)

        thumb = QFrame()
        thumb.setFixedHeight(88)
        thumb.setStyleSheet(f"background:{THUMB_BG};border-radius:10px;border:none;")
        t_lo = QVBoxLayout(thumb)
        t_lo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl = QLabel()
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        px = product_pixmap(product.get("image_path"), size=72) if product.get("image_path") else None
        if px and not px.isNull():
            img_lbl.setPixmap(px)
        else:
            img_lbl.setText("📦")
            img_lbl.setFont(QFont("Segoe UI Emoji", 26))
        img_lbl.setStyleSheet("background:transparent;")
        t_lo.addWidget(img_lbl)
        lo.addWidget(thumb)

        stock = product.get("stock", 0)
        lo.addWidget(_lbl(
            "Out of stock" if stock == 0 else f"Stock: {stock}",
            size=10,
            color="#D03550" if stock == 0 else TEXT_SEC,
        ))

        name = QLabel(product["name"])
        name.setFont(QFont("Arial", 11, QFont.Weight.Medium))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        lo.addWidget(name)

        category = product.get("category") or ""
        if category:
            cat_lbl = _lbl(category, 10, color=ACCENT)
            cat_lbl.setStyleSheet(
                f"color:{ACCENT};background:#FFF0F2;border:1px solid #FFDDE2;"
                "border-radius:999px;padding:2px 8px;"
            )
            lo.addWidget(cat_lbl)

        lo.addWidget(_lbl(f"{float(product['price']):.3f} {CURRENCY}", 11, color=ACCENT))

    def enterEvent(self, e):
        self.setStyleSheet(self._hs)

    def leaveEvent(self, e):
        self.setStyleSheet(self._ns)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._product)
        super().mousePressEvent(e)


# ── Cart row ───────────────────────────────────────────────────────────────────

class _CartRow(QFrame):
    def __init__(self, item, on_inc, on_dec, on_remove):
        super().__init__()
        self.setStyleSheet("background:transparent;border:none;")

        lo = QHBoxLayout(self)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.setSpacing(8)

        thumb = QFrame()
        thumb.setFixedSize(42, 42)
        thumb.setStyleSheet(f"background:{THUMB_BG};border-radius:10px;border:none;")
        t_lo = QVBoxLayout(thumb)
        t_lo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico = QLabel("📦")
        ico.setFont(QFont("Segoe UI Emoji", 14))
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico.setStyleSheet("background:transparent;")
        t_lo.addWidget(ico)
        lo.addWidget(thumb)

        info = QVBoxLayout()
        info.setSpacing(1)
        n = QLabel(item["name"])
        n.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        n.setStyleSheet(f"color:{TEXT_PRI};")
        p = QLabel(f"{item['unit_price']:.3f} {CURRENCY}")
        p.setFont(QFont("Arial", 11))
        p.setStyleSheet(f"color:{TEXT_SEC};")
        info.addWidget(n)
        info.addWidget(p)
        lo.addLayout(info, stretch=1)

        right = QVBoxLayout()
        right.setSpacing(3)
        right.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        qty_row = QHBoxLayout()
        qty_row.setSpacing(5)

        def _qty_btn(txt, slot):
            b = QPushButton(txt)
            b.setFixedSize(22, 22)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton{{background:transparent;border:1px solid {BORDER};"
                f"border-radius:11px;font-size:14px;color:{TEXT_SEC};}}"
                f"QPushButton:hover{{border-color:{ACCENT};color:{ACCENT};}}"
            )
            b.clicked.connect(slot)
            return b

        qty_lbl = QLabel(str(item["quantity"]))
        qty_lbl.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        qty_lbl.setStyleSheet(f"color:{TEXT_PRI};")
        qty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qty_lbl.setFixedWidth(18)

        qty_row.addWidget(_qty_btn("−", on_dec))
        qty_row.addWidget(qty_lbl)
        qty_row.addWidget(_qty_btn("+", on_inc))

        rm = QPushButton("✕")
        rm.setFixedSize(20, 20)
        rm.setCursor(Qt.CursorShape.PointingHandCursor)
        rm.setStyleSheet(
            f"QPushButton{{background:#FFE8EB;color:{ACCENT};"
            "border:none;border-radius:10px;font-size:10px;}}"
            f"QPushButton:hover{{background:{ACCENT};color:white;}}"
        )
        rm.clicked.connect(on_remove)
        qty_row.addWidget(rm)

        sub = QLabel(f"{item['subtotal']:.3f}")
        sub.setFont(QFont("Arial", 13, QFont.Weight.Medium))
        sub.setStyleSheet(f"color:{TEXT_PRI};")
        sub.setAlignment(Qt.AlignmentFlag.AlignRight)

        right.addLayout(qty_row)
        right.addWidget(sub)
        lo.addLayout(right)


# ── CashierPage ────────────────────────────────────────────────────────────────

class CashierPage(QWidget):

    def __init__(self, business_id, cashier_id, on_language_changed=None, on_restaurant_mode_changed=None, parent=None):
        super().__init__(parent)
        self.business_id   = business_id
        self.cashier_id    = cashier_id
        self._on_language_changed = on_language_changed
        self._on_restaurant_mode_changed = on_restaurant_mode_changed
        self.cart          = []
        self._all_products = []
        self._active_cat   = None
        self._sidebar_buttons = {}
        self._page_indexes = {}

        self._build_ui()
        self.load_products()
        QShortcut(QKeySequence("F2"), self, self.search_input.setFocus)

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._mk_sidebar())

        self._pages = QStackedWidget()
        self._home_page = QWidget()
        home_root = QHBoxLayout(self._home_page)
        home_root.setContentsMargins(0, 0, 0, 0)
        home_root.setSpacing(0)
        home_root.addLayout(self._mk_main(), stretch=1)
        home_root.addWidget(self._mk_order_panel())

        self._add_page("Home", self._home_page)
        self._reports_page = ReportsPage(self.business_id)
        self._stock_page = StockPage(self.business_id)
        self._bills_page = BillsPage(self.business_id)
        self._settings_page = _SettingsPage(
            self.business_id, self.cashier_id,
            on_language_changed=self._language_changed,
            on_restaurant_mode_changed=self._on_restaurant_mode_changed,
        )
        self._add_page("Reports", self._reports_page)
        self._add_page("Stock", self._stock_page)
        self._add_page("Bills", self._bills_page)
        self._add_page("Settings", self._settings_page)

        root.addWidget(self._pages, stretch=1)

        self._switch_section("Home")
        self.refresh_translations()

    def _language_changed(self):
        self.refresh_translations()
        if self._on_language_changed:
            self._on_language_changed()

    def _mk_sidebar(self):
        w = QFrame()
        w.setFixedWidth(80)
        w.setStyleSheet(f"background:{SIDEBAR_BG};border:none;")
        lo = QVBoxLayout(w)
        lo.setContentsMargins(8, 16, 8, 16)
        lo.setSpacing(4)
        lo.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        logo = QLabel("POS")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(42, 42)
        logo.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        logo.setStyleSheet(f"background:{ACCENT};color:white;border-radius:11px;")
        lo.addWidget(logo, alignment=Qt.AlignmentFlag.AlignHCenter)
        lo.addSpacing(10)

        grp = QButtonGroup(self)
        grp.setExclusive(True)
        for label, active in [
            ("Home", True), ("Reports", False), ("Stock", False),
            ("Bills", False), ("Settings", False),
        ]:
            btn = _SidebarBtn(label, active)
            grp.addButton(btn)
            btn.toggled.connect(lambda checked, name=label: checked and self._switch_section(name))
            self._sidebar_buttons[label] = btn
            lo.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        lo.addStretch()
        self.logout_btn = _SidebarBtn("Log out")
        lo.addWidget(self.logout_btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        return w

    def _add_page(self, name, widget):
        self._page_indexes[name] = self._pages.addWidget(widget)

    def _switch_section(self, name):
        index = self._page_indexes.get(name)
        if index is None:
            return
        self._pages.setCurrentIndex(index)
        for label, btn in self._sidebar_buttons.items():
            btn.setChecked(label == name)
        if name == "Home":
            self.search_input.setFocus()

    def _mk_main(self):
        lo = QVBoxLayout()
        lo.setContentsMargins(20, 16, 12, 16)
        lo.setSpacing(0)

        top = QHBoxLayout()
        self.catalog_lbl = QLabel(
            f'<span style="color:{TEXT_PRI};font-size:17px;font-weight:500;">{app_settings.tr("Product Catalog", self.business_id)}</span>'
        )
        top.addWidget(self.catalog_lbl)
        top.addStretch()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(app_settings.tr("Search or scan barcode…  (F2)", self.business_id))
        self.search_input.setFixedSize(230, 36)
        self.search_input.setStyleSheet(
            f"QLineEdit{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 12px;font-size:13px;color:{TEXT_PRI};}}"
            "QLineEdit:focus{border-color:#C0C4D0;}"
        )
        top.addWidget(self.search_input)
        self.scan_btn = QPushButton("📷")
        self.scan_btn.setToolTip("Scan barcode with camera")
        self.scan_btn.setFixedSize(36, 36)
        self.scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_btn.setStyleSheet(
            f"QPushButton{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;font-size:16px;}}"
            f"QPushButton:hover{{border-color:{ACCENT};}}"
        )
        self.scan_btn.clicked.connect(self._open_camera_scanner)
        top.addWidget(self.scan_btn)
        lo.addLayout(top)
        lo.addSpacing(14)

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

        # Filter row with Supplier, Category, and Sub-Category dropdowns
        filter_row = QHBoxLayout()
        filter_row.setSpacing(10)

        # Supplier filter dropdown
        self.filter_supplier = QComboBox()
        self.filter_supplier.setFixedHeight(36)
        self.filter_supplier.setStyleSheet(
            f"QComboBox{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 12px;font-size:13px;color:{TEXT_PRI};min-width:140px;}}"
            f"QComboBox:hover{{border-color:#C0C4D0;}}"
            f"QComboBox::drop-down{{border:none;width:24px;}}"
        )
        self.filter_supplier.addItem(app_settings.tr("All Suppliers", self.business_id), None)
        self._refresh_supplier_filter()
        self.filter_supplier.currentIndexChanged.connect(self._do_search)
        filter_row.addWidget(self.filter_supplier)

        # Category filter dropdown
        self.filter_category = QComboBox()
        self.filter_category.setFixedHeight(36)
        self.filter_category.setStyleSheet(
            f"QComboBox{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 12px;font-size:13px;color:{TEXT_PRI};min-width:140px;}}"
            f"QComboBox:hover{{border-color:#C0C4D0;}}"
            f"QComboBox::drop-down{{border:none;width:24px;}}"
        )
        self.filter_category.addItem(app_settings.tr("All Categories", self.business_id), None)
        self._refresh_category_filter()
        self.filter_category.currentIndexChanged.connect(self._on_category_filter_changed)
        filter_row.addWidget(self.filter_category)

        # Sub-Category filter dropdown (depends on selected category)
        self.filter_sub_category = QComboBox()
        self.filter_sub_category.setFixedHeight(36)
        self.filter_sub_category.setStyleSheet(
            f"QComboBox{{background:{CARD_BG};border:1px solid {BORDER};"
            f"border-radius:8px;padding:0 12px;font-size:13px;color:{TEXT_PRI};min-width:140px;}}"
            f"QComboBox:hover{{border-color:#C0C4D0;}}"
            f"QComboBox::drop-down{{border:none;width:24px;}}"
        )
        self.filter_sub_category.addItem(app_settings.tr("All Sub-Categories", self.business_id), None)
        self.filter_sub_category.currentIndexChanged.connect(self._do_search)
        filter_row.addWidget(self.filter_sub_category)

        filter_row.addStretch()

        lo.addLayout(filter_row)
        lo.addSpacing(10)

        sec = QHBoxLayout()
        self.choose_lbl = QLabel(
            f'<span style="color:{TEXT_PRI};font-size:14px;font-weight:500;">{app_settings.tr("Choose Product", self.business_id)}</span>'
        )
        sec.addWidget(self.choose_lbl)
        sec.addStretch()
        self.sort_lbl = _lbl(app_settings.tr("Sort by name", self.business_id), 12, color=TEXT_SEC)
        sec.addWidget(self.sort_lbl)
        lo.addLayout(sec)
        lo.addSpacing(10)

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
        self.search_input.textChanged.connect(lambda: self._timer.start(280))
        self.search_input.returnPressed.connect(self._handle_search_submit)

        return lo

    def _mk_order_panel(self):
        panel = QFrame()
        panel.setFixedWidth(272)
        panel.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:none;border-left:1px solid {BORDER};}}"
        )
        lo = QVBoxLayout(panel)
        lo.setContentsMargins(16, 16, 16, 16)
        lo.setSpacing(0)

        hdr = QHBoxLayout()
        self.order_hdr_lbl = _lbl(app_settings.tr("Current Order", self.business_id), 15, bold=True)
        hdr.addWidget(self.order_hdr_lbl)
        hdr.addStretch()
        self.clear_btn = QPushButton(app_settings.tr("Clear all", self.business_id))
        clr = self.clear_btn
        clr.setStyleSheet(
            f"QPushButton{{background:transparent;border:none;color:{ACCENT};font-size:11px;padding:0;}}"
            "QPushButton:hover{text-decoration:underline;}"
        )
        clr.setCursor(Qt.CursorShape.PointingHandCursor)
        clr.clicked.connect(self.clear_cart)
        hdr.addWidget(clr)
        lo.addLayout(hdr)
        lo.addSpacing(14)

        cart_scroll = QScrollArea()
        cart_scroll.setWidgetResizable(True)
        cart_scroll.setStyleSheet("background:transparent;border:none;")
        self._cart_widget = QWidget()
        self._cart_widget.setStyleSheet("background:transparent;")
        self._cart_lo = QVBoxLayout(self._cart_widget)
        self._cart_lo.setContentsMargins(0, 0, 0, 0)
        self._cart_lo.setSpacing(10)
        self._cart_lo.setAlignment(Qt.AlignmentFlag.AlignTop)
        cart_scroll.setWidget(self._cart_widget)
        lo.addWidget(cart_scroll, stretch=1)

        lo.addWidget(_hline())

        self.lbl_sub = _lbl(f"0.000 {CURRENCY}", 13)
        self.lbl_tax = _lbl(f"0.000 {CURRENCY}", 13)
        self.sub_total_lbl = _lbl(app_settings.tr("Sub Total", self.business_id), 13, color=TEXT_SEC)
        tax_rate = get_tax(self.business_id)
        # if get_tax() somehow returned None, fall back to default
        if tax_rate is None:
            tax_rate = DEFAULT_TAX_RATE
        self.tax_lbl = _lbl(f"{app_settings.tr('Tax', self.business_id)} ({tax_rate*100:.0f}%)", 13, color=TEXT_SEC)
        for label_txt, val_lbl in [
            (self.sub_total_lbl, self.lbl_sub),
            (self.tax_lbl, self.lbl_tax),
        ]:
            row = QHBoxLayout()
            row.addWidget(label_txt)
            row.addStretch()
            row.addWidget(val_lbl)
            lo.addLayout(row)
            lo.addSpacing(4)

        lo.addSpacing(10)
        self.btn_pay = QPushButton(app_settings.tr("Pay Now", self.business_id))
        self.btn_pay.setFixedHeight(50)
        self.btn_pay.setFont(QFont("Arial", 14, QFont.Weight.Medium))
        self.btn_pay.setEnabled(False)
        self.btn_pay.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pay.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:12px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
            "QPushButton:disabled{background:#CCCCCC;color:#999999;}"
        )
        self.btn_pay.clicked.connect(self._open_payment)
        lo.addWidget(self.btn_pay)
        return panel

    def refresh_translations(self):
        self.catalog_lbl.setText(
            f'<span style="color:{TEXT_PRI};font-size:17px;font-weight:500;">{app_settings.tr("Product Catalog", self.business_id)}</span>'
        )
        self.search_input.setPlaceholderText(app_settings.tr("Search or scan barcode…  (F2)", self.business_id))
        self.choose_lbl.setText(
            f'<span style="color:{TEXT_PRI};font-size:14px;font-weight:500;">{app_settings.tr("Choose Product", self.business_id)}</span>'
        )
        self.sort_lbl.setText(app_settings.tr("Sort by name", self.business_id))
        self.order_hdr_lbl.setText(app_settings.tr("Current Order", self.business_id))
        self.clear_btn.setText(app_settings.tr("Clear all", self.business_id))
        self.sub_total_lbl.setText(app_settings.tr("Sub Total", self.business_id))
        tax_rate = get_tax(self.business_id)
        if tax_rate is None:
            tax_rate = DEFAULT_TAX_RATE
        self.tax_lbl.setText(f"{app_settings.tr('Tax', self.business_id)} ({tax_rate*100:.0f}%)")
        self.btn_pay.setText(app_settings.tr("Pay Now", self.business_id))
        for key, btn in self._sidebar_buttons.items():
            btn.set_label_text(app_settings.tr(key, self.business_id))
        self.logout_btn.set_label_text(app_settings.tr("Log out", self.business_id))
        for page in (self._reports_page, self._stock_page, self._bills_page, self._settings_page):
            if hasattr(page, "refresh_translations"):
                page.refresh_translations()
        self._refresh_filter_translations()

    def _refresh_filter_translations(self):
        """Refresh filter dropdown labels when language changes."""
        # Supplier filter
        if hasattr(self, 'filter_supplier'):
            current_sup = self.filter_supplier.currentData()
            self.filter_supplier.blockSignals(True)
            self.filter_supplier.setItemText(0, app_settings.tr("All Suppliers", self.business_id))
            self.filter_supplier.blockSignals(False)
            idx = self.filter_supplier.findData(current_sup)
            if idx >= 0:
                self.filter_supplier.setCurrentIndex(idx)

        # Category filter
        if hasattr(self, 'filter_category'):
            current_cat = self.filter_category.currentData()
            self.filter_category.blockSignals(True)
            self.filter_category.setItemText(0, app_settings.tr("All Categories", self.business_id))
            self.filter_category.blockSignals(False)
            idx = self.filter_category.findData(current_cat)
            if idx >= 0:
                self.filter_category.setCurrentIndex(idx)

        # Sub-category filter
        if hasattr(self, 'filter_sub_category'):
            self.filter_sub_category.blockSignals(True)
            self.filter_sub_category.setItemText(0, app_settings.tr("All Sub-Categories", self.business_id))
            self.filter_sub_category.blockSignals(False)

    def _refresh_supplier_filter(self):
        """Populate the supplier filter dropdown."""
        if not hasattr(self, 'filter_supplier'):
            return
        current_sup = self.filter_supplier.currentData()
        self.filter_supplier.blockSignals(True)
        self.filter_supplier.clear()
        self.filter_supplier.addItem(app_settings.tr("All Suppliers", self.business_id), None)
        for sup in supplier_core.get_all(self.business_id):
            self.filter_supplier.addItem(sup["name"], sup["id"])
        idx = self.filter_supplier.findData(current_sup)
        if idx >= 0:
            self.filter_supplier.setCurrentIndex(idx)
        self.filter_supplier.blockSignals(False)

    def _refresh_category_filter(self):
        """Populate the category filter dropdown."""
        if not hasattr(self, 'filter_category'):
            return
        current_cat = self.filter_category.currentData()
        self.filter_category.blockSignals(True)
        self.filter_category.clear()
        self.filter_category.addItem(app_settings.tr("All Categories", self.business_id), None)
        for cat in category_core.get_all(self.business_id):
            self.filter_category.addItem(cat["name"], cat["id"])
        idx = self.filter_category.findData(current_cat)
        if idx >= 0:
            self.filter_category.setCurrentIndex(idx)
        self.filter_category.blockSignals(False)
        # Refresh sub-category filter based on selected category
        self._refresh_sub_category_filter()

    def _refresh_sub_category_filter(self):
        """Populate the sub-category filter dropdown based on selected category."""
        if not hasattr(self, 'filter_sub_category'):
            return
        category_id = self.filter_category.currentData()
        current_sub = self.filter_sub_category.currentData()
        self.filter_sub_category.blockSignals(True)
        self.filter_sub_category.clear()
        self.filter_sub_category.addItem(app_settings.tr("All Sub-Categories", self.business_id), None)
        if category_id:
            for sub_cat in sub_category_core.get_by_category(self.business_id, category_id):
                self.filter_sub_category.addItem(sub_cat["name"], sub_cat["id"])
        idx = self.filter_sub_category.findData(current_sub)
        if idx >= 0:
            self.filter_sub_category.setCurrentIndex(idx)
        self.filter_sub_category.blockSignals(False)

    def _on_category_filter_changed(self):
        """Handle category filter change - update sub-category filter."""
        self._refresh_sub_category_filter()
        self._do_search()

    # ── Data ───────────────────────────────────────────────────────────────────

    def load_products(self):
        self._all_products = product_core.get_all(self.business_id)
        self._build_categories(self._all_products)
        # Refresh filter dropdowns
        self._refresh_supplier_filter()
        self._refresh_category_filter()
        self._render_grid(self._all_products)

    def _build_categories(self, data):
        while self._cat_lo.count():
            item = self._cat_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        cats = sorted({p.get("category") or "Other" for p in data})
        all_btn = _CatBtn("All", active=True)
        all_btn.clicked.connect(lambda: self._set_cat(None, all_btn))
        self._cat_lo.addWidget(all_btn)

        for cat in cats:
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
        q = self.search_input.text().strip()

        if q and self._handle_barcode_entry(q):
            return

        # Get filter values
        supplier_id = self.filter_supplier.currentData() if hasattr(self, 'filter_supplier') else None
        category_id = self.filter_category.currentData() if hasattr(self, 'filter_category') else None
        sub_category_id = self.filter_sub_category.currentData() if hasattr(self, 'filter_sub_category') else None

        # Use product_core.search with all filters
        if q:
            data = product_core.search(
                q, self.business_id,
                category_id=category_id,
                supplier_id=supplier_id,
                sub_category_id=sub_category_id,
            )
        else:
            # Apply filters without search
            if any([supplier_id, category_id, sub_category_id]):
                data = product_core.search(
                    "", self.business_id,
                    category_id=category_id,
                    supplier_id=supplier_id,
                    sub_category_id=sub_category_id,
                )
            else:
                data = list(self._all_products)

        # Also apply the category pill filter (for backward compatibility)
        if self._active_cat:
            data = [p for p in data if (p.get("category") or "Other") == self._active_cat]

        self._render_grid(data)

    def _handle_search_submit(self):
        code = self.search_input.text().strip()
        if not code:
            self._do_search()
            return

        if self._handle_barcode_entry(code):
            return

        self._do_search()

    def _handle_barcode_entry(self, code):
        product = product_core.get_by_barcode(code)
        if not product or product.get("business_id") != self.business_id:
            return False

        self._add_to_cart(product)
        self.search_input.clear()
        self.search_input.setFocus()
        return True

    def _open_camera_scanner(self):
        """Open the camera-based barcode scanner dialog in continuous cashier mode."""
        from ui.dialogs.barcode_scanner import BarcodeScannerDialog
        dlg = BarcodeScannerDialog(
            parent=self,
            business_id=self.business_id,
            auto_accept=True,
            continuous=True,
        )

        # Connect signal to add products to cart as they're scanned
        dlg.barcode_added.connect(self._on_barcode_scanned)

        dlg.exec()
        self.search_input.setFocus()

    def _on_barcode_scanned(self, barcode):
        """Handle a barcode detected in continuous scanning mode."""
        # Try to find product by barcode and add to cart
        product = product_core.get_by_barcode(barcode)
        if product and product.get("business_id") == self.business_id:
            self._add_to_cart(product)
            self.search_input.clear()
        else:
            from ui.dialogs.styled_message import warning as styled_warning
            styled_warning(
                self,
                app_settings.tr("Not found", self.business_id),
                f"{app_settings.tr('No product found with barcode', self.business_id)}: {barcode}"
            )

    def _render_grid(self, data):
        while self._grid_lo.count():
            item = self._grid_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        COLS = 4
        for idx, p in enumerate(data):
            self._grid_lo.addWidget(_ProductCard(p, self._add_to_cart), idx // COLS, idx % COLS)

        rem = len(data) % COLS
        if rem:
            for i in range(COLS - rem):
                sp = QWidget()
                sp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                self._grid_lo.addWidget(sp, len(data) // COLS, rem + i)
    # ── Cart ───────────────────────────────────────────────────────────────────

    def _add_to_cart(self, product):
        for item in self.cart:
            if item["product_id"] == product["id"]:
                item["quantity"] += 1
                item["subtotal"] = round(item["quantity"] * item["unit_price"], 3)
                self._refresh_cart()
                return
        self.cart.append({
            "product_id": product["id"],
            "name":       product["name"],
            "image_path": product.get("image_path"),
            "quantity":   1,
            "unit_price": float(product["price"]),
            "subtotal":   float(product["price"]),
        })
        self._refresh_cart()

    def _inc(self, idx):
        if 0 <= idx < len(self.cart):
            self.cart[idx]["quantity"] += 1
            self.cart[idx]["subtotal"] = round(
                self.cart[idx]["quantity"] * self.cart[idx]["unit_price"], 3
            )
            self._refresh_cart()

    def _dec(self, idx):
        if 0 <= idx < len(self.cart):
            if self.cart[idx]["quantity"] > 1:
                self.cart[idx]["quantity"] -= 1
                self.cart[idx]["subtotal"] = round(
                    self.cart[idx]["quantity"] * self.cart[idx]["unit_price"], 3
                )
            else:
                self.cart.pop(idx)
            self._refresh_cart()

    def _remove(self, idx):
        if 0 <= idx < len(self.cart):
            self.cart.pop(idx)
            self._refresh_cart()

    def _refresh_cart(self):
        while self._cart_lo.count():
            item = self._cart_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for idx, item in enumerate(self.cart):
            self._cart_lo.addWidget(_CartRow(
                item,
                on_inc=lambda i=idx: self._inc(i),
                on_dec=lambda i=idx: self._dec(i),
                on_remove=lambda i=idx: self._remove(i),
            ))
            if idx < len(self.cart) - 1:
                self._cart_lo.addWidget(_hline())

        subtotal = sum(i["subtotal"] for i in self.cart)
        tax_rate = get_tax(self.business_id)
        if tax_rate is None:
            tax_rate = DEFAULT_TAX_RATE
        tax = round(subtotal * tax_rate, 3)
        self.lbl_sub.setText(f"{subtotal:.3f} {CURRENCY}")
        self.lbl_tax.setText(f"{tax:.3f} {CURRENCY}")
        self.btn_pay.setEnabled(bool(self.cart))

    def clear_cart(self):
        self.cart.clear()
        self._refresh_cart()

    def _open_payment(self):
        subtotal = sum(i["subtotal"] for i in self.cart)
        tax_rate = get_tax(self.business_id)
        if tax_rate is None:
            tax_rate = DEFAULT_TAX_RATE
        tax      = round(subtotal * tax_rate, 3)
        total    = round(subtotal + tax, 3)
        dialog = PaymentDialog(total=total, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            result = dialog.result_data
            sale_data = {
                "business_id":    self.business_id,
                "cashier_id":     self.cashier_id,
                "items":          self.cart,
                "total":          total,
                "tax":            tax,
                "discount":       0,
                "payment_method": result["method"],
                "cash_given":     result.get("cash_given"),
                "change_due":     result.get("change_due"),
            }
            try:
                sale_id = sales_core.create(sale_data)
                try:
                    print_sale_receipt(self.business_id, sale_id, sale_data)
                except Exception as print_error:
                    from ui.dialogs.styled_message import warning as styled_warning
                    styled_warning(
                        self,
                        "Print warning",
                        f"Sale saved, but the receipt could not be printed:\n{print_error}",
                    )
                # Refresh UI and data: update product grid, stock, reports and bills
                try:
                    # reload products so updated stock is shown in the cashier grid
                    self.load_products()
                except Exception:
                    pass
                try:
                    # refresh other dashboard pages that show sales/stock
                    if hasattr(self, '_stock_page') and getattr(self, '_stock_page') is not None:
                        self._stock_page.refresh()
                except Exception:
                    pass
                try:
                    if hasattr(self, '_reports_page') and getattr(self, '_reports_page') is not None:
                        self._reports_page.refresh()
                except Exception:
                    pass
                try:
                    if hasattr(self, '_bills_page') and getattr(self, '_bills_page') is not None:
                        self._bills_page.refresh()
                except Exception:
                    pass

                self.clear_cart()
                from ui.dialogs.styled_message import information as styled_info
                styled_info(
                    self, "Done",
                    f"Sale #{sale_id} recorded.\n"
                    + (f"Change: {result.get('change_due', 0):.3f} {CURRENCY}"
                       if result["method"] == "cash" else "")
                )
            except Exception as e:
                from ui.dialogs.styled_message import critical as styled_critical
                styled_critical(self, "Error", str(e))