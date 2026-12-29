"""Small dialogs: text box, person (KAM), area picker, help."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)

from ..geodata import Area
from ..i18n import tr
from ..settings import TextBox
from .widgets import Swatch


def pick_color(parent, color: str, lang: str) -> str | None:
    c = QColorDialog.getColor(QColor(color), parent, tr("dlg.color", lang))
    return c.name() if c.isValid() else None


class TextBoxDialog(QDialog):
    """Create or edit an extra text on the map. ``deleted`` is True if the user removed it."""

    def __init__(self, parent, lang: str, box: TextBox | None = None):
        super().__init__(parent)
        self.lang = lang
        self.deleted = False
        self.setWindowTitle(tr("dlg.text.title_edit" if box else "dlg.text.title_new", lang))
        self.setMinimumWidth(440)
        box = box or TextBox(text="", x=0.5, y=0.5)
        self.box = box
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.text = QTextEdit(box.text)
        self.text.setFixedHeight(90)
        self.text.setPlaceholderText(tr("dlg.text.placeholder", lang))
        form.addRow(tr("dlg.text.text", lang), self.text)
        self.size = QSpinBox()
        self.size.setRange(6, 120)
        self.size.setValue(int(box.size))
        form.addRow(tr("dlg.text.size", lang), self.size)
        row = QHBoxLayout()
        self.swatch = Swatch(box.color)
        self.swatch.clicked.connect(self._color)
        row.addWidget(self.swatch)
        row.addStretch()
        form.addRow(tr("dlg.text.color", lang), row)
        self.bold = QCheckBox(tr("dlg.text.bold", lang))
        self.bold.setChecked(box.bold)
        form.addRow("", self.bold)
        lay.addLayout(form)
        if box.text:
            hint = QLabel(tr("dlg.text.drag_hint", lang))
            hint.setObjectName("muted")
            hint.setWordWrap(True)
            lay.addWidget(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok", lang))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("btn.cancel", lang))
        if box.text:
            delete = QPushButton(tr("dlg.text.delete", lang))
            delete.clicked.connect(self._delete)
            buttons.addButton(delete, QDialogButtonBox.ButtonRole.DestructiveRole)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _color(self) -> None:
        c = pick_color(self, self.swatch.color, self.lang)
        if c:
            self.swatch.set_color(c)

    def _delete(self) -> None:
        self.deleted = True
        self.accept()

    def result_box(self) -> TextBox:
        return TextBox(text=self.text.toPlainText().strip(), x=self.box.x, y=self.box.y,
                       size=float(self.size.value()), color=self.swatch.color, bold=self.bold.isChecked())


class PersonDialog(QDialog):
    """Colour, legend name and legend text of one KAM."""

    def __init__(self, parent, lang: str, kam: str, color: str, name: str, text: str, auto_text: str):
        super().__init__(parent)
        self.lang = lang
        self.setWindowTitle(tr("dlg.person.title", lang, name=kam))
        self.setMinimumWidth(480)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        row = QHBoxLayout()
        self.swatch = Swatch(color, (48, 32))
        self.swatch.clicked.connect(self._color)
        row.addWidget(self.swatch)
        row.addWidget(QLabel(tr("dlg.person.click_color", lang)))
        row.addStretch()
        form.addRow(tr("dlg.person.color", lang), row)
        self.name = QLineEdit(name)
        self.name.setPlaceholderText(kam)
        form.addRow(tr("dlg.person.name", lang), self.name)
        self.text = QTextEdit(text)
        self.text.setPlaceholderText(auto_text)
        self.text.setFixedHeight(80)
        form.addRow(tr("dlg.person.text", lang), self.text)
        lay.addLayout(form)
        hint = QLabel(tr("dlg.person.hint", lang))
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok", lang))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("btn.cancel", lang))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _color(self) -> None:
        c = pick_color(self, self.swatch.color, self.lang)
        if c:
            self.swatch.set_color(c)

    def values(self) -> tuple[str, str, str]:
        return self.swatch.color, self.name.text().strip(), self.text.toPlainText().strip()


class AreaPickerDialog(QDialog):
    """Searchable list of every area, for rows whose name was not recognised."""

    def __init__(self, parent, lang: str, areas: list[Area], value: str):
        super().__init__(parent)
        self.setWindowTitle(tr("dlg.pick.title", lang))
        self.resize(460, 560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("dlg.pick.text", lang, value=value)))
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("dlg.pick.search", lang))
        lay.addWidget(self.search)
        self.list = QListWidget()
        for a in sorted(areas, key=lambda a: (not a.is_district, a.district or 0, a.name)):
            text = f"Budapest {a.name}" if a.is_district else f"{a.name}  ·  {a.county}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, a.id)
            self.list.addItem(item)
        lay.addWidget(self.list)
        self.search.textChanged.connect(self._filter)
        self.list.itemDoubleClicked.connect(lambda _: self.accept())
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok", lang))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("btn.cancel", lang))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def _filter(self, text: str) -> None:
        from ..names import fold

        f = fold(text)
        for i in range(self.list.count()):
            item = self.list.item(i)
            item.setHidden(bool(f) and f not in fold(item.text()))

    def chosen(self) -> str | None:
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item and not item.isHidden() else None


class HelpDialog(QDialog):
    def __init__(self, parent, lang: str):
        super().__init__(parent)
        self.setWindowTitle(tr("help.title", lang))
        self.setMinimumWidth(620)
        lay = QVBoxLayout(self)
        text = QLabel(tr("help.body", lang))
        text.setWordWrap(True)
        text.setTextFormat(Qt.TextFormat.RichText)
        text.setOpenExternalLinks(True)
        text.setStyleSheet("font-size:15px; line-height:150%;")
        lay.addWidget(text)
        from .. import version_label

        ver = QLabel(tr("app.version", lang, version=version_label(lang)))
        ver.setObjectName("muted")
        lay.addWidget(ver)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok", lang))
        buttons.accepted.connect(self.accept)
        lay.addWidget(buttons)
