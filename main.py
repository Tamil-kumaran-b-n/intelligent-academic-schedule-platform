"""
Application Entry Point (PySide6).
Intelligent Academic Schedule Platform .
"""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
import os
from database.database import create_tables
from ui.login import LoginWindow
from ui.dashboard import Dashboard
from ui.theme import apply_theme, apply_scaling


def resource_path(relative_path):
    """Resolve bundled resources in both source and PyInstaller builds."""
    base_path = getattr(
        sys,
        "_MEIPASS",
        os.path.dirname(os.path.abspath(__file__)),
    )
    return os.path.join(base_path, relative_path)

# Global reference to hold main windows
active_dashboard = None
active_login = None


def open_dashboard(login_win=None, current_user=None):
    global active_dashboard, active_login
    if login_win is not None:
        login_win.close()

    active_dashboard = Dashboard(current_user=current_user)
    active_dashboard.show()


def main():
    global active_login
    # Create database tables & seed initial data
    create_tables()

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Intelligent Academic Schedule Platform")
    app.setWindowIcon(QIcon(resource_path("Intelligent_Academic_Schedule_Icon.ico")))

    # Apply saved appearance mode & scaling
    apply_theme(app)
    apply_scaling(app)

    # Start login screen
    active_login = LoginWindow(
        on_login_success=open_dashboard
    )
    active_login.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()