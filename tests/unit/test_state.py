import pytest

from kam_map.matching import IssueKind
from kam_map.settings import Settings
from kam_map.state import GREY, LEAVE_GREY, PALETTE, AppState
from tests.conftest import write_table


@pytest.fixture
def state(tmp_path, geo):
    rows = [["Small Region", "KAM"], ["Bajai", "Anna"], ["Kalocsai", "Anna"], ["Budapest XI-i", "Bence"],
            ["Budapest XII-i", "Bence"], ["Szegedd", "Csilla"], ["Gyulai", "Csilla"]]
    s = AppState(Settings(), geo)
    s.load_file(write_table(tmp_path / "t.xlsx", rows))
    return s


def test_load_and_match(state):
    assert (state.region_col, state.kam_col, state.scheme) == ("Small Region", "KAM", "kisterseg")
    assert state.result.matched_rows == 5
    assert [i.kind for i in state.result.issues] == [IssueKind.UNKNOWN_REGION]
    assert state.kams() == ["Anna", "Bence", "Csilla"]
    assert state.settings.recent_files


def test_decision_is_remembered_as_alias(state, geo):
    issue = state.result.issues[0]
    state.decide(issue, area=issue.suggestions[0])
    assert state.settings.aliases["szegedd"] == issue.suggestions[0]
    assert state.assignment()[issue.suggestions[0]] == "Csilla"
    state.rematch()  # next file / next start: no question any more
    assert state.result.issues == []


def test_manual_changes_are_tracked(state):
    baja = next(a for a in state.national_areas() if a.name == "Bajai")
    state.set_override(baja.id, "Bence")
    state.set_override("bp:11", GREY)
    changes = {c.area.id: (c.before, c.after) for c in state.changes()}
    assert changes == {baja.id: ("Anna", "Bence"), "bp:11": ("Bence", None)}
    assert "bp:11" not in state.assignment()
    state.set_override(baja.id, "Anna")  # back to the Excel value = no change
    assert [c.area.id for c in state.changes()] == ["bp:11"]
    state.undo_override("bp:11")
    assert state.changes() == []


def test_new_person_via_override(state):
    state.set_override("bp:1", "Dóra")
    assert state.kams()[-1] == "Dóra"
    assert state.color("Dóra") in PALETTE


def test_grey_areas_are_filled_from_neighbours(state):
    grey = {a.name for a in state.grey_areas()}
    assert "Bajai" not in grey and "Pécsi" in grey
    kalocsa = next(a for a in state.national_areas() if a.name == "Kalocsai")
    neighbour = next(state.geo.area(n) for n in kalocsa.neighbours if state.geo.area(n).name != "Bajai")
    assert kalocsa in state.link_choices(neighbour)
    state.link_area(neighbour.id, kalocsa.id)
    assert state.assignment()[neighbour.id] == "Anna"
    state.link_area(neighbour.id, LEAVE_GREY)
    assert neighbour.id not in state.assignment()
    far = next(a for a in state.national_areas() if a.county == "Vas")  # no file area anywhere near
    assert far.id not in state.assignment()


def test_colours_are_distinct_and_stable(state):
    colors = [state.color(k) for k in state.kams()]
    assert len(set(colors)) == 3
    state.set_color("anna", "#000000")  # case-insensitive
    assert state.color("Anna") == "#000000"


def test_legend_texts_and_names(state):
    state.set_display_name("Anna", "Anna K.")
    state.set_legend_text("budapest", "Bence", "Buda")
    spec = state.spec("budapest")
    assert [(e.name, e.body) for e in spec.legend] == [("Bence", "Buda")]
    hu = state.spec("hungary")
    assert [e.name for e in hu.legend] == ["Anna K.", "Bence", "Csilla"]
    assert hu.legend[0].body.endswith("kistérség")
    assert int(hu.legend[0].body.split()[0]) >= 2  # plus neighbours filled from Anna's areas
    state.set_display_name("Anna", "")
    assert state.display_name("Anna") == "Anna"


def test_column_change_resets_manual_edits(state):
    state.set_override("bp:1", "Anna")
    state.choose_columns("KAM", "Small Region")
    assert state.overrides == {}
    assert state.settings.region_column == "KAM"


def test_same_column_twice_gives_no_result(state):
    state.choose_columns("KAM", "KAM")
    assert state.result is None and state.assignment() == {}
