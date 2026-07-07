from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QScrollArea, QGridLayout, QFrame, QDialog, QFormLayout,
    QLineEdit, QSpinBox, QComboBox, QMessageBox, QSizePolicy,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from modules.restaurant import tables as tables_core

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"

STATUS_COLORS = {
    "free":           "#1D9E75",
    "occupied":       "#E8445A",
    "reserved":       "#C77D00",
    "needs_cleaning": "#888CA0",
}
STATUS_LABELS = {
    "free": "Free", "occupied": "Occupied",
    "reserved": "Reserved", "needs_cleaning": "Needs Cleaning",
}


class _TableCard(QFrame):
    def __init__(self, table, on_click):
        super().__init__()
        color = STATUS_COLORS.get(table["status"], "#888CA0")
        self.setFixedSize(130, 120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._table   = table
        self._on_click = on_click
        self.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:2px solid {color};border-radius:14px;}}"
            f"QFrame:hover{{background:#FFF0F3;}}"
        )
        lo = QVBoxLayout(self)
        lo.setContentsMargins(8, 8, 8, 8)
        lo.setSpacing(3)
        lo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name = QLabel(table["name"])
        name.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;border:none;")
        lo.addWidget(name)

        if table.get("zone"):
            zone = QLabel(table["zone"])
            zone.setFont(QFont("Arial", 9))
            zone.setAlignment(Qt.AlignmentFlag.AlignCenter)
            zone.setStyleSheet(f"color:{TEXT_SEC};background:transparent;border:none;")
            lo.addWidget(zone)

        seats = QLabel(f"🪑 {table['seats']}")
        seats.setFont(QFont("Arial", 10))
        seats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        seats.setStyleSheet(f"color:{TEXT_SEC};background:transparent;border:none;")
        lo.addWidget(seats)

        status_lbl = QLabel(STATUS_LABELS.get(table["status"], table["status"]))
        status_lbl.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_lbl.setStyleSheet(f"color:{color};background:transparent;border:none;")
        lo.addWidget(status_lbl)

        # Show "Tap to order" hint
        hint = QLabel("Tap to order →")
        hint.setFont(QFont("Arial", 8))
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(f"color:{TEXT_SEC};background:transparent;border:none;")
        lo.addWidget(hint)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._table)
        super().mousePressEvent(e)


class _TableDialog(QDialog):
    def __init__(self, business_id, existing=None, parent=None):
        super().__init__(parent)
        self.business_id = business_id
        self.existing    = existing
        self.data        = {}
        self.setWindowTitle("Edit Table" if existing else "Add Table")
        self.setFixedWidth(340)
        self.setStyleSheet(f"background:{CARD_BG};")
        self._build()
        if existing:
            self._populate()

    def _build(self):
        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(12)
        form = QFormLayout()
        form.setSpacing(8)
        lbl_style = f"color:{TEXT_SEC};font-size:12px;"

        self.name_input  = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Table 1, T-01")
        self.seats_input = QSpinBox()
        self.seats_input.setRange(1, 50)
        self.seats_input.setValue(2)
        self.zone_input  = QLineEdit()
        self.zone_input.setPlaceholderText("e.g. Terrace, Main Hall")

        for label, widget in [
            ("Name *", self.name_input),
            ("Seats",  self.seats_input),
            ("Zone",   self.zone_input),
        ]:
            lbl_w = QLabel(label)
            lbl_w.setStyleSheet(lbl_style)
            form.addRow(lbl_w, widget)
        lo.addLayout(form)

        btn_row = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;"
            "border-radius:8px;padding:0 16px;height:34px;}}"
        )
        save.clicked.connect(self._save)
        btn_row.addWidget(cancel)
        btn_row.addStretch()
        btn_row.addWidget(save)
        lo.addLayout(btn_row)

    def _populate(self):
        self.name_input.setText(self.existing["name"])
        self.seats_input.setValue(int(self.existing["seats"]))
        self.zone_input.setText(self.existing.get("zone") or "")

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            self.name_input.setFocus()
            return
        self.data = {
            "name":  name,
            "seats": self.seats_input.value(),
            "zone":  self.zone_input.text().strip() or None,
        }
        self.accept()


class _TableManageDialog(QDialog):
    """Right-click / long-press style dialog: edit, delete, change status only."""
    def __init__(self, table, all_tables, parent=None):
        super().__init__(parent)
        self.table      = table
        self.all_tables = all_tables
        self.action     = None
        self.transfer_to = None
        self.new_status  = None
        self.setWindowTitle(f"Manage — {table['name']}")
        self.setFixedWidth(300)
        self.setStyleSheet(f"background:{CARD_BG};")
        self._build()

    def _build(self):
        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(8)

        lo.addWidget(QLabel(
            f"<b>{self.table['name']}</b> — "
            f"{STATUS_LABELS.get(self.table['status'], self.table['status'])}"
        ))

        lo.addWidget(QLabel("Change status:"))
        self.status_box = QComboBox()
        for s, lbl in STATUS_LABELS.items():
            self.status_box.addItem(lbl, s)
        idx = self.status_box.findData(self.table["status"])
        if idx >= 0:
            self.status_box.setCurrentIndex(idx)
        lo.addWidget(self.status_box)

        btn_status = QPushButton("Apply Status")
        btn_status.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;height:32px;}}"
        )
        btn_status.clicked.connect(self._apply_status)
        lo.addWidget(btn_status)

        # Transfer only if table has an active order
        others = [t for t in self.all_tables if t["id"] != self.table["id"]]
        if others and self.table.get("current_sale_id"):
            lo.addWidget(QLabel("Transfer order to:"))
            self.transfer_box = QComboBox()
            for t in others:
                self.transfer_box.addItem(t["name"], t["id"])
            lo.addWidget(self.transfer_box)
            btn_transfer = QPushButton("Transfer Order")
            btn_transfer.clicked.connect(self._transfer)
            lo.addWidget(btn_transfer)

        btn_row = QHBoxLayout()
        btn_edit = QPushButton("Edit")
        btn_edit.clicked.connect(self._edit)
        btn_del = QPushButton("Delete")
        btn_del.setStyleSheet("QPushButton{color:#D03550;}")
        btn_del.clicked.connect(self._delete)
        btn_cancel = QPushButton("Close")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_edit)
        btn_row.addWidget(btn_del)
        btn_row.addWidget(btn_cancel)
        lo.addLayout(btn_row)

    def _apply_status(self):
        self.action     = "status"
        self.new_status = self.status_box.currentData()
        self.accept()

    def _transfer(self):
        self.action      = "transfer"
        self.transfer_to = self.transfer_box.currentData()
        self.accept()

    def _edit(self):
        self.action = "edit"
        self.accept()

    def _delete(self):
        self.action = "delete"
        self.accept()


