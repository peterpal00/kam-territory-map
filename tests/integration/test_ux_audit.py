"""UX rules checked on EVERY widget, dialog, drop-down and menu the app can show.

These are not tests of single bugs. They walk whatever the app shows, so a new
button, drop-down or dialog that breaks a rule fails here without anyone writing
a new test for it:

* readable: text has enough contrast with its background (WCAG 4.5:1), measured on the
  rendered pixels, also when the operating system is in dark mode;
* clickable things show the pointing-hand cursor;
* no untranslated text keys ("check.tab.grey") are visible, in either language;
* every page fits the smallest window size without cutting off buttons.
"""

from __future__ import annotations

import re

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QLabel,
    QTabBar,
    QTableWidget,
    QWidget,
)

from kam_map import settings
from kam_map.settings import TextBox
from kam_map.state import AppState
from kam_map.ui.dialogs import AreaPickerDialog, HelpDialog, PersonDialog, TextBoxDialog
from kam_map.ui.main_window import MainWindow

pytestmark = pytest.mark.integration

MIN_CONTRAST = 4.5
KEY_LIKE = re.compile(r"^[a-z]+(\.[a-z0-9_]+)+$")


# --------------------------------------------------------------------------- helpers


def luminance(c: QColor) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


def ratio(a: float, b: float) -> float:
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def image_contrast(img: QImage) -> float:
    """Contrast between the most common colour (background) and the text drawn on it.

    The text colour is taken as the 99.5th percentile of how far pixels are from the
    background, so a few stray pixels cannot make an unreadable picture pass.
    """
    img = img.convertToFormat(QImage.Format.Format_RGB32)
    step = max(1, (img.width() * img.height()) // 40000)
    lums, counts = [], {}
    for i in range(0, img.width() * img.height(), step):
        x, y = i % img.width(), i // img.width()
        lum = round(luminance(img.pixelColor(x, y)), 3)
        lums.append(lum)
        counts[lum] = counts.get(lum, 0) + 1
    bg = max(counts, key=counts.get)
    far = sorted(abs(v - bg) for v in lums)
    target = far[int(len(far) * 0.995)]
    fg = next(v for v in lums if abs(v - bg) >= target)
    return ratio(bg, fg)


def row_contrasts(view) -> list[tuple[str, float]]:
    """Contrast of every row of a drop-down list, each measured on its own pixels.

    One badly coloured row (grey text on dark grey) must fail even if the selected row is
    perfectly readable, so the rows are checked one by one.
    """
    img = view.grab().toImage()
    model = view.model()
    dpr = img.devicePixelRatio() or 1
    out = []
    for r in range(model.rowCount()):
        rect = view.visualRect(model.index(r, 0))
        if rect.height() <= 0:
            continue
        crop = img.copy(int(rect.x() * dpr), int(rect.y() * dpr), int(rect.width() * dpr), int(rect.height() * dpr))
        out.append((model.index(r, 0).data(), image_contrast(crop)))
    return out


def text_widgets(root: QWidget):
    for w in [root, *root.findChildren(QWidget)]:
        if not w.isVisibleTo(root.window()) and w is not root:
            continue
        yield w


def visible_texts(root: QWidget):
    for w in text_widgets(root):
        if isinstance(w, QLabel):
            yield w.text()
        elif isinstance(w, QAbstractButton):
            yield w.text()
        elif isinstance(w, QComboBox):
            yield from (w.itemText(i) for i in range(w.count()))
        elif isinstance(w, QTabBar):
            yield from (w.tabText(i) for i in range(w.count()))
        elif isinstance(w, QTableWidget):
            for r in range(w.rowCount()):
                for c in range(w.columnCount()):
                    it = w.item(r, c)
                    if it:
                        yield it.text()
            for c in range(w.columnCount()):
                h = w.horizontalHeaderItem(c)
                if h:
                    yield h.text()
        yield w.toolTip()
    yield root.window().windowTitle()


def clickables(root: QWidget):
    for w in text_widgets(root):
        if isinstance(w, (QAbstractButton, QComboBox, QTabBar)) and w.isEnabled() and w.isVisible():
            yield w


def dark_system(app: QApplication) -> None:
    """Pretend the operating system is in dark mode, then let the app start fresh."""
    pal = QPalette()
    for role, color in {"Window": "#1E1E1E", "WindowText": "#EEEEEE", "Base": "#2A2A2A", "Text": "#EEEEEE",
                        "Button": "#333333", "ButtonText": "#EEEEEE", "Highlight": "#0A84FF",
                        "HighlightedText": "#FFFFFF", "AlternateBase": "#262626"}.items():
        pal.setColor(getattr(QPalette.ColorRole, role), QColor(color))
    app.setPalette(pal)
    app.setStyleSheet("")
    app.setProperty("kam_theme", False)
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):
        hints.setColorScheme(Qt.ColorScheme.Dark)


# --------------------------------------------------------------------------- fixtures


