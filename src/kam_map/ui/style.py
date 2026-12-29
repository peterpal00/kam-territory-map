"""Qt style sheet: large, friendly controls with clear contrast."""

BLUE = "#0B5CB5"

CSS = """
QMainWindow, QWidget#root { background: #F6F7F9; }
QWidget { color: #1B1F24; font-size: 15px; }
QLabel { background: transparent; }
QFrame#card { background: white; border: 1px solid #E1E4E8; border-radius: 14px; }
QLabel#h1 { font-size: 26px; font-weight: 800; }
QLabel#h2 { font-size: 18px; font-weight: 800; }
QLabel#h3 { font-size: 15px; font-weight: 800; margin-top: 6px; }
QLabel#muted { color: #5B6470; }
QLabel#hint { color: #11621C; font-size: 13px; }
QLabel#hintwarn { color: #8A4B00; font-size: 13px; font-weight: 600; }
QFrame#drop { background: #EEF5FF; border: 3px dashed #4A90E2; border-radius: 18px; }
QFrame#drop[hover="true"] { background: #DCEBFF; border-color: #0B5CB5; }
QPushButton { background: white; color: #0B5CB5; border: 2px solid #0B5CB5; border-radius: 10px;
              padding: 8px 18px; font-size: 15px; font-weight: 700; }
QPushButton:hover { background: #EEF5FF; }
QPushButton:disabled { color: #9AA1AB; border-color: #C9CED6; background: #F0F2F5; }
QPushButton#primary { background: #0B5CB5; color: white; border: none; padding: 12px 26px; font-size: 17px; }
QPushButton#primary:hover { background: #094C96; }
QPushButton#primary:disabled { background: #9DB8D9; color: #EEF3F9; }
QPushButton#link { border: none; background: transparent; color: #0B5CB5; padding: 2px 4px;
                   text-decoration: underline; font-weight: 600; }
QPushButton#swatch { border: 2px solid #FFFFFF; border-radius: 6px; padding: 0; }
QLabel#ok { background: #E7F6EA; color: #11621C; border-radius: 10px; padding: 10px 14px; font-weight: 600; }
QLabel#warn { background: #FFF4E0; color: #8A4B00; border-radius: 10px; padding: 10px 14px; font-weight: 600; }
QLabel#info { background: #EEF2F7; color: #34495E; border-radius: 10px; padding: 10px 14px; font-weight: 600; }
QLabel#error { background: #FDECEC; color: #9B1C1C; border-radius: 10px; padding: 12px 16px; font-weight: 600; }
QFrame#changes { background: #FFF0F6; border: 2px dashed #E0006B; border-radius: 10px; }
QComboBox, QLineEdit, QSpinBox { background: white; border: 2px solid #C9CED6; border-radius: 8px;
                                 padding: 6px 10px; font-size: 15px; min-height: 22px; }
QComboBox:focus, QLineEdit:focus { border-color: #0B5CB5; }
QTableWidget, QListWidget { background: white; border: 1px solid #E1E4E8; border-radius: 8px;
                            gridline-color: #EEF0F3; }
QHeaderView::section { background: #F0F2F5; border: none; padding: 6px; font-weight: 700; }
QCheckBox { spacing: 8px; }
QTabBar::tab { padding: 10px 18px; font-weight: 700; background: #EEF0F3; border-radius: 8px; margin-right: 6px; }
QTabBar::tab:selected { background: #0B5CB5; color: white; }
QTabWidget::pane { border: none; }
QScrollArea { border: none; background: transparent; }
QToolTip { background: #1B1F24; color: white; border: none; padding: 6px; }
"""