class TablesPage(QWidget):
    def __init__(self, business_id, on_open_table=None, parent=None):
        super().__init__(parent)
        self.business_id   = business_id
        self._on_open_table = on_open_table
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.setStyleSheet(f"background:{PAGE_BG};")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        top = QHBoxLayout()
        title = QLabel(
            '<span style="color:#1A1C2A;font-size:19px;font-weight:500;">Table </span>'
            '<span style="color:#E8445A;font-size:19px;font-weight:500;">Map</span>'
        )
        top.addWidget(title)
        top.addStretch()

        for status, color in STATUS_COLORS.items():
            dot = QLabel(f"● {STATUS_LABELS[status]}")
            dot.setStyleSheet(f"color:{color};font-size:11px;")
            top.addWidget(dot)
            top.addSpacing(8)

        btn_add = QPushButton("+ Add Table")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setFixedHeight(34)
        btn_add.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        btn_add.clicked.connect(self._add_table)
        top.addWidget(btn_add)

        btn_manage = QPushButton("Manage")
        btn_manage.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manage.setFixedHeight(34)
        btn_manage.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_SEC};border:1px solid {BORDER};"
            "border-radius:8px;padding:0 12px;}}"
        )
        btn_manage.clicked.connect(self._manage_mode)
        top.addWidget(btn_manage)

        btn_refresh = QPushButton("Refresh")
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.setFixedHeight(34)
        btn_refresh.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_SEC};border:1px solid {BORDER};"
            "border-radius:8px;padding:0 12px;}}"
        )
        btn_refresh.clicked.connect(self.refresh)
        top.addWidget(btn_refresh)
        root.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        self._grid_widget = QWidget()
        self._grid_widget.setStyleSheet("background:transparent;")
        self._grid_lo = QGridLayout(self._grid_widget)
        self._grid_lo.setContentsMargins(0, 0, 0, 8)
        self._grid_lo.setSpacing(14)
        scroll.setWidget(self._grid_widget)
        root.addWidget(scroll, stretch=1)

        self._manage_mode_active = False

    def refresh(self):
        while self._grid_lo.count():
            item = self._grid_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._tables = tables_core.get_all(self.business_id)
        COLS = 6
        for idx, t in enumerate(self._tables):
            card = _TableCard(t, self._on_card_click)
            self._grid_lo.addWidget(card, idx // COLS, idx % COLS)

        rem = len(self._tables) % COLS
        if rem:
            for i in range(COLS - rem):
                sp = QWidget()
                sp.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                self._grid_lo.addWidget(sp, len(self._tables) // COLS, rem + i)

        if not self._tables:
            empty = QLabel("No tables yet. Click '+ Add Table' to get started.")
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._grid_lo.addWidget(empty, 0, 0)

    def _on_card_click(self, table):
        if self._manage_mode_active:
            self._show_manage_dialog(table)
        else:
            # Open order page directly
            if self._on_open_table:
                self._on_open_table(table)

    def _manage_mode(self):
        """Toggle manage mode — next click opens manage dialog instead of order."""
        self._manage_mode_active = not self._manage_mode_active
        msg = "Manage mode ON — click a table to edit/delete/change status." \
              if self._manage_mode_active else "Manage mode OFF."
        QMessageBox.information(self, "Table Management", msg)

    def _add_table(self):
        dlg = _TableDialog(self.business_id, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            d = dlg.data
            tables_core.create(self.business_id, d["name"], d["seats"], d["zone"])
            self.refresh()

    def _show_manage_dialog(self, table):
        dlg = _TableManageDialog(table, self._tables, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            self._manage_mode_active = False
            return
        self._manage_mode_active = False
        if dlg.action == "status":
            tables_core.set_status(table["id"], dlg.new_status)
            self.refresh()
        elif dlg.action == "transfer":
            tables_core.transfer_order(table["id"], dlg.transfer_to)
            self.refresh()
        elif dlg.action == "edit":
            edit_dlg = _TableDialog(self.business_id, existing=table, parent=self)
            if edit_dlg.exec() == QDialog.DialogCode.Accepted:
                d = edit_dlg.data
                tables_core.update(table["id"], d["name"], d["seats"], d["zone"])
                self.refresh()
        elif dlg.action == "delete":
            reply = QMessageBox.question(
                self, "Delete Table",
                f"Delete table '{table['name']}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                tables_core.delete(table["id"])
                self.refresh()
