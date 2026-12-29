"""File in, pictures out: the whole workflow without the GUI."""

import pytest
from PIL import Image

from kam_map import render, settings
from kam_map.matching import IssueKind
from kam_map.state import AppState
from tests.conftest import write_table

pytestmark = pytest.mark.integration


def test_example_file_end_to_end(tmp_path, geo, example_file):
    state = AppState(settings.Settings(language="en"), geo)
    state.load_file(example_file)
    assert state.sheet.name == "Small regions"
    assert (state.region_col, state.kam_col) == ("Small Region", "KAM")
    r = state.result
    kinds = sorted(i.kind.value for i in r.issues)
    assert kinds == sorted([IssueKind.NO_SUCH_DISTRICT.value, IssueKind.UNKNOWN_REGION.value,
                            IssueKind.EMPTY_KAM.value, IssueKind.SUMMARY_ROW.value])
    assert r.matched_rows == r.total_rows - 3
    assert {a.name for a in state.grey_areas()} >= {"Gyulai", "Békési"}
    assert all(state.assignment().get(f"bp:{n}") for n in range(1, 24))

    for which in ("budapest", "hungary"):
        for fmt in render.EXPORT_FORMATS:
            out = render.save(render.render(state.spec(which, preview=False), geo),
                              tmp_path / f"{which}.{fmt}", fmt, 1)
            assert out.stat().st_size > 5000
    assert Image.open(tmp_path / "hungary.png").size == (1536, 1024)


def test_settings_survive_a_restart(tmp_path, geo, example_file):
    s1 = AppState(settings.load(), geo)
    s1.load_file(example_file)
    issue = next(i for i in s1.result.issues if i.kind == IssueKind.UNKNOWN_REGION)
    s1.decide(issue, area=issue.suggestions[0])
    s1.set_color("Anna", "#101010")
    s1.settings.budapest.title = "Saved title"
    settings.save(s1.settings)

    s2 = AppState(settings.load(), geo)
    s2.load_file(example_file)
    assert not any(i.kind == IssueKind.UNKNOWN_REGION for i in s2.result.issues)
    assert s2.color("Anna") == "#101010"
    assert s2.spec("budapest").style.title == "Saved title"


@pytest.mark.parametrize("suffix", [".xlsx", ".csv", ".ods", ".xls"])
def test_renamed_columns_other_order_and_formats(tmp_path, geo, suffix):
    """A future file: other column names and order, no '-i' endings, járás-style names mixed in."""
    rows = [["Felelős", "Összeg", "Terület"],
            ["Anna", 1, "Baja"], ["Anna", 2, "Kalocsa"], ["Bence", 3, "XI. kerület"],
            ["Bence", 4, "Budapest 12"], ["Csilla", 5, "Szeged"], ["Csilla", 6, "Hódmezővásárhely"]]
    path = write_table(tmp_path / f"future{suffix}", rows)
    state = AppState(settings.Settings(), geo)
    state.load_file(path)
    assert (state.region_col, state.kam_col) == ("Terület", "Felelős")
    assert state.result.issues == []
    assert len(state.file_assignment()) == 6


def test_jaras_file_switches_the_map(tmp_path, geo):
    rows = [["Járás", "KAM"], ["Hegyháti járás", "A"], ["Cigándi járás", "B"], ["Bólyi járás", "A"],
            ["Kunhegyesi járás", "B"], ["Budapest XI-i", "A"]]
    state = AppState(settings.Settings(), geo)
    state.load_file(write_table(tmp_path / "j.xlsx", rows))
    assert state.scheme == "jaras"
    assert state.result.issues == []
    state.choose_scheme("kisterseg")  # the user can still force the old system
    assert state.scheme == "kisterseg"
    assert len(state.result.issues) >= 2
