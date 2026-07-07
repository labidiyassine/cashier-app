from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QMessageBox, QDialog, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from modules.restaurant import categories as cat_core

ACCENT   = "#E8445A"
CARD_BG  = "#FFFFFF"
PAGE_BG  = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER   = "#E8EAF0"


class _CatDialog(QDialog):
    def __init__(self, existing_name="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Category" if existing_name else "Add Category")
        self.setFixedWidth(300)
        self.setStyleSheet(f"background:{CARD_BG};")
        self.value = ""
        lo = QVBoxLayout(self)
        lo.setContentsMargins(20, 20, 20, 20)
        lo.setSpacing(10)
        lo.addWidget(QLabel("Category name:"))
        self.inp = QLineEdit(existing_name)
        self.inp.setPlaceholderText("e.g. Sandwiches, Drinks…")
        lo.addWidget(self.inp)
        btn_row = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setStyleSheet(f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;height:32px;padding:0 16px;}}")
        save.clicked.connect(self._save)
        btn_row.addWidget(cancel)
        btn_row.addStretch()
        btn_row.addWidget(save)
        lo.addLayout(btn_row)

    def _save(self):
        v = self.inp.text().strip()
        if not v:
            self.inp.setFocus()
            return
        self.value = v
        self.accept()


class CategoriesPage(QWidget):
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
        title = QLabel('<span style="color:#1A1C2A;font-size:19px;font-weight:500;">Food </span>'
                       '<span style="color:#E8445A;font-size:19px;font-weight:500;">Categories</span>')
        top.addWidget(title)
        top.addStretch()
        btn_add = QPushButton("+ Add Category")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setFixedHeight(34)
        btn_add.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 16px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        btn_add.clicked.connect(self._add)
        top.addWidget(btn_add)
        root.addLayout(top)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background:transparent;border:none;")
        self._list_widget = QWidget()
        self._list_widget.setStyleSheet("background:transparent;")
        self._list_lo = QVBoxLayout(self._list_widget)
        self._list_lo.setContentsMargins(0, 0, 0, 0)
        self._list_lo.setSpacing(8)
        self._list_lo.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self._list_widget)
        root.addWidget(scroll, stretch=1)

    def refresh(self):
        while self._list_lo.count():
            item = self._list_lo.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self._data = cat_core.get_all(self.business_id)
        for cat in self._data:
            self._list_lo.addWidget(self._make_row(cat))

        if not self._data:
            empty = QLabel("No categories yet.")
            empty.setStyleSheet(f"color:{TEXT_SEC};font-size:13px;")
            self._list_lo.addWidget(empty)

    def _make_row(self, cat):
        row = QFrame()
        row.setStyleSheet(
            f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:10px;}}"
        )
        lo = QHBoxLayout(row)
        lo.setContentsMargins(16, 10, 16, 10)
        name = QLabel(cat["name"])
        name.setFont(QFont("Arial", 13))
        name.setStyleSheet(f"color:{TEXT_PRI};background:transparent;border:none;")
        lo.addWidget(name, stretch=1)

        btn_edit = QPushButton("Edit")
        btn_edit.setFixedHeight(30)
        btn_edit.setStyleSheet(
            f"QPushButton{{background:none;color:{TEXT_SEC};border:1px solid {BORDER};border-radius:6px;padding:0 12px;}}"
        )
        btn_edit.clicked.connect(lambda _, c=cat: self._edit(c))

        btn_del = QPushButton("Delete")
        btn_del.setFixedHeight(30)
        btn_del.setStyleSheet(
            "QPushButton{background:#FFF0F2;color:#D03550;border:1px solid #FFDDE2;border-radius:6px;padding:0 12px;}"
            "QPushButton:hover{background:#FFE0E5;}"
        )
        btn_del.clicked.connect(lambda _, c=cat: self._delete(c))

        lo.addWidget(btn_edit)
        lo.addWidget(btn_del)
        return row

    def _add(self):
        dlg = _CatDialog(parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            cat_core.create(self.business_id, dlg.value)
            self.refresh()

    def _edit(self, cat):
        dlg = _CatDialog(existing_name=cat["name"], parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            cat_core.update(cat["id"], dlg.value)
            self.refresh()

    def _delete(self, cat):
        reply = QMessageBox.question(
            self, "Delete Category",
            f"Delete category '{cat['name']}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            cat_core.delete(cat["id"])
            self.refresh()