# The app always uses its own light look. Without this, macOS / Windows dark mode paints
# drop-down lists, dialogs and menus dark while our style sheet keeps the text dark too,
# which makes them unreadable.
LIGHT = {
    "Window": "#F6F7F9", "WindowText": "#1B1F24", "Base": "#FFFFFF", "AlternateBase": "#F3F5F8",
    "Text": "#1B1F24", "Button": "#FFFFFF", "ButtonText": "#1B1F24", "BrightText": "#FFFFFF",
    "Highlight": "#0B5CB5", "HighlightedText": "#FFFFFF", "ToolTipBase": "#1B1F24", "ToolTipText": "#FFFFFF",
    "PlaceholderText": "#8A929C", "Link": "#0B5CB5", "Light": "#FFFFFF", "Midlight": "#E1E4E8",
    "Mid": "#C9CED6", "Dark": "#9AA1AB", "Shadow": "#6B7280",
}
DISABLED_TEXT = "#9AA1AB"

POPUP_CSS = """
QComboBox QAbstractItemView { background: white; color: #1B1F24; border: 1px solid #C9CED6;
                              selection-background-color: #0B5CB5; selection-color: white; outline: 0; }
QMenu { background: white; color: #1B1F24; border: 1px solid #C9CED6; padding: 4px; }
QMenu::item { padding: 6px 22px 6px 22px; }
QMenu::item:selected { background: #0B5CB5; color: white; }
QMenu::item:disabled { color: #5B6470; }
QDialog, QMessageBox, QColorDialog, QInputDialog, QFileDialog { background: #F6F7F9; color: #1B1F24; }
QTextEdit, QPlainTextEdit { background: white; color: #1B1F24; border: 2px solid #C9CED6; border-radius: 8px; }
QToolTip { background: #1B1F24; color: white; border: none; padding: 6px; }
"""



def light_palette():
    from PySide6.QtGui import QColor, QPalette

    pal = QPalette()
    for role, color in LIGHT.items():
        pal.setColor(getattr(QPalette.ColorRole, role), QColor(color))
    for role in ("WindowText", "Text", "ButtonText"):
        pal.setColor(QPalette.ColorGroup.Disabled, getattr(QPalette.ColorRole, role), QColor(DISABLED_TEXT))
    return pal


class _HandCursor:
    """Every button, drop-down, check box and tab shows the pointing hand, also in dialogs."""

    def __init__(self):
        from PySide6.QtCore import QEvent, QObject, Qt

        class Filter(QObject):
            def eventFilter(self, obj, event):  # noqa: N802 - Qt API
                if event.type() == QEvent.Type.Polish and obj.isWidgetType() and obj.inherits("QComboBox"):
                    # a long item must never make a drop-down wider than its column (it would be cut off)
                    if obj.sizeAdjustPolicy() == obj.SizeAdjustPolicy.AdjustToContentsOnFirstShow:
                        obj.setSizeAdjustPolicy(obj.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                        obj.setMinimumContentsLength(12)
                if event.type() in (QEvent.Type.Polish, QEvent.Type.Show) and obj.isWidgetType():
                    if obj.inherits("QAbstractButton") or obj.inherits("QComboBox") or obj.inherits("QTabBar"):
                        if not obj.testAttribute(Qt.WidgetAttribute.WA_SetCursor):
                            obj.setCursor(Qt.CursorShape.PointingHandCursor)
                return False

        self.filter = Filter()


_hand: _HandCursor | None = None


def apply_theme(app) -> None:
    """Light Fusion look on every system, readable pop-ups, hand cursor on everything clickable."""
    global _hand
    if app.property("kam_theme"):
        return
    app.setStyle("Fusion")
    app.setPalette(light_palette())
    app.setStyleSheet(POPUP_CSS)
    _hand = _HandCursor()
    app.installEventFilter(_hand.filter)
    app.setProperty("kam_theme", True)


def combo_arrow_css() -> str:
    """A clean drop-down arrow (Fusion draws a dark box there once borders are styled)."""
    from importlib import resources

    path = str(resources.files("kam_map").joinpath("data/chevron.svg")).replace("\\", "/")
    return (
        "QComboBox { padding-right: 30px; }"
        "QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 28px;"
        " border: none; background: transparent; }"
        f"QComboBox::down-arrow {{ image: url('{path}'); width: 12px; height: 8px; }}"
    )
