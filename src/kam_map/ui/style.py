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