@pytest.fixture(params=["light", "dark"])
def system(request, qapp):
    if request.param == "dark":
        dark_system(qapp)
    yield request.param
    if request.param == "dark":
        qapp.setProperty("kam_theme", False)
        if hasattr(qapp.styleHints(), "unsetColorScheme"):
            qapp.styleHints().unsetColorScheme()


@pytest.fixture(params=["hu", "en"])
def lang(request):
    return request.param


def make_window(qtbot, geo, lang, example_file=None):
    w = MainWindow(AppState(settings.Settings(language=lang), geo))
    qtbot.addWidget(w)
    w.resize(1100, 720)  # the smallest size the window allows
    w.show()
    qtbot.waitExposed(w)
    if example_file:
        w.open_file(str(example_file))
    return w


def surfaces(win, qtbot):
    """Every screen state and pop-up the app has, as (name, widget) after it is shown."""
    QApplication.processEvents()
    yield "file page", win
    win.go(1)
    for i in range(win.check_page.tabs.count()):
        win.check_page.tabs.setCurrentIndex(i)
        QApplication.processEvents()
        yield f"check page tab {i}", win
    win.go(2)
    for tab in (0, 1):
        win.map_page.tabbar.setCurrentIndex(tab)
        QApplication.processEvents()
        yield f"map page tab {tab}", win
    state, mp = win.state, win.map_page
    kam = state.kams()[0]
    lang = state.lang
    dialogs = [
        ("person dialog", PersonDialog(win, lang, kam, state.color(kam), "", "", "auto text")),
        ("new text dialog", TextBoxDialog(win, lang)),
        ("edit text dialog", TextBoxDialog(win, lang, TextBox("Hello", 0.5, 0.5))),
        ("area picker", AreaPickerDialog(win, lang, state.national_areas(), "Szegedd")),
        ("help", HelpDialog(win, lang)),
    ]
    for name, dlg in dialogs:
        dlg.show()
        qtbot.waitExposed(dlg)
        QApplication.processEvents()
        yield name, dlg
        dlg.close()
    menu = mp.build_area_menu("bp:10")
    menu.popup(win.mapToGlobal(win.rect().center()))
    QApplication.processEvents()
    yield "area menu", menu
    menu.close()


def combo_popups(win):
    """Open every drop-down on every page (including the ones inside tables) and yield its list."""
    for page in (1, 2):
        win.go(page)
        QApplication.processEvents()
        tabs = win.check_page.tabs if page == 1 else None
        for t in range(tabs.count() if tabs else 1):
            if tabs:
                tabs.setCurrentIndex(t)
                QApplication.processEvents()
            for box in win.findChildren(QComboBox):
                if not box.isVisible() or box.count() == 0:
                    continue
                box.showPopup()
                QApplication.processEvents()
                yield box, box.view()
                box.hidePopup()


# --------------------------------------------------------------------------- tests


