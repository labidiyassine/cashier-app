from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

# Palette (match app)
ACCENT     = "#E8445A"
CARD_BG    = "#FFFFFF"
PAGE_BG    = "#F4F6FB"
TEXT_PRI   = "#1A1C2A"
TEXT_SEC   = "#888CA0"
BORDER     = "#E8EAF0"


class StyledMessageDialog(QDialog):
    def __init__(self, title, message, parent=None, kind="info", buttons=("ok",)):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setStyleSheet(f"QDialog{{background:{CARD_BG};}}")
        self.setFixedWidth(420)
        self._result = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)

        header = QLabel(title)
        header.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        header.setStyleSheet(f"color:{TEXT_PRI};background:transparent;")
        layout.addWidget(header)

        msg = QLabel(message)
        msg.setWordWrap(True)
        msg.setFont(QFont("Arial", 12))
        msg.setStyleSheet(f"color:{TEXT_SEC};background:transparent;")
        layout.addWidget(msg)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        for b in buttons:
            btn = QPushButton(b.capitalize())
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(36)
            btn.setFont(QFont("Arial", 12))
            if b in ("ok", "yes"):
                btn.setStyleSheet(
                    f"QPushButton{{background:{ACCENT};color:white;border:none;border-radius:8px;padding:0 14px;}}"
                    f"QPushButton:hover{{background:#D03550;}}"
                )
            else:
                btn.setStyleSheet(
                    f"QPushButton{{background:transparent;color:{TEXT_PRI};border:1px solid {BORDER};border-radius:8px;padding:0 12px;}}"
                    f"QPushButton:hover{{background:{PAGE_BG};}}"
                )
            btn.clicked.connect(lambda _, name=b: self._on_click(name))
            btn_row.addWidget(btn)

        layout.addLayout(btn_row)

    def _on_click(self, name):
        self._result = name
        self.accept()

    def result(self):
        return self._result


def information(parent, title, message):
    d = StyledMessageDialog(title, message, parent=parent, kind="info", buttons=("ok",))
    d.exec()


def warning(parent, title, message):
    d = StyledMessageDialog(title, message, parent=parent, kind="warning", buttons=("ok",))
    d.exec()


def critical(parent, title, message):
    d = StyledMessageDialog(title, message, parent=parent, kind="critical", buttons=("ok",))
    d.exec()


def question(parent, title, message):
    d = StyledMessageDialog(title, message, parent=parent, kind="question", buttons=("yes", "no"))
    d.exec()
    return d.result() == "yes"
