"""
Theme and scaling manager for PySide6 UI.
Provides application-wide theming, dynamic font scaling, and color palettes.
"""

from PySide6.QtCore import Qt, QObject, QEvent, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QComboBox, QLabel

from database.database import get_app_setting, set_app_setting
from ui.styles.theme_generator import generate_stylesheet
from ui.styles.colors import LightPalette, DarkPalette


class UnicodeComboArrowManager(QObject):
    """Adds a Unicode ▼ overlay to every QComboBox without external files."""

    ARROW_NAME = "__satms_combo_arrow"

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.mode = "Light"
        self.app.installEventFilter(self)

    def _color(self):
        return DarkPalette.TEXT_MUTED if self.mode == "Dark" else LightPalette.TEXT_MUTED

    def _attach(self, combo):
        if not isinstance(combo, QComboBox):
            return

        arrow = combo.findChild(QLabel, self.ARROW_NAME)
        if arrow is None:
            arrow = QLabel(combo)
            arrow.setObjectName(self.ARROW_NAME)
            arrow.setAttribute(Qt.WA_TransparentForMouseEvents, True)
            arrow.setAlignment(Qt.AlignCenter)
            arrow.setText("▼")

        font = QFont("Segoe UI Symbol")
        font.setPointSize(max(8, int(combo.font().pointSize() * 0.9)))
        font.setBold(False)
        arrow.setFont(font)
        arrow.setStyleSheet(
            f"QLabel#{self.ARROW_NAME} {{"
            f"color: {self._color()};"
            "background: transparent;"
            "border: none;"
            "padding: 0px;"
            "margin: 0px;"
            "}"
        )
        arrow.show()
        arrow.raise_()
        self._position(combo)

    def _position(self, combo):
        arrow = combo.findChild(QLabel, self.ARROW_NAME)
        if arrow is None:
            return

        # Match the right-side rectangular dropdown area.
        width = max(28, min(38, combo.height() + 2))
        width = min(width, max(20, combo.width() - 2))
        x = combo.width() - width - 1
        y = 1
        h = max(1, combo.height() - 2)
        arrow.setGeometry(x, y, width, h)
        arrow.raise_()

    def refresh_all(self, mode=None):
        if mode in ("Light", "Dark"):
            self.mode = mode
        for widget in self.app.allWidgets():
            if isinstance(widget, QComboBox):
                self._attach(widget)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.ChildAdded:
            child = event.child()
            if isinstance(child, QComboBox):
                QTimer.singleShot(0, lambda c=child: self._attach(c))

        if isinstance(obj, QComboBox):
            if event.type() in (
                QEvent.Resize,
                QEvent.Show,
                QEvent.StyleChange,
                QEvent.PaletteChange,
                QEvent.FontChange,
            ):
                QTimer.singleShot(0, lambda c=obj: self._attach(c))

        return super().eventFilter(obj, event)


def get_current_theme_mode() -> str:
    """Returns the effective theme mode ('Light' or 'Dark')."""
    mode = get_app_setting("appearance_mode", "Light")
    if mode == "System":
        try:
            import darkdetect
            return "Dark" if darkdetect.isDark() else "Light"
        except Exception:
            return "Light"
    return mode if mode in ["Light", "Dark"] else "Light"


def get_active_palette():
    """Returns the current active Palette class (LightPalette or DarkPalette)."""
    return DarkPalette if get_current_theme_mode() == "Dark" else LightPalette


def get_current_scale_factor() -> float:
    """Returns the current UI scale factor as a float (e.g. 1.0 for 100%)."""
    scale_str = get_app_setting("ui_scaling", "100%")
    try:
        return float(scale_str.replace("%", "").strip()) / 100.0
    except Exception:
        return 1.0


def apply_theme(app: QApplication = None, mode: str = None, scale_str: str = None):
    """Apply the specified or saved theme and scale factor to the application."""
    if app is None:
        app = QApplication.instance()
        if app is None:
            return

    if mode is None:
        effective_mode = get_current_theme_mode()
    elif mode == "System":
        try:
            import darkdetect
            effective_mode = "Dark" if darkdetect.isDark() else "Light"
        except Exception:
            effective_mode = "Light"
    else:
        effective_mode = mode

    if scale_str is not None:
        try:
            scale_factor = float(scale_str.replace("%", "").strip()) / 100.0
        except Exception:
            scale_factor = get_current_scale_factor()
    else:
        scale_factor = get_current_scale_factor()

    qss = generate_stylesheet(mode=effective_mode, scale_factor=scale_factor)
    app.setStyleSheet(qss)

    base_size = max(9, int(10 * scale_factor))
    font = app.font()
    font.setPointSize(base_size)
    app.setFont(font)

    # Keep one manager for the whole application.
    manager = getattr(app, "_satms_combo_arrow_manager", None)
    if manager is None:
        manager = UnicodeComboArrowManager(app)
        app._satms_combo_arrow_manager = manager

    manager.mode = effective_mode
    manager.refresh_all(effective_mode)


def apply_scaling(app: QApplication = None, scale_str: str = None):
    """Update UI scaling and regenerate stylesheets."""
    apply_theme(app=app, scale_str=scale_str)
