from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QRadioButton,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QDoubleValidator
from config.settings import CURRENCY


class PaymentDialog(QDialog):

    def __init__(self, total, parent=None):
        super().__init__(parent)
        self.total = total
        self.result_data = {}
        self.setWindowTitle("Payment")
        self.setFixedWidth(360)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        # Total
        lbl = QLabel(f"Amount due:  {self.total:.3f} {CURRENCY}")
        lbl.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)

        # Method
        method_row = QHBoxLayout()
        self.btn_cash = QRadioButton("Cash")
        self.btn_card = QRadioButton("Card")
        self.btn_cash.setChecked(True)
        self.btn_cash.toggled.connect(self._toggle_method)
        method_row.addWidget(self.btn_cash)
        method_row.addWidget(self.btn_card)
        layout.addLayout(method_row)

        # Cash input
        self.lbl_cash = QLabel("Cash given:")
        self.cash_input = QLineEdit()
        self.cash_input.setPlaceholderText(f"{self.total:.3f}")
        self.cash_input.setValidator(QDoubleValidator(0, 999999, 3))
        self.cash_input.setFixedHeight(40)
        self.cash_input.textChanged.connect(self._calc_change)
        self.lbl_change = QLabel("Change:  —")
        self.lbl_change.setFont(QFont("Arial", 13))

        layout.addWidget(self.lbl_cash)
        layout.addWidget(self.cash_input)
        layout.addWidget(self.lbl_change)

        # Buttons
        btn_row = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        self.btn_confirm = QPushButton("Confirm Payment")
        self.btn_confirm.setFixedHeight(44)
        self.btn_confirm.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.btn_confirm.clicked.connect(self._confirm)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(self.btn_confirm)
        layout.addLayout(btn_row)

    def _toggle_method(self, cash_selected):
        for w in [self.lbl_cash, self.cash_input, self.lbl_change]:
            w.setVisible(cash_selected)

    def _calc_change(self):
        try:
            given = float(self.cash_input.text())
            change = round(given - self.total, 3)
            if change >= 0:
                self.lbl_change.setText(f"Change:  {change:.3f} {CURRENCY}")
                self.lbl_change.setStyleSheet("color: green; font-weight: bold;")
            else:
                self.lbl_change.setText(f"Short:  {abs(change):.3f} {CURRENCY}")
                self.lbl_change.setStyleSheet("color: red;")
        except ValueError:
            self.lbl_change.setText("Change:  —")
            self.lbl_change.setStyleSheet("")

    def _confirm(self):
        if self.btn_cash.isChecked():
            try:
                given = float(self.cash_input.text() or self.total)
            except ValueError:
                given = self.total
            change = round(given - self.total, 3)
            if change < 0:
                self.lbl_change.setText("Not enough cash!")
                self.lbl_change.setStyleSheet("color: red; font-weight: bold;")
                return
            self.result_data = {
                "method": "cash",
                "cash_given": given,
                "change_due": change,
            }
        else:
            self.result_data = {"method": "card"}
        self.accept()