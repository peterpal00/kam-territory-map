"""The three steps of the app: choose file, check data, map & save."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from ..export_list import write_updated_list
from ..geodata import Area
from ..i18n import tr
from ..matching import Issue, IssueKind
from ..names import fold
from ..reader import ReadError
from ..render import EXPORT_FORMATS, legend_body, render, save
from ..settings import TextBox
from ..state import GREY, LEAVE_GREY, AppState
from .dialogs import AreaPickerDialog, PersonDialog, TextBoxDialog, pick_color
from .widgets import DropZone, MapView, Swatch, card, label


def area_title(a: Area, lang: str) -> str:
    return f"Budapest {a.name}" if a.is_district else a.name


def default_folder() -> Path:
    """Where save dialogs start the first time: the Desktop, which everybody can find."""
    desk = Path.home() / "Desktop"
    return desk if desk.is_dir() else Path.home()


def color_icon(color: str) -> QIcon:
    pm = QPixmap(16, 16)
    pm.fill(QColor(color))
    return QIcon(pm)


# =============================================================================== step 1


class FilePage(QWidget):
    file_chosen = Signal(str)

    def __init__(self, state: AppState):
        super().__init__()
        self.state = state
        lang = state.lang
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        self.error = label("", "error", wrap=True)
        self.error.hide()
        lay.addWidget(self.error)
        self.drop = DropZone(lang, state.settings.last_dir)
        self.drop.file_dropped.connect(self.file_chosen)
        lay.addWidget(self.drop, 1)
        recent = [p for p in state.settings.recent_files if Path(p).exists()]
        if recent:
            f, fl = card()
            row = QHBoxLayout()
            row.addWidget(label(f"<b>{tr('file.recent', lang)}</b>"))
            for p in recent[:3]:
                b = QPushButton("🕘 " + Path(p).name)
                b.setObjectName("link")
                b.setToolTip(p)
                b.clicked.connect(lambda _=False, p=p: self.file_chosen.emit(p))
                row.addWidget(b)
            row.addStretch()
            fl.addLayout(row)
            lay.addWidget(f)

    def show_error(self, err: ReadError | str) -> None:
        lang = self.state.lang
        if isinstance(err, ReadError):
            text = tr(f"error.{err.code}", lang, detail=err.detail)
        else:
            text = err
        self.error.setText("⚠️  " + text)
        self.error.show()


# =============================================================================== step 2

SKIP = ("skip", None)


class CheckPage(QWidget):
    back = Signal()
    forward = Signal()
    changed = Signal()
    open_file = Signal(str)

    def __init__(self, state: AppState):
        super().__init__()
        self.state = state
        lang = state.lang
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.setSpacing(18)

        # ---------------- left: file, sheet, columns, summary
        left, lv = card()
        self.file_label = label("", "h2", wrap=True)
        lv.addWidget(self.file_label)
        lv.addWidget(label(tr("check.sheet", lang), "h3"))
        self.sheet_box = QComboBox()
        lv.addWidget(self.sheet_box)
        lv.addWidget(label(tr("check.region_col", lang), "h3"))
        self.region_box = QComboBox()
        lv.addWidget(self.region_box)
        self.region_hint = label("", "hint")
        lv.addWidget(self.region_hint)
        lv.addWidget(label(tr("check.kam_col", lang), "h3"))
        self.kam_box = QComboBox()
        lv.addWidget(self.kam_box)
        self.kam_hint = label("", "hint")
        lv.addWidget(self.kam_hint)
        lv.addWidget(label(tr("check.scheme", lang), "h3"))
        self.scheme_box = QComboBox()
        lv.addWidget(self.scheme_box)
        lv.addSpacing(6)
        self.ok_label = label("", "ok", wrap=True)
        self.warn_label = label("", "warn", wrap=True)
        self.info_label = label("", "info", wrap=True)
        for w in (self.ok_label, self.warn_label, self.info_label):
            lv.addWidget(w)
        # What to do with official areas that are not in the file (shown when there are any)
        self.list_box = QFrame()
        self.list_box.setObjectName("listbox")
        self.list_box.setStyleSheet("QFrame#listbox { background:#FFF4E0; border-radius:10px; }")
        bl = QVBoxLayout(self.list_box)
        bl.setContentsMargins(14, 10, 14, 12)
        bl.setSpacing(6)
        self.list_title = label("", wrap=True)
        self.list_title.setStyleSheet("color:#8A4B00; font-weight:800;")
        self.list_text = label("", wrap=True)
        self.list_text.setStyleSheet("color:#5A3A00;")
        bl.addWidget(self.list_title)
        bl.addWidget(self.list_text)
        self.mode_official = QRadioButton(tr("check.mode.official", lang))
        self.mode_neighbour = QRadioButton(tr("check.mode.neighbour", lang))
        for rb in (self.mode_official, self.mode_neighbour):
            rb.setStyleSheet("color:#1B1F24; font-weight:600;")
            bl.addWidget(rb)
        self.mode_official.toggled.connect(lambda on: on and self._mode("official"))
        self.mode_neighbour.toggled.connect(lambda on: on and self._mode("neighbour"))
        self.update_btn = QPushButton("⬇ " + tr("check.update_list", lang))
        self.update_btn.clicked.connect(self._save_updated_list)
        bl.addWidget(self.update_btn)
        self.update_hint = label("", wrap=True)
        self.update_hint.setStyleSheet("color:#5A3A00; font-size:13px;")
        bl.addWidget(self.update_hint)
        lv.addWidget(self.list_box)
        lv.addStretch()
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setWidget(left)
        self.left_scroll, self.left_card = left_scroll, left
        row.addWidget(left_scroll, 2)

        # ---------------- right: tabs with problems, grey areas, preview
        right, rv = card()
        self.tabs = QTabWidget()
        rv.addWidget(self.tabs)
        # problems
        prob = QWidget()
        pl = QVBoxLayout(prob)
        pl.setContentsMargins(0, 8, 0, 0)
        pl.addWidget(label(tr("check.problems.help", lang), "muted", wrap=True))
        self.issue_table = QTableWidget(0, 5)
        self.issue_table.setHorizontalHeaderLabels([tr(f"check.col.{c}", lang) for c in
                                                    ("row", "value", "kam", "problem", "action")])
        self._setup_table(self.issue_table)
        ih = self.issue_table.horizontalHeader()
        ih.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)  # the reason wraps
        ih.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)  # the choice stays readable
        self.issue_table.setColumnWidth(4, 290)
        pl.addWidget(self.issue_table)
        self.accept_all = QPushButton(tr("check.accept_all", lang))
        self.accept_all.clicked.connect(self._accept_all)
        pl.addWidget(self.accept_all, alignment=Qt.AlignmentFlag.AlignLeft)
        self.tabs.addTab(prob, "")
        # grey areas
        grey = QWidget()
        gl = QVBoxLayout(grey)
        gl.setContentsMargins(0, 8, 0, 0)
        self.grey_help = label("", "muted", wrap=True)
        gl.addWidget(self.grey_help)
        self.grey_table = QTableWidget(0, 3)
        self.grey_table.setHorizontalHeaderLabels([tr(f"check.grey.{c}", lang) for c in
                                                   ("area", "county", "action")])
        self._setup_table(self.grey_table)
        gl.addWidget(self.grey_table)
        self.tabs.addTab(grey, "")
        # preview
        prev = QWidget()
        vl = QVBoxLayout(prev)
        vl.setContentsMargins(0, 8, 0, 0)
        vl.addWidget(label(tr("check.preview.help", lang), "muted", wrap=True))
        self.preview = QTableWidget(0, 0)
        self.preview.verticalHeader().setVisible(False)
        self.preview.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vl.addWidget(self.preview)
        self.tabs.addTab(prev, tr("check.tab.preview", lang))
        row.addWidget(right, 5)
        outer.addLayout(row, 1)

        nav = QHBoxLayout()
        b = QPushButton("‹  " + tr("btn.back", lang))
        b.clicked.connect(self.back)
        nav.addWidget(b)
        nav.addStretch()
        self.next_btn = QPushButton(tr("check.next", lang) + "  ›")
        self.next_btn.setObjectName("primary")
        self.next_btn.clicked.connect(self.forward)
        nav.addWidget(self.next_btn)
        outer.addSpacing(12)
        outer.addLayout(nav)

        self.sheet_box.activated.connect(self._sheet_changed)
        self.region_box.activated.connect(self._columns_changed)
        self.kam_box.activated.connect(self._columns_changed)
        self.scheme_box.activated.connect(self._scheme_changed)

    @staticmethod
    def _setup_table(t: QTableWidget) -> None:
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        t.setWordWrap(True)
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(t.columnCount() - 1, QHeaderView.ResizeMode.Stretch)

    # ---------------------------------------------------------------- filling
    def refresh(self) -> None:
        s, lang = self.state, self.state.lang
        if not s.book or not s.sheet:
            return
        self.file_label.setText("📄  " + s.book.path.name)
        self.sheet_box.clear()
        self.sheet_box.addItems([sh.name for sh in s.book.sheets])
        self.sheet_box.setCurrentText(s.sheet.name)
        self.sheet_box.setEnabled(len(s.book.sheets) > 1)
        for box, current in ((self.region_box, s.region_col), (self.kam_box, s.kam_col)):
            box.clear()
            box.addItem(tr("check.choose_col", lang), None)
            for c in s.sheet.columns:
                box.addItem(c, c)
            box.setCurrentIndex(max(0, box.findData(current)) if current else 0)
        self._hint(self.region_hint, s.region_col, s.auto_columns[0])
        self._hint(self.kam_hint, s.kam_col, s.auto_columns[1])
        self.scheme_box.clear()
        detected = s.detected_scheme()
        self.scheme_box.addItem(tr("check.scheme.auto", lang, name=self._scheme_name(detected)), "auto")
        for key in s.geo.schemes:
            self.scheme_box.addItem(self._scheme_name(key), key)
        self.scheme_box.setCurrentIndex(max(0, self.scheme_box.findData(s.settings.scheme)))
        self._fill_issues()
        self._fill_grey()
        self._fill_preview()
        self._fill_summary()
        self._fit_left()

    def _fit_left(self) -> None:
        """The left panel is always wide enough for its widest control (it only scrolls up and down)."""
        bar = self.left_scroll.verticalScrollBar().sizeHint().width()
        self.left_scroll.setMinimumWidth(self.left_card.minimumSizeHint().width() + bar + 6)

    def _scheme_name(self, key: str) -> str:
        sch = self.state.geo.schemes[key]
        return sch.label_hu if self.state.lang == "hu" else sch.label_en

    def _hint(self, lab: QLabel, current, auto) -> None:
        lang = self.state.lang
        if not current:
            lab.setObjectName("hintwarn")
            lab.setText("⚠️ " + tr("check.hint.missing", lang))
        elif current == auto:
            lab.setObjectName("hint")
            lab.setText("✔ " + tr("check.hint.auto", lang))
        else:
            lab.setObjectName("hint")
            lab.setText("✔ " + tr("check.hint.manual", lang))
        lab.style().unpolish(lab)
        lab.style().polish(lab)

    def _fill_summary(self) -> None:
        s, lang = self.state, self.state.lang
        r = s.result
        if r is None:
            self.ok_label.setText(tr("check.need_columns", lang))
            self.warn_label.hide()
            self.info_label.hide()
            self.next_btn.setEnabled(False)
            self.tabs.setTabText(0, tr("check.tab.problems", lang, n=0))
            self.tabs.setTabText(1, tr("check.tab.grey", lang, n=0))
            return
        self.next_btn.setEnabled(bool(s.assignment()))
        self.ok_label.setText("✅  " + tr("check.summary.ok", lang, total=r.total_rows, placed=r.matched_rows))
        open_issues = [i for i in r.issues if i.kind != IssueKind.SUMMARY_ROW]
        if open_issues:
            self.warn_label.setText("⚠️  " + tr("check.summary.warn", lang, n=len(open_issues)))
            self.warn_label.show()
        else:
            self.warn_label.hide()
        grey = s.grey_areas()
        unsure = s.unsure_fills()
        self.info_label.hide()
        st = s.list_status()
        self.list_box.setVisible(bool(grey))
        if grey:
            key = "check.list.outdated" if st["outdated"] else "check.list.missing"
            self.list_title.setText("⚠  " + tr(key + ".title", lang))
            self.list_text.setText(tr(key + ".text", lang, **st))
            for rb, mode in ((self.mode_official, "official"), (self.mode_neighbour, "neighbour")):
                rb.blockSignals(True)
                rb.setChecked(s.settings.fill_mode == mode)
                rb.blockSignals(False)
            hint = tr("check.update_list.hint", lang, n=st["missing"])
            if unsure:
                hint += " " + tr("check.summary.unsure", lang, n=len(unsure))
            self.update_hint.setText(hint)
        self.tabs.setTabText(0, tr("check.tab.problems", lang, n=len(open_issues)))
        self.tabs.setTabText(1, tr("check.tab.grey", lang, n=len(grey)))
        if not open_issues and unsure and self.tabs.currentIndex() == 0:
            self.tabs.setCurrentIndex(1)

    def _mode(self, mode: str) -> None:
        self.state.set_fill_mode(mode)
        self._fill_grey()
        self._fill_summary()
        self._fit_left()
        self.changed.emit()

    def _save_updated_list(self) -> None:
        s, lang = self.state, self.state.lang
        name = f"{Path(s.book.path).stem} - {tr('updated.suffix', lang)}.xlsx"
        start = Path(s.settings.last_dir or default_folder()) / name
        path, _ = QFileDialog.getSaveFileName(self, tr("check.update_list", lang), str(start), "Excel (*.xlsx)")
        if not path:
            return
        p = Path(path)
        if p.suffix.lower() != ".xlsx":
            p = p.with_suffix(".xlsx")
        write_updated_list(s, p)
        box = QMessageBox(self)
        box.setWindowTitle(tr("saved.title", lang))
        box.setText(tr("updated.saved", lang) + "\n\n" + str(p))
        open_btn = box.addButton(tr("updated.open_now", lang), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("btn.ok", lang), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is open_btn:
            self.open_file.emit(str(p))

    def _issue_options(self, issue: Issue) -> list[tuple[str, tuple]]:
        s, lang = self.state, self.state.lang
        k = issue.kind
        if k == IssueKind.SUMMARY_ROW:
            return [(tr("check.act.ignored", lang), SKIP)]
        if k == IssueKind.CONFLICT:
            return [(tr("check.act.keep", lang, kam=issue.other_kam), SKIP),
                    (tr("check.act.use", lang, kam=issue.row.kam), ("kam", issue.row.kam))]
        if k == IssueKind.EMPTY_KAM:
            return [(tr("check.act.skip", lang), SKIP)] + [
                (tr("check.act.give", lang, kam=kam), ("kam", kam)) for kam in s.kams()]
        if k == IssueKind.EMPTY_REGION:
            return [(tr("check.act.skip", lang), SKIP)]
        opts = [(tr("check.act.skip", lang), SKIP)]
        for a in issue.suggestions:
            opts.append((tr("check.act.suggest", lang, name=area_title(s.geo.area(a), lang)), ("area", a)))
        if issue.choose_area and issue.choose_area not in issue.suggestions:
            opts.append(("→ " + area_title(s.geo.area(issue.choose_area), lang), ("area", issue.choose_area)))
        opts.append((tr("check.act.pick", lang), ("pick", None)))
        return opts

    def _fill_issues(self) -> None:
        s, lang = self.state, self.state.lang
        issues = s.result.issues if s.result else []
        issues = sorted(issues, key=lambda i: (i.kind == IssueKind.SUMMARY_ROW, i.row.number))
        t = self.issue_table
        t.setRowCount(len(issues))
        any_suggestion = False
        for r, issue in enumerate(issues):
            problem = tr(f"issue.{issue.kind.value}", lang, kam=issue.other_kam)
            if issue.kind == IssueKind.UNKNOWN_REGION and issue.suggestions:
                problem = tr("issue.similar", lang)
                any_suggestion = any_suggestion or issue.choose_area is None
            for c, text in enumerate([str(issue.row.number), issue.row.region, issue.row.kam, problem]):
                t.setItem(r, c, QTableWidgetItem(text))
            box = QComboBox()
            opts = self._issue_options(issue)
            for text, data in opts:
                box.addItem(text, data)
            current = (("kam", issue.choose_kam) if issue.choose_kam else
                       ("area", issue.choose_area) if issue.choose_area else SKIP)
            idx = next((i for i, (_, d) in enumerate(opts) if d == current), 0)
            box.setCurrentIndex(idx)
            box.setEnabled(issue.kind not in (IssueKind.SUMMARY_ROW, IssueKind.EMPTY_REGION))
            box.activated.connect(lambda i, issue=issue, box=box: self._decide(issue, box))
            t.setCellWidget(r, 4, box)
        t.resizeRowsToContents()
        for r in range(t.rowCount()):
            t.setRowHeight(r, max(46, t.rowHeight(r)))
        self.accept_all.setVisible(any_suggestion)

    def _decide(self, issue: Issue, box: QComboBox) -> None:
        kind, value = box.currentData()
        s = self.state
        if kind == "pick":
            areas = s.national_areas() + list(s.geo.districts)
            dlg = AreaPickerDialog(self, s.lang, areas, issue.row.region)
            if dlg.exec() and dlg.chosen():
                s.decide(issue, area=dlg.chosen())
            self._fill_issues()
        elif kind == "area":
            s.decide(issue, area=value)
        elif kind == "kam":
            s.decide(issue, kam=value)
        else:
            s.decide(issue)
        self._fill_grey()
        self._fill_summary()
        self.changed.emit()

    def _accept_all(self) -> None:
        for issue in self.state.result.issues if self.state.result else []:
            if issue.kind == IssueKind.UNKNOWN_REGION and issue.suggestions and not issue.choose_area:
                self.state.decide(issue, area=issue.suggestions[0])
        self.refresh()
        self.changed.emit()

    def _fill_grey(self) -> None:
        s, lang = self.state, self.state.lang
        self.grey_help.setText(tr("check.grey.help." + s.settings.fill_mode, lang))
        grey = s.grey_areas()
        unsure = {a.id for a in s.unsure_fills()}
        assigned = s.file_assignment()
        t = self.grey_table
        t.setRowCount(len(grey))
        for r, a in enumerate(grey):
            name = QTableWidgetItem(("⚠️ " if a.id in unsure else "") + area_title(a, lang))
            if a.id in unsure:
                name.setToolTip(tr("check.grey.unsure_tip", lang))
            t.setItem(r, 0, name)
            t.setItem(r, 1, QTableWidgetItem(a.county))
            box = QComboBox()
            sug = s.fill_suggestion(a, assigned)
            if s.settings.fill_mode == "neighbour" and sug:
                box.addItem(tr("check.grey.auto", lang, name=sug[0].name, kam=sug[1]), None)
            else:
                box.addItem(tr("check.grey.official", lang), None)
            for n in s.link_choices(a):
                box.addItem(tr("check.grey.follow", lang, name=n.name, kam=assigned.get(n.id, "")), n.id)
            if s.settings.fill_mode == "neighbour":
                box.addItem(tr("check.grey.leave", lang), LEAVE_GREY)
            current = s.settings.area_links.get(a.id)
            box.setCurrentIndex(max(0, box.findData(current)) if current is not None else 0)
            box.activated.connect(lambda i, a=a, box=box: self._link(a, box))
            t.setCellWidget(r, 2, box)
            t.setRowHeight(r, 44)
            if a.id in unsure:
                for c in range(2):
                    t.item(r, c).setBackground(QColor("#FFF4E0"))

    def _link(self, area: Area, box: QComboBox) -> None:
        self.state.link_area(area.id, box.currentData())
        self._fill_grey()
        self._fill_summary()
        self.changed.emit()

    def _fill_preview(self) -> None:
        s = self.state
        sheet = s.sheet
        cols = sheet.columns
        n = min(len(sheet.data), 200)
        t = self.preview
        t.clear()
        t.setColumnCount(len(cols))
        t.setRowCount(n)
        headers = []
        for c in cols:
            mark = "  📍" if c == s.region_col else ("  👤" if c == s.kam_col else "")
            headers.append(c + mark)
        t.setHorizontalHeaderLabels(headers)
        for r in range(n):
            for ci, c in enumerate(cols):
                item = QTableWidgetItem(str(sheet.data.iat[r, ci]))
                if c in (s.region_col, s.kam_col):
                    item.setBackground(QColor("#EAF2FD"))
                t.setItem(r, ci, item)
        t.resizeColumnsToContents()

    # ---------------------------------------------------------------- user changes
    def _sheet_changed(self) -> None:
        self.state.choose_sheet(self.sheet_box.currentText())
        self.refresh()
        self.changed.emit()

    def _columns_changed(self) -> None:
        self.state.choose_columns(self.region_box.currentData(), self.kam_box.currentData())
        self.refresh()
        self.changed.emit()

    def _scheme_changed(self) -> None:
        self.state.choose_scheme(self.scheme_box.currentData())
        self.refresh()
        self.changed.emit()


# =============================================================================== step 3


class MapPage(QWidget):
    back = Signal()
    changed = Signal()

    def __init__(self, state: AppState):
        super().__init__()
        self.state = state
        lang = state.lang
        self.which = "budapest"
        self.rendered = None
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(18)

        mapc, mv = card()
        mv.setContentsMargins(14, 10, 14, 14)
        top = QHBoxLayout()
        self.tabbar = QTabBar()
        self.tabbar.addTab(tr("map.tab.budapest", lang))
        self.tabbar.addTab(tr("map.tab.hungary", lang))
        self.tabbar.setExpanding(False)
        self.tabbar.currentChanged.connect(self._tab_changed)
        top.addWidget(self.tabbar)
        top.addStretch()
        b = QPushButton("‹  " + tr("btn.back_check", lang))
        b.clicked.connect(self.back)
        top.addWidget(b)
        mv.addLayout(top)
        self.view = MapView()
        self.view.area_clicked.connect(self._area_menu)
        self.view.text_moved.connect(self._text_moved)
        self.view.text_activated.connect(self._edit_text)
        self.view.legend_clicked.connect(lambda kam, _p: self._edit_person(kam))
        self.view.area_hovered.connect(self._hover)
        mv.addWidget(self.view, 1)
        mv.addWidget(label("💡 " + tr("map.tip", lang), "muted", wrap=True))
        # changes compared with the Excel file
        self.changes_box = QWidget()
        self.changes_box.setObjectName("changes")
        self.changes_box.setStyleSheet("QWidget#changes { background:#FFF0F6; border:2px dashed #E0006B;"
                                       "border-radius:10px; }")
        cl = QVBoxLayout(self.changes_box)
        cl.setContentsMargins(12, 8, 12, 8)
        self.changes_title = label("", wrap=True)
        self.changes_title.setStyleSheet("color:#A3004E; font-weight:700;")
        cl.addWidget(self.changes_title)
        self.changes_list = QListWidget()
        self.changes_list.setMaximumHeight(72)
        cl.addWidget(self.changes_list)
        crow = QHBoxLayout()
        u1 = QPushButton(tr("map.changes.undo_one", lang))
        u1.clicked.connect(self._undo_selected)
        u2 = QPushButton(tr("map.changes.undo_all", lang))
        u2.clicked.connect(self._undo_all)
        crow.addWidget(u1)
        crow.addWidget(u2)
        crow.addStretch()
        cl.addLayout(crow)
        mv.addWidget(self.changes_box)
        row.addWidget(mapc, 3)

        # Right column: settings scroll, the save box stays visible at the bottom at any window size.
        side = QWidget()
        side.setFixedWidth(400)
        self.side_layout = QVBoxLayout(side)
        self.side_layout.setContentsMargins(0, 0, 0, 0)
        self.side_layout.setSpacing(12)
        self.side_scroll = QScrollArea()
        self.side_scroll.setWidgetResizable(True)
        self.side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.side_layout.addWidget(self.side_scroll, 1)
        self.save_card: QWidget | None = None
        row.addWidget(side)

        self._debounce = QTimer(self, singleShot=True, interval=450)
        self._debounce.timeout.connect(self._text_fields_changed)

    # ---------------------------------------------------------------- building
    def refresh(self) -> None:
        self._build_side()
        self.redraw()

    def _tab_changed(self, idx: int) -> None:
        self.which = "budapest" if idx == 0 else "hungary"
        self.refresh()

    def _build_side(self) -> None:
        s, lang = self.state, self.state.lang
        style = s.settings.style(self.which)
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 6, 0)
        f, fl = card()

        fl.addWidget(label(tr("map.side.texts", lang), "h3"))
        self.title_edit = QLineEdit(style.title)
        self.title_edit.setPlaceholderText(tr("map.title." + self.which, lang))
        self.subtitle_edit = QLineEdit(style.subtitle)
        self.subtitle_edit.setPlaceholderText(tr("map.side.subtitle_ph", lang))
        self.footer_edit = QLineEdit(style.footer)
        self.footer_edit.setPlaceholderText(tr("map.side.footer_ph", lang))
        for caption, edit in ((tr("map.side.title", lang), self.title_edit),
                              (tr("map.side.subtitle", lang), self.subtitle_edit),
                              (tr("map.side.footer", lang), self.footer_edit)):
            fl.addWidget(label(caption, "muted"))
            fl.addWidget(edit)
            edit.textChanged.connect(lambda _t: self._debounce.start())
        add = QPushButton("＋ " + tr("map.side.add_text", lang))
        add.clicked.connect(self._add_text)
        fl.addWidget(add)
        if style.texts:
            fl.addWidget(label(tr("map.side.texts_hint", lang), "muted", wrap=True))

        fl.addWidget(label(tr("map.side.people", lang), "h3"))
        fl.addWidget(label(tr("map.side.people_hint", lang), "muted", wrap=True))
        assignment = s.assignment()
        for kam in s.kams():
            r = QHBoxLayout()
            sw = Swatch(s.color(kam))
            sw.setToolTip(tr("map.side.change_color", lang))
            sw.clicked.connect(lambda _=False, kam=kam: self._change_color(kam))
            r.addWidget(sw)
            count = sum(1 for a in s.areas_for(self.which) if assignment.get(a.id) == kam)
            name = s.display_name(kam)
            lab = label(f"<b>{name}</b>  <span style='color:#5B6470'>({count})</span>")
            r.addWidget(lab, 1)
            e = QPushButton("✎")
            e.setToolTip(tr("map.side.edit_person", lang))
            e.setFixedSize(44, 34)
            e.setStyleSheet("font-size:20px; padding:0;")
            e.clicked.connect(lambda _=False, kam=kam: self._edit_person(kam))
            r.addWidget(e)
            fl.addLayout(r)

        fl.addWidget(label(tr("map.side.show", lang), "h3"))
        opts = [("show_labels", "map.side.labels"), ("show_water", "map.side.water")]
        if self.which == "hungary":
            opts.append(("show_counties", "map.side.counties"))
        for attr, key in opts:
            c = QCheckBox(tr(key, lang))
            c.setChecked(getattr(style, attr))
            c.toggled.connect(lambda on, attr=attr: self._toggle(attr, on))
            fl.addWidget(c)

        lay.addWidget(f)
        lay.addStretch()
        self.side_scroll.setWidget(w)

        save_card, fl = card()
        fl.addWidget(label(tr("map.side.save_as", lang), "h3"))
        self.format_box = QComboBox()
        self.format_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.format_box.setMinimumContentsLength(18)
        for fmt in EXPORT_FORMATS:
            self.format_box.addItem(tr(f"format.{fmt}", lang), fmt)
        self.format_box.setCurrentIndex(max(0, self.format_box.findData(s.settings.export_format)))
        self.format_box.activated.connect(self._format_changed)
        fl.addWidget(self.format_box)
        self.size_box = QComboBox()
        self.size_box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.size_box.setMinimumContentsLength(18)
        for scale in (1, 2, 3):
            self.size_box.addItem(tr(f"size.{scale}", lang), scale)
        self.size_box.setCurrentIndex(max(0, self.size_box.findData(s.settings.export_scale)))
        self.size_box.activated.connect(self._format_changed)
        fl.addWidget(self.size_box)
        fl.addSpacing(8)
        save_btn = QPushButton("💾  " + tr("map.side.save", lang))
        save_btn.setObjectName("primary")
        save_btn.clicked.connect(self.save_current)
        fl.addWidget(save_btn)
        both = QPushButton(tr("map.side.save_both", lang))
        both.clicked.connect(self.save_both)
        fl.addWidget(both)
        if self.save_card is not None:
            self.side_layout.removeWidget(self.save_card)
            self.save_card.deleteLater()
        self.save_card = save_card
        self.side_layout.addWidget(save_card)

    def redraw(self, selected: str | None = None) -> None:
        self.setCursor(Qt.CursorShape.WaitCursor)
        try:
            self.rendered = render(self.state.spec(self.which, preview=True, selected=selected),
                                   self.state.geo)
            self.view.set_rendered(self.rendered)
        finally:
            self.unsetCursor()
        self._fill_changes()

    def _fill_changes(self) -> None:
        s, lang = self.state, self.state.lang
        changes = s.changes()
        if self.changes_box.isVisible() != bool(changes):
            self.view._timer.start()  # the map area changes size
        self.changes_box.setVisible(bool(changes))
        if not changes:
            return
        self.changes_title.setText("✎ " + tr("map.changes.title", lang, n=len(changes)))
        self.changes_list.clear()
        self.changes_list.setFixedHeight(min(72, 26 * len(changes) + 8))
        none = tr("map.no_kam", lang)
        for c in changes:
            item = QListWidgetItem(f"{area_title(c.area, lang)}:   {c.before or none}  →  {c.after or none}")
            item.setData(Qt.ItemDataRole.UserRole, c.area.id)
            self.changes_list.addItem(item)

    # ---------------------------------------------------------------- interactions
    def _changed(self, rebuild_side: bool = False) -> None:
        if rebuild_side:
            self._build_side()
        self.redraw()
        self.changed.emit()

    def _area_menu(self, area_id: str, gpos: QPoint) -> None:
        QToolTip.hideText()
        self.redraw(selected=area_id)
        menu = self.build_area_menu(area_id)
        if self._exec_menu(menu, gpos) is None:
            self.redraw()

    def build_area_menu(self, area_id: str) -> QMenu:
        s, lang = self.state, self.state.lang
        area = s.geo.area(area_id)
        current = s.assignment().get(area_id)
        excel = s.base_assignment().get(area_id)
        menu = QMenu(self)
        head = QAction(f"{area_title(area, lang)}", menu)
        head.setEnabled(False)
        menu.addAction(head)
        info = QAction(tr("map.menu.excel", lang, kam=excel or tr("map.no_kam", lang)), menu)
        info.setEnabled(False)
        menu.addAction(info)
        menu.addSeparator()
        for kam in s.kams():
            act = QAction(color_icon(s.color(kam)), s.display_name(kam), menu)
            act.setCheckable(True)
            act.setChecked(kam == current)
            act.triggered.connect(lambda _=False, kam=kam: self._set_area(area_id, kam))
            menu.addAction(act)
        new = QAction("＋ " + tr("map.menu.new_person", lang), menu)
        new.triggered.connect(lambda: self._new_person(area_id))
        menu.addAction(new)
        grey = QAction(color_icon("#D9D9D9"), tr("map.no_kam", lang), menu)
        grey.setCheckable(True)
        grey.setChecked(current is None)
        grey.triggered.connect(lambda: self._set_area(area_id, GREY))
        menu.addAction(grey)
        if area_id in s.overrides:
            menu.addSeparator()
            undo = QAction("↺ " + tr("map.menu.undo", lang), menu)
            undo.triggered.connect(lambda: self._undo(area_id))
            menu.addAction(undo)
        return menu

    @staticmethod
    def _exec_menu(menu: QMenu, gpos: QPoint):
        return menu.exec(gpos)

    def hover_text(self, area_id: str) -> str:
        s, lang = self.state, self.state.lang
        area = s.geo.area(area_id)
        kam = s.assignment().get(area_id)
        text = f"<b>{area_title(area, lang)}</b><br>{s.display_name(kam) if kam else tr('map.no_kam', lang)}"
        if area_id in s.overrides:
            text += f"<br><i>{tr('map.hover.changed', lang)}</i>"
        elif area_id in s.filled_areas():
            text += f"<br><i>{tr('map.hover.filled', lang)}</i>"
        return text + f"<br><span style='color:#BFC5CD'>{tr('map.hover.click', lang)}</span>"

    def _hover(self, area_id: str, gpos: QPoint) -> None:
        if area_id:
            QToolTip.showText(gpos, self.hover_text(area_id), self.view)
        else:
            QToolTip.hideText()

    def _set_area(self, area_id: str, kam) -> None:
        self.state.set_override(area_id, kam)
        self._changed(rebuild_side=True)

    def _new_person(self, area_id: str) -> None:
        lang = self.state.lang
        name, ok = QInputDialog.getText(self, tr("map.menu.new_person", lang), tr("map.new_person.ask", lang))
        if ok and name.strip():
            self._set_area(area_id, " ".join(name.split()))
        else:
            self.redraw()

    def _undo(self, area_id: str) -> None:
        self.state.undo_override(area_id)
        self._changed(rebuild_side=True)

    def _undo_selected(self) -> None:
        item = self.changes_list.currentItem()
        if item:
            self._undo(item.data(Qt.ItemDataRole.UserRole))

    def _undo_all(self) -> None:
        self.state.overrides.clear()
        self._changed(rebuild_side=True)

    def _change_color(self, kam: str) -> None:
        c = pick_color(self, self.state.color(kam), self.state.lang)
        if c:
            self.state.set_color(kam, c)
            self._changed(rebuild_side=True)

    def _edit_person(self, kam: str) -> None:
        s = self.state
        auto = legend_body(self.which, kam, s.assignment(), s.areas_for(self.which),
                           list(s.geo.districts if self.which == "budapest" else s.geo.districts_coarse), s.lang)
        dlg = PersonDialog(self, s.lang, kam, s.color(kam), s.settings.display_names.get(fold(kam), ""),
                           s.legend_text(self.which, kam), auto)
        if dlg.exec():
            color, name, text = dlg.values()
            s.set_color(kam, color)
            s.set_display_name(kam, name)
            s.set_legend_text(self.which, kam, text)
            self._changed(rebuild_side=True)

    def _toggle(self, attr: str, on: bool) -> None:
        setattr(self.state.settings.style(self.which), attr, on)
        self._changed()

    def _text_fields_changed(self) -> None:
        style = self.state.settings.style(self.which)
        style.title = self.title_edit.text().strip()
        style.subtitle = self.subtitle_edit.text().strip()
        style.footer = self.footer_edit.text().strip()
        self._changed()

    def _add_text(self) -> None:
        dlg = TextBoxDialog(self, self.state.lang)
        if dlg.exec():
            box = dlg.result_box()
            if box.text:
                box.y = 0.5
                self.state.settings.style(self.which).texts.append(box)
                self._changed(rebuild_side=True)

    def _edit_text(self, idx: int) -> None:
        texts = self.state.settings.style(self.which).texts
        dlg = TextBoxDialog(self, self.state.lang, texts[idx])
        if dlg.exec():
            if dlg.deleted or not dlg.result_box().text:
                texts.pop(idx)
            else:
                texts[idx] = dlg.result_box()
            self._changed(rebuild_side=True)

    def _text_moved(self, idx: int, x: float, y: float) -> None:
        box: TextBox = self.state.settings.style(self.which).texts[idx]
        box.x, box.y = round(x, 4), round(y, 4)
        self._changed()

    def _format_changed(self) -> None:
        self.state.settings.export_format = self.format_box.currentData()
        self.state.settings.export_scale = self.size_box.currentData()
        self.changed.emit()

    # ---------------------------------------------------------------- saving
    def _default_name(self, which: str) -> str:
        return tr(f"file.default_name.{which}", self.state.lang)

    def _export(self, which: str, path: Path) -> Path:
        s = self.state
        rendered = render(s.spec(which, preview=False), s.geo)
        return save(rendered, path, s.settings.export_format, s.settings.export_scale)

    def save_current(self) -> None:
        s, lang = self.state, self.state.lang
        fmt = s.settings.export_format
        start = str(Path(s.settings.last_dir or default_folder()) / f"{self._default_name(self.which)}.{fmt}")
        path, _ = QFileDialog.getSaveFileName(self, tr("map.side.save", lang), start,
                                              f"{tr('format.' + fmt, lang)} (*.{fmt})")
        if not path:
            return
        p = Path(path)
        if p.suffix.lower() != f".{fmt}":
            p = p.with_suffix(f".{fmt}")
        self._finish_save([self._export(self.which, p)])

    def save_both(self) -> None:
        s, lang = self.state, self.state.lang
        folder = QFileDialog.getExistingDirectory(self, tr("map.side.save_both", lang),
                                                  s.settings.last_dir or str(default_folder()))
        if not folder:
            return
        fmt = s.settings.export_format
        out = [self._export(w, Path(folder) / f"{self._default_name(w)}.{fmt}") for w in ("budapest", "hungary")]
        self._finish_save(out)

    def _finish_save(self, paths: list[Path]) -> None:
        lang = self.state.lang
        self.state.settings.last_dir = str(paths[0].parent)
        self.changed.emit()
        box = QMessageBox(self)
        box.setWindowTitle(tr("saved.title", lang))
        box.setText(tr("saved.text", lang) + "\n\n" + "\n".join(str(p) for p in paths))
        open_btn = box.addButton(tr("saved.open", lang), QMessageBox.ButtonRole.AcceptRole)
        folder_btn = box.addButton(tr("saved.folder", lang), QMessageBox.ButtonRole.ActionRole)
        box.addButton(tr("btn.ok", lang), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is open_btn:
            for p in paths:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        elif box.clickedButton() is folder_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths[0].parent)))