def test_everything_is_readable(qtbot, geo, example_file, system):
    win = make_window(qtbot, geo, "hu", example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        c = image_contrast(widget.grab().toImage())
        if c < MIN_CONTRAST:
            problems.append(f"{name}: contrast {c:.1f}")
        # palette level too: what Qt uses for anything not covered by the style sheet
        pal = widget.palette()
        for bg, fg in ((QPalette.ColorRole.Base, QPalette.ColorRole.Text),
                       (QPalette.ColorRole.Window, QPalette.ColorRole.WindowText),
                       (QPalette.ColorRole.Button, QPalette.ColorRole.ButtonText)):
            c = ratio(luminance(pal.color(bg)), luminance(pal.color(fg)))
            if c < MIN_CONTRAST:
                problems.append(f"{name}: palette {bg.name}/{fg.name} contrast {c:.1f}")
    assert problems == [], f"{system} system: " + "; ".join(problems)


def test_every_dropdown_list_is_readable(qtbot, geo, example_file, system):
    win = make_window(qtbot, geo, "hu", example_file)
    problems, seen = [], 0
    for _box, view in combo_popups(win):
        seen += 1
        for text, c in row_contrasts(view):
            if c < MIN_CONTRAST:
                problems.append(f"{text!r}: contrast {c:.1f}")
    assert seen >= 10, "the test did not find the drop-downs"
    assert problems == [], f"{system} system: " + "; ".join(problems[:10])


def test_everything_clickable_shows_the_hand(qtbot, geo, example_file):
    win = make_window(qtbot, geo, "hu", example_file)
    problems, seen = [], 0
    for name, widget in surfaces(win, qtbot):
        for w in clickables(widget):
            seen += 1
            if w.cursor().shape() != Qt.CursorShape.PointingHandCursor:
                problems.append(f"{name}: {type(w).__name__} {getattr(w, 'text', lambda: '')()!r}")
    assert seen >= 40
    assert problems == [], "; ".join(sorted(set(problems))[:15])


def test_no_raw_text_keys_are_shown(qtbot, geo, example_file, lang):
    win = make_window(qtbot, geo, lang, example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        for text in visible_texts(widget):
            for part in re.split(r"\s+", re.sub(r"<[^>]+>", " ", text or "")):
                if KEY_LIKE.match(part.strip(".,:()")) and not part.endswith((".xlsx", ".xls", ".csv", ".ods")):
                    problems.append(f"{name}: {part}")
    assert problems == []


def test_pages_fit_the_smallest_window(qtbot, geo, example_file):
    win = make_window(qtbot, geo, "hu", example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        if widget is not win:
            continue
        for b in clickables(win):
            top_left = b.mapTo(win, b.rect().topLeft())
            if top_left.x() < 0 or top_left.y() < 0 or top_left.x() + b.width() > win.width() + 1 \
                    or top_left.y() + b.height() > win.height() + 1:
                if not _inside_scroll_area(b):
                    problems.append(f"{name}: {type(b).__name__} {getattr(b, 'text', lambda: '')()!r} is cut off")
    assert problems == []


def _inside_scroll_area(w: QWidget) -> bool:
    p = w.parentWidget()
    while p is not None:
        if p.inherits("QAbstractScrollArea"):
            return True
        p = p.parentWidget()
    return False


def test_audit_catches_dark_on_dark():
    """The contrast check itself must fail an unreadable picture."""
    img = QImage(200, 60, QImage.Format.Format_RGB32)
    img.fill(QColor("#2A2A2A"))
    for x in range(20, 180):
        for y in range(25, 35):
            img.setPixelColor(x, y, QColor("#4A4A4A"))
    assert image_contrast(img) < MIN_CONTRAST
    for x in range(20, 180):
        for y in range(25, 35):
            img.setPixelColor(x, y, QColor("#FFFFFF"))
    assert image_contrast(img) > MIN_CONTRAST


def test_no_text_is_cut_off(qtbot, geo, example_file, lang):
    """Every label shows all of its text at the smallest window size (inside scroll areas too)."""
    win = make_window(qtbot, geo, lang, example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        for lab in widget.findChildren(QLabel):
            if not lab.isVisible() or not lab.text() or lab.pixmap() is not None and not lab.pixmap().isNull():
                continue
            if lab.wordWrap():
                need = lab.heightForWidth(lab.width())
                if need > lab.height() + 2:
                    problems.append(f"{name}: {lab.text()[:50]!r} needs {need}px, has {lab.height()}px")
            elif lab.sizeHint().width() > lab.width() + 2 and lab.width() > 0:
                problems.append(f"{name}: {lab.text()[:50]!r} needs {lab.sizeHint().width()}px, has {lab.width()}px")
    assert problems == [], "; ".join(problems[:10])


def test_main_actions_are_visible_without_scrolling(qtbot, geo, example_file, lang):
    """Blue main buttons (Choose a file, Make the maps, Save map) are never hidden below the fold."""
    win = make_window(qtbot, geo, lang, example_file)
    problems, seen = [], 0
    for name, widget in surfaces(win, qtbot):
        if widget is not win:
            continue
        for b in win.findChildren(QAbstractButton):
            if b.objectName() == "primary" and b.isVisible():
                seen += 1
                if b.visibleRegion().boundingRect().size() != b.size():
                    problems.append(f"{name}: {b.text()!r} is partly hidden")
    assert seen >= 4
    assert problems == []


def test_dropdown_texts_fit(qtbot, geo, example_file, lang):
    """The chosen value of every drop-down is fully readable, not cut off."""
    win = make_window(qtbot, geo, lang, example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        for box in widget.findChildren(QComboBox):
            if not box.isVisible():
                continue
            need = box.fontMetrics().horizontalAdvance(box.currentText()) + 44  # padding + arrow
            if need > box.width():
                problems.append(f"{name}: {box.currentText()!r} needs {need}px, has {box.width()}px")
    assert problems == [], "; ".join(sorted(set(problems))[:10])


def test_nothing_is_cut_off_at_the_sides(qtbot, geo, example_file, lang):
    """Inside scrolling panels, controls may scroll up and down but never stick out at the sides."""
    win = make_window(qtbot, geo, lang, example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        if widget is not win:
            continue
        for area in win.findChildren(QWidget):
            if not area.inherits("QScrollArea") or not area.isVisible() or area.widget() is None:
                continue
            view_w = area.viewport().width()
            for w in area.widget().findChildren(QWidget):
                if not w.isVisible() or not isinstance(w, (QAbstractButton, QComboBox, QLabel)):
                    continue
                right = w.mapTo(area.viewport(), w.rect().topRight()).x()
                if right > view_w + 1:
                    problems.append(f"{name}: {type(w).__name__} {getattr(w, 'text', lambda: '')()!r} "
                                    f"ends at {right}px, panel is {view_w}px")
    assert problems == [], "; ".join(sorted(set(problems))[:10])


def test_button_texts_show_every_character(qtbot, geo, example_file, lang):
    """Qt treats a single '&' in a button text as a keyboard-shortcut marker and hides it ("Map _save")."""
    win = make_window(qtbot, geo, lang, example_file)
    problems = []
    for name, widget in surfaces(win, qtbot):
        for b in widget.findChildren(QAbstractButton):
            if re.search(r"(?<!&)&(?!&)", b.text().replace("&&", "")):
                problems.append(f"{name}: {b.text()!r}")
    assert problems == []
