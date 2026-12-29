"""Drive the real window (offscreen) like a user would."""

import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QLabel, QMenu, QMessageBox

from kam_map import settings
from kam_map.settings import TextBox
from kam_map.state import AppState
from kam_map.ui.main_window import MainWindow

pytestmark = pytest.mark.integration


@pytest.fixture
def win(qtbot, geo):
    w = MainWindow(AppState(settings.Settings(language="en"), geo))
    qtbot.addWidget(w)
    w.resize(1360, 880)
    w.show()
    return w


def test_start_page(win):
    assert win.stack.currentIndex() == 0
    texts = [lab.text() for lab in win.file_page.findChildren(QLabel)]
    assert "Drag your Excel file here" in texts


def test_drop_file_opens_check_page(win, qtbot, example_file):
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(example_file))])
    ev = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier)
    win.file_page.drop.dropEvent(ev)
    assert win.stack.currentIndex() == 1
    page = win.check_page
    assert page.region_box.currentData() == "Small Region"
    assert page.kam_box.currentData() == "KAM"
    assert page.issue_table.rowCount() == 4
    assert page.grey_table.rowCount() == 6
    assert page.next_btn.isEnabled()
    # settings were saved
    assert settings.load().recent_files == [str(example_file)]


def test_bad_file_shows_friendly_error(win, tmp_path):
    bad = tmp_path / "broken.xlsx"
    bad.write_bytes(b"nope")
    win.open_file(str(bad))
    assert win.stack.currentIndex() == 0
    assert not win.file_page.error.isHidden()
    assert "could not be read" in win.file_page.error.text()


def test_full_flow_with_manual_change_and_export(win, qtbot, tmp_path, example_file, monkeypatch):
    win.open_file(str(example_file))
    page = win.check_page
    page._accept_all()
    assert not page.accept_all.isVisible()
    win.go(2)
    mp = win.map_page
    qtbot.waitUntil(lambda: mp.rendered is not None)
    mp.view.resize(900, 600)
    mp.view._redraw()

    # click on district X: find its label on screen and ask the view what is there
    district = win.state.geo.area("bp:10")
    ax = mp.rendered.patches["bp:10"].axes
    dx, dy = ax.transData.transform(district.label)
    dpr = mp.view.devicePixelRatioF()
    pos = QPointF(mp.view._rect.left() + dx / dpr, mp.view._rect.top() + (mp.view._px[1] - dy) / dpr)
    assert mp.view.area_at(pos) == "bp:10"

    # choose another KAM from the popup menu
    other = next(k for k in win.state.kams() if k != win.state.assignment()["bp:10"])

    def fake_exec(menu, *_a):
        assert isinstance(menu, QMenu)
        act = next(a for a in menu.actions() if a.text() == other)
        act.trigger()
        return act

    monkeypatch.setattr(mp, "_exec_menu", fake_exec)
    mp._area_menu("bp:10", pos.toPoint())
    assert win.state.assignment()["bp:10"] == other
    assert not mp.changes_box.isHidden()
    assert mp.changes_list.count() == 1
    mp.changes_list.setCurrentRow(0)
    mp._undo_selected()
    assert win.state.changes() == []

    # add a text, move it, then export both maps
    win.state.settings.budapest.texts.append(TextBox("Hello", 0.5, 0.5))
    mp.refresh()
    mp._text_moved(0, 0.2, 0.1)
    assert (win.state.settings.budapest.texts[0].x, win.state.settings.budapest.texts[0].y) == (0.2, 0.1)
    monkeypatch.setattr("kam_map.ui.pages.QFileDialog.getExistingDirectory", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    mp.save_both()
    assert sorted(p.name for p in tmp_path.glob("*.png")) == ["Budapest - KAM territories.png",
                                                              "Hungary - KAM territories.png"]


def test_switch_tabs_and_language(win, qtbot, example_file):
    win.open_file(str(example_file))
    win.go(2)
    win.map_page.tabbar.setCurrentIndex(1)
    assert win.map_page.which == "hungary"
    win.lang_box.setCurrentIndex(0)
    win._language_changed()
    assert win.state.settings.language == "hu"
    assert win.stack.currentIndex() == 2
    assert settings.load().language == "hu"


def test_toggle_options_are_saved(win, example_file):
    win.open_file(str(example_file))
    win.go(2)
    win.map_page._toggle("show_water", False)
    assert settings.load().budapest.show_water is False


def test_hovering_an_area_explains_it(win, example_file):
    win.open_file(str(example_file))
    win.go(2)
    mp = win.map_page
    text = mp.hover_text("bp:11")
    assert "XI. kerület" in text and win.state.assignment()["bp:11"] in text and "click" in text
    gyulai = next(a for a in win.state.grey_areas() if a.name == "Gyulai")
    assert "No KAM" in mp.hover_text(gyulai.id)  # official mode: grey
    win.state.set_fill_mode("neighbour")
    assert "not in the file" in mp.hover_text(gyulai.id)


def test_step_chips_navigate_only_where_possible(win, example_file):
    chips = win.stepper.labels
    assert not chips[1].isEnabled() and not chips[2].isEnabled()  # nothing loaded yet
    win.open_file(str(example_file))
    assert chips[0].isEnabled() and not chips[1].isEnabled() and chips[2].isEnabled()
    chips[2].click()
    assert win.stack.currentIndex() == 2
    chips[0].click()
    assert win.stack.currentIndex() == 0
    win.go(2)  # going forward through go() still works
    assert win.stack.currentIndex() == 2


def test_outdated_list_choices_and_updated_list(win, tmp_path, example_file, monkeypatch):
    win.open_file(str(example_file))
    page = win.check_page
    assert not page.list_box.isHidden() and "outdated" in page.list_title.text()
    assert page.mode_official.isChecked()
    grey = [a for a in win.state.national_areas() if a.id not in win.state.assignment()]
    assert len(grey) == 6
    page.mode_neighbour.setChecked(True)
    assert win.state.settings.fill_mode == "neighbour"
    assert all(a.id in win.state.assignment() for a in win.state.national_areas())
    assert settings.load().fill_mode == "neighbour"  # remembered
    page.mode_official.setChecked(True)

    target = tmp_path / "updated.xlsx"
    monkeypatch.setattr("kam_map.ui.pages.QFileDialog.getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(QMessageBox, "clickedButton", lambda self: self.buttons()[0])  # "Open it now"
    page._save_updated_list()
    assert target.exists()
    assert win.state.book.path == target  # the updated list is now open
    assert win.state.grey_areas() == []
    assert page.list_box.isHidden()
