import sys
from PyQt6.QtWidgets import QApplication
from ui.dialogs.styled_message import critical as styled_critical
import core.db as db
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    try:
        db.init()
    except Exception as e:
        styled_critical(
            None,
            "Database Error",
            f"Could not connect to PostgreSQL:\n\n{e}\n\n"
            "Check config/settings.py and make sure PostgreSQL is running.",
        )
        sys.exit(1)

    window = MainWindow(business_id=1, cashier_id=1)
    window.show()

    exit_code = app.exec()
    db.close()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()