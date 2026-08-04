from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QRadioButton, QFrame,
    QButtonGroup, QWidget,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QDoubleValidator
from config.settings import CURRENCY

# ── Palette ────────────────────────────────────────────────────────────────────
ACCENT     = "#E8445A"
CARD_BG    = "#FFFFFF"
PAGE_BG    = "#F4F6FB"
TEXT_PRI   = "#1A1C2A"
TEXT_SEC   = "#888CA0"
BORDER     = "#E8EAF0"
GREEN      = "#1D9E75"


class PaymentDialog(QDialog):

    def __init__(self, total, parent=None):
        super().__init__(parent)
        self.total = total
        self.result_data = {}
        self.setWindowTitle("Payment")
        self.setFixedWidth(420)
        self.setStyleSheet(f"QDialog{{background:{CARD_BG};}}")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # ── Header ────────────────────────────────────────────────────────────
        header = QLabel("Payment")
        header.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        header.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        layout.addWidget(header)

        # ── Amount due card ──────────────────────────────────────────────────
        amount_card = QFrame()
        amount_card.setStyleSheet(
            f"QFrame{{background:{PAGE_BG};border:1px solid {BORDER};border-radius:14px;}}"
        )
        ac_lo = QVBoxLayout(amount_card)
        ac_lo.setContentsMargins(20, 16, 20, 16)
        ac_lo.setSpacing(4)
        ac_lo.setAlignment(Qt.AlignmentFlag.AlignCenter)

        due_label = QLabel("Amount due")
        due_label.setFont(QFont("Arial", 12))
        due_label.setStyleSheet(f"color:{TEXT_SEC};background:transparent;")
        due_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ac_lo.addWidget(due_label)

        self.total_lbl = QLabel(f"{self.total:.3f} {CURRENCY}")
        self.total_lbl.setFont(QFont("Arial", 28, QFont.Weight.Bold))
        self.total_lbl.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        self.total_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ac_lo.addWidget(self.total_lbl)

        layout.addWidget(amount_card)

        # ── Payment method ───────────────────────────────────────────────────
        method_label = QLabel("Payment method")
        method_label.setFont(QFont("Arial", 12, QFont.Weight.Medium))
        method_label.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        layout.addWidget(method_label)

        method_grp = QButtonGroup(self)

        method_row = QHBoxLayout()
        method_row.setSpacing(10)

        self.btn_cash = QRadioButton("💵  Cash")
        self.btn_card = QRadioButton("💳  Card")
        self.btn_cash.setChecked(True)
        self.btn_cash.toggled.connect(self._toggle_method)

        for btn in (self.btn_cash, self.btn_card):
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFont(QFont("Arial", 13))
            btn.setFixedHeight(44)
            btn.setStyleSheet(
                f"QRadioButton{{background:{PAGE_BG};color:{TEXT_PRI};"
                f"border:1px solid {BORDER};border-radius:10px;padding:0 16px;}}"
                f"QRadioButton:checked{{background:#FFF0F3;border:2px solid {ACCENT};"
                f"color:{ACCENT};font-weight:bold;}}"
                f"QRadioButton:hover{{background:#F8F9FC;}}"
            )
            method_grp.addButton(btn)
            method_row.addWidget(btn, stretch=1)

        layout.addLayout(method_row)

        # ── Cash section ─────────────────────────────────────────────────────
        self.cash_widget = QWidget()
        cash_lo = QVBoxLayout(self.cash_widget)
        cash_lo.setContentsMargins(0, 0, 0, 0)
        cash_lo.setSpacing(8)

        cash_row = QHBoxLayout()
        self.lbl_cash = QLabel("Cash received")
        self.lbl_cash.setFont(QFont("Arial", 12))
        self.lbl_cash.setStyleSheet(f"color:{TEXT_SEC};background:transparent;")
        cash_row.addWidget(self.lbl_cash)
        cash_row.addStretch()

        self.cash_input = QLineEdit()
        self.cash_input.setPlaceholderText(f"{self.total:.3f}")
        self.cash_input.setValidator(QDoubleValidator(0, 999999, 3))
        self.cash_input.setFixedHeight(48)
        self.cash_input.setFont(QFont("Arial", 16))
        self.cash_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.cash_input.setStyleSheet(
            f"QLineEdit{{background:{PAGE_BG};border:1px solid {BORDER};"
            f"border-radius:10px;padding:0 14px;font-size:16px;color:{TEXT_PRI};}}"
            f"QLineEdit:focus{{border:2px solid {ACCENT};}}"
        )
        self.cash_input.textChanged.connect(self._calc_change)

        self.lbl_change = QLabel("Expected change:  0.000 TND")
        self.lbl_change.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        self.lbl_change.setStyleSheet(f"color:{GREEN};background:transparent;")
        self.lbl_change.setAlignment(Qt.AlignmentFlag.AlignCenter)

        cash_lo.addLayout(cash_row)
        cash_lo.addWidget(self.cash_input)
        cash_lo.addWidget(self.lbl_change)

        layout.addWidget(self.cash_widget)

        # ── Divider ──────────────────────────────────────────────────────────
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet(f"color:{BORDER};")
        layout.addWidget(divider)

        # ── Buttons ──────────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setFixedHeight(44)
        btn_cancel.setFont(QFont("Arial", 12))
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            f"QPushButton{{background:transparent;color:{TEXT_SEC};border:1px solid {BORDER};"
            f"border-radius:10px;padding:0 20px;}}"
            f"QPushButton:hover{{border-color:{TEXT_SEC};color:{TEXT_PRI};background:{PAGE_BG};}}"
        )
        btn_cancel.clicked.connect(self.reject)

        self.btn_confirm = QPushButton("Confirm Payment ✓")
        self.btn_confirm.setFixedHeight(44)
        self.btn_confirm.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        self.btn_confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_confirm.setStyleSheet(
            f"QPushButton{{background:{ACCENT};color:white;border:none;"
            f"border-radius:10px;padding:0 24px;}}"
            f"QPushButton:hover{{background:#D03550;}}"
        )
        self.btn_confirm.clicked.connect(self._confirm)

        btn_row.addWidget(btn_cancel)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_confirm)
        layout.addLayout(btn_row)

    def _toggle_method(self, cash_selected):
        self.cash_widget.setVisible(cash_selected)
        if not cash_selected:
            self.btn_confirm.setText("Confirm Card Payment ✓")

    def _calc_change(self):
        try:
            given = float(self.cash_input.text())
            change = round(given - self.total, 3)
            if change >= 0:
                self.lbl_change.setText(f"Change to return:  {change:.3f} {CURRENCY}")
                self.lbl_change.setStyleSheet(
                    f"color:{GREEN};font-weight:bold;font-size:14px;background:transparent;"
                )
                self.btn_confirm.setText(f"Pay {self.total:.3f} {CURRENCY} ✓")
            else:
                self.lbl_change.setText(f"Still needed:  {abs(change):.3f} {CURRENCY}")
                self.lbl_change.setStyleSheet(
                    f"color:{ACCENT};font-weight:bold;font-size:14px;background:transparent;"
                )
                self.btn_confirm.setText("Confirm Payment ✓")
        except ValueError:
            self.lbl_change.setText("Expected change:  —")
            self.lbl_change.setStyleSheet(f"color:{TEXT_SEC};font-size:14px;background:transparent;")
            self.btn_confirm.setText("Confirm Payment ✓")

    def _confirm(self):
        if self.btn_cash.isChecked():
            try:
                given = float(self.cash_input.text() or self.total)
            except ValueError:
                given = self.total
            change = round(given - self.total, 3)
            if change < 0:
                self.lbl_change.setText(f"Not enough! Still needs {abs(change):.3f} {CURRENCY}")
                self.lbl_change.setStyleSheet(
                    f"color:{ACCENT};font-weight:bold;font-size:14px;background:transparent;"
                )
                self.cash_input.setFocus()
                return
            self.result_data = {
                "method": "cash",
                "cash_given": given,
                "change_due": change,
            }
        else:
            self.result_data = {"method": "card"}
        self.accept()