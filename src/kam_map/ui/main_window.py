"""Main window: header, step indicator and the three pages."""

from __future__ import annotations

from importlib import resources

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import settings, version_label
from ..i18n import tr
from ..reader import ReadError
from ..state import AppState
from .dialogs import HelpDialog
from .pages import CheckPage, FilePage, MapPage
from .style import CSS, apply_theme, combo_arrow_css
from .widgets import Stepper, label


class MainWindow(QMainWindow):
    def __init__(self, state: AppState, icon: QIcon | None = None):
        super().__init__()
        self.state = state
        if icon:
            self.setWindowIcon(icon)
        self.resize(1320, 860)
        self.setMinimumSize(1100, 720)
        apply_theme(QApplication.instance())
        self.setStyleSheet(CSS + combo_arrow_css())
        self.setAcceptDrops(True)
        self._build(0)

    # ---------------------------------------------------------------- layout
    def _build(self, page: int) -> None:
        lang = self.state.lang
        self.setWindowTitle(f"{tr('app.name', lang)}  {version_label(lang)}")
        root = QWidget()
        root.setObjectName("root")
        lay = QVBoxLayout(root)
        lay.setContentsMargins(28, 20, 28, 20)
        lay.setSpacing(14)
        head = QHBoxLayout()
        logo = QLabel()
        icon_path = resources.files("kam_map").joinpath("data/icon.png")
        logo.setPixmap(QPixmap(str(icon_path)).scaled(34, 34, Qt.AspectRatioMode.KeepAspectRatio,
                                                      Qt.TransformationMode.SmoothTransformation))
        head.addWidget(logo)
        title = label(tr("app.name", lang), "h1")
        title.setMinimumWidth(title.sizeHint().width())
        head.addWidget(title)
        self.version_label = label(tr("app.version", lang, version=version_label(lang)), "muted")
        self.version_label.setStyleSheet("font-size:12px; margin-left:10px; margin-top:8px;")
        self.version_label.setMinimumWidth(self.version_label.sizeHint().width())
        head.addWidget(self.version_label)
        head.addStretch()
        self.lang_box = QComboBox()
        self.lang_box.addItem("🇭🇺  Magyar", "hu")
        self.lang_box.addItem("🇬🇧  English", "en")
        self.lang_box.setCurrentIndex(0 if lang == "hu" else 1)
        self.lang_box.activated.connect(self._language_changed)
        head.addWidget(self.lang_box)
        help_btn = QPushButton("?  " + tr("btn.help", lang))
        help_btn.clicked.connect(lambda: HelpDialog(self, self.state.lang).exec())
        head.addWidget(help_btn)
        lay.addLayout(head)
        self.stepper = Stepper(lang)
        self.stepper.step_clicked.connect(self.go)
        lay.addWidget(self.stepper)

        self.stack = QStackedWidget()
        self.file_page = FilePage(self.state)
        self.check_page = CheckPage(self.state)
        self.map_page = MapPage(self.state)
        for p in (self.file_page, self.check_page, self.map_page):
            self.stack.addWidget(p)
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.file_page.file_chosen.connect(self.open_file)
        self.check_page.back.connect(lambda: self.go(0))
        self.check_page.forward.connect(lambda: self.go(2))
        self.check_page.changed.connect(self.persist)
        self.check_page.open_file.connect(self.open_file)
        self.check_page.changed.connect(lambda: self.stepper.set_active(self.stack.currentIndex(), self.reachable()))
        self.map_page.back.connect(lambda: self.go(1))
        self.map_page.changed.connect(self.persist)
        if page and self.state.book:
            self.go(page)
        else:
            self.go(0)

    def go(self, page: int) -> None:
        page = min(page, self.reachable())
        if page == 1:
            self.check_page.refresh()
        elif page == 2:
            self.map_page.refresh()
        self.stack.setCurrentIndex(page)
        self.stepper.set_active(page, self.reachable())

    def reachable(self) -> int:
        """The furthest step the user can open now."""
        if not self.state.book:
            return 0
        return 2 if self.state.assignment() else 1

    def _language_changed(self) -> None:
        self.state.settings.language = self.lang_box.currentData()
        self.persist()
        self._build(self.stack.currentIndex())

    # ---------------------------------------------------------------- actions
    def open_file(self, path: str) -> None:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.state.load_file(path)
        except ReadError as err:
            QApplication.restoreOverrideCursor()
            self.go(0)
            self.file_page.show_error(err)
            return
        QApplication.restoreOverrideCursor()
        self.persist()
        self.go(1)

    def persist(self) -> None:
        try:
            settings.save(self.state.settings)
        except OSError:
            pass  # never crash because the settings folder is not writable

    # Dropping a file anywhere on the window works, not only on the drop zone.
    def dragEnterEvent(self, event) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802
        urls = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if urls:
            self.open_file(urls[0])

    def closeEvent(self, event) -> None:  # noqa: N802
        self.persist()
        super().closeEvent(event)
