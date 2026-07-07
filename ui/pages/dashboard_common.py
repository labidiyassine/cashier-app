from PyQt6.QtWidgets import QFrame, QLabel, QTableWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtGui import QFont, QColor, QBrush
from PyQt6.QtCore import Qt

from config.settings import CURRENCY

ACCENT = "#E8445A"
CARD_BG = "#FFFFFF"
PAGE_BG = "#F4F6FB"
TEXT_PRI = "#1A1C2A"
TEXT_SEC = "#888CA0"
BORDER = "#E8EAF0"


def lbl(text, size=13, bold=False, color=TEXT_PRI):
    widget = QLabel(text)
    font = QFont("Arial", size)
    font.setBold(bold)
    widget.setFont(font)
    widget.setStyleSheet(f"color:{color};background:transparent;")
    return widget


def hline():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(f"color:{BORDER};")
    return line


def metric_card(title, value, color=TEXT_PRI):
    card = QFrame()
    card.setStyleSheet(
        f"QFrame{{background:{CARD_BG};border:1px solid {BORDER};border-radius:12px;}}"
    )
    layout = card.layout()
    if layout is None:
        from PyQt6.QtWidgets import QVBoxLayout

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(4)
    layout.addWidget(lbl(title, 11, color=TEXT_SEC))
    value_label = QLabel(value)
    value_label.setFont(QFont("Arial", 22, QFont.Weight.Medium))
    value_label.setStyleSheet(f"color:{color};background:transparent;")
    layout.addWidget(value_label)
    return card


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setStretchLastSection(True)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setStyleSheet(
        f"""
        QTableWidget {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-radius: 12px;
            gridline-color: {BORDER};
            color: {TEXT_PRI};
        }}
        QHeaderView::section {{
            background: {PAGE_BG};
            color: {TEXT_SEC};
            border: none;
            border-bottom: 1px solid {BORDER};
            padding: 8px 10px;
            font-weight: 600;
        }}
        QTableWidget::item {{
            padding: 8px 10px;
        }}
        QTableWidget::item:selected {{
            background: #FFF0F3;
            color: {TEXT_PRI};
        }}
        """
    )
    return table


def money(amount):
    return f"{float(amount):.3f} {CURRENCY}"


def make_text_item(text, color=None, bold=False):
    item = QTableWidgetItem(text)
    if color:
        item.setForeground(QBrush(QColor(color)))
    if bold:
        font = item.font()
        font.setBold(True)
        item.setFont(font)
    return item
