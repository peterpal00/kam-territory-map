"""Areas missing from the file: official mode (grey) or neighbour mode (filled), and the updated list.

Besides the concrete case (the region list real data providers use, which lacks the
areas created in 2004 and 2007), these tests check the rule as a property on every
area and on random gaps, so a change that breaks it anywhere is caught.
"""

import random

import pytest

from kam_map.matching import Row, match_rows
from kam_map.settings import Settings
from kam_map.state import LEAVE_GREY, AppState

# Areas created in 2004/2007 that a 1997-style data source does not list (the user's real file lacks these).
NEWER_AREAS = [
    "Szentlőrinci", "Békési", "Gyulai", "Abaúj-Hegyközi", "Bodrogközi", "Mezőcsáti", "Tokaji", "Abai", "Adonyi",
    "Ercsi", "Pannonhalmai", "Derecske-Létavértesi", "Hajdúhadházi", "Bélapátfalvai", "Veresegyházi", "Érdi",
    "Balatonföldvári", "Kadarkúti", "Ibrány-Nagyhalászi", "Záhonyi", "Mezőtúri", "Devecseri", "Hévízi", "Pacsai",
    "Zalakarosi",
]


def kam_by_county(area) -> str:
    """Every county belongs to one KAM: territories are contiguous, like in real life."""
    return f"KAM-{sum(map(ord, area.county)) % 4}"


def state_for(geo, rows, mode="neighbour") -> AppState:
    s = AppState(Settings(fill_mode=mode), geo)
    s.result = match_rows(geo, [Row(i + 2, r, k) for i, (r, k) in enumerate(rows)], "kisterseg")
    return s


@pytest.fixture(scope="module")
def areas(geo):
    return list(geo.schemes["kisterseg"].areas)


def test_real_world_file_has_no_grey_holes(geo, areas):
    """The user's case: a provider list without the 25 newer areas → nothing stays grey."""
    rows = [(a.name, kam_by_county(a)) for a in areas if a.name.replace("–", "-") not in NEWER_AREAS]
    s = state_for(geo, rows)
    assert len(s.grey_areas()) == 25
    assignment = s.assignment()
    assert [a.name for a in areas if a.id not in assignment] == []
    for a in s.grey_areas():  # same county -> same KAM here
        assert assignment[a.id] == kam_by_county(a), a.name
    assert s.unsure_fills() == []


@pytest.mark.parametrize("seed", range(6))
def test_any_gap_is_filled_from_a_same_county_neighbour(geo, areas, seed):
    rng = random.Random(seed)
    kams = {a.id: rng.choice("ABC") for a in areas}  # deliberately messy territories
    missing = set(rng.sample([a.id for a in areas], 40))
    s = state_for(geo, [(a.name, kams[a.id]) for a in areas if a.id not in missing])
    file_assign = s.file_assignment()
    assignment = s.assignment()
    unsure = {a.id for a in s.unsure_fills()}
    for area_id in missing:
        a = geo.area(area_id)
        same = [n for n in a.neighbours if n in file_assign and geo.area(n).county == a.county]
        others = [n for n in a.neighbours if n in file_assign]
        pool = same or others
        if not pool:
            assert area_id not in assignment  # nothing to copy from: grey is the honest answer
            continue
        assert assignment[area_id] == file_assign[pool[0]], a.name  # longest shared border wins
        assert (area_id in unsure) == (len({file_assign[n] for n in pool}) > 1), a.name


def test_every_area_has_a_same_county_neighbour(areas):
    """If this ever fails (new map data), the fill rule falls back to any neighbour; check it on purpose."""
    by_id = {a.id: a for a in areas}
    lonely = [a.name for a in areas if not any(by_id[n].county == a.county for n in a.neighbours)]
    assert lonely == []


def test_user_choice_wins_and_is_saved(geo, areas):
    rows = [(a.name, kam_by_county(a)) for a in areas if a.name != "Gyulai"]
    s = state_for(geo, rows)
    gyulai = next(a for a in areas if a.name == "Gyulai")
    choices = s.link_choices(gyulai)
    assert choices and all(c.id in s.file_assignment() for c in choices)
    assert [c.county for c in choices][0] == gyulai.county
    s.link_area(gyulai.id, LEAVE_GREY)
    assert gyulai.id not in s.assignment()
    assert s.settings.area_links[gyulai.id] == LEAVE_GREY
    other = choices[-1]
    s.link_area(gyulai.id, other.id)
    assert s.assignment()[gyulai.id] == s.file_assignment()[other.id]
    s.link_area(gyulai.id, None)
    assert s.assignment()[gyulai.id] == s.file_assignment()[s.fill_suggestion(gyulai)[0].id]


def test_filled_areas_are_marked_only_in_the_preview(geo, areas):
    rows = [(a.name, kam_by_county(a)) for a in areas if a.name != "Gyulai"]
    s = state_for(geo, rows)
    gyulai = next(a for a in areas if a.name == "Gyulai")
    assert s.spec("hungary").filled == {gyulai.id}
    assert s.spec("hungary", preview=False).filled == set()
    s.set_override(gyulai.id, "Somebody")  # a hand change replaces the "filled" marker
    assert s.spec("hungary").filled == set()


def test_official_mode_is_the_default_and_keeps_missing_areas_grey(geo, areas):
    rows = [(a.name, kam_by_county(a)) for a in areas if a.name.replace("–", "-") not in NEWER_AREAS]
    s = state_for(geo, rows, mode="official")
    assert Settings().fill_mode == "official"
    assert len([a for a in areas if a.id not in s.assignment()]) == 25
    assert s.unsure_fills() == [] and s.filled_areas() == set()
    st = s.list_status()
    assert st == {"total": 174, "in_file": 149, "missing": 25, "outdated": True, "scheme": "kisterseg"}
    s.set_fill_mode("neighbour")
    assert all(a.id in s.assignment() for a in areas)


def test_a_chosen_neighbour_works_in_both_modes(geo, areas):
    rows = [(a.name, kam_by_county(a)) for a in areas if a.name != "Gyulai"]
    gyulai = next(a for a in areas if a.name == "Gyulai")
    for mode in ("official", "neighbour"):
        s = state_for(geo, rows, mode=mode)
        n = s.link_choices(gyulai)[0]
        s.link_area(gyulai.id, n.id)
        assert s.assignment()[gyulai.id] == s.file_assignment()[n.id]


@pytest.mark.parametrize("missing, outdated", [(0, False), (3, False), (5, True), (60, True), (80, False)])
def test_outdated_detection(geo, areas, missing, outdated):
    rng = random.Random(missing)
    gone = set(rng.sample([a.id for a in areas], missing))
    s = state_for(geo, [(a.name, "A") for a in areas if a.id not in gone], mode="official")
    assert s.list_status()["outdated"] is outdated


@pytest.mark.parametrize("seed", range(3))
def test_updated_list_round_trip(tmp_path, geo, areas, seed):
    """Saving the updated list and opening it again gives a complete map with nothing to fix."""
    from kam_map.export_list import write_updated_list
    from tests.conftest import write_table  # noqa: F401  (keeps the helper import path checked)

    rng = random.Random(seed)
    kams = {a.id: rng.choice(["Anna", "Bence", "Csilla"]) for a in areas}
    gone = set(rng.sample([a.id for a in areas], 25))
    rows = [(a.name.lower().replace("i", "i"), kams[a.id]) for a in areas if a.id not in gone]
    rows += [(f"Budapest {r}-i", "Anna") for r in ("I", "II", "XI")]
    s = state_for(geo, rows, mode="official")
    s.region_col, s.kam_col = "Small Region", "KAM"
    path = write_updated_list(s, tmp_path / "updated.xlsx")

    s2 = AppState(Settings(), geo)
    s2.load_file(path)
    assert (s2.region_col, s2.kam_col, s2.scheme) == ("Small Region", "KAM", "kisterseg")
    assert s2.result.issues == []
    assert s2.grey_areas() == [] and s2.list_status()["outdated"] is False
    new = s2.file_assignment()
    for a in areas:
        if a.id in gone:
            sug = s.fill_suggestion(a)
            assert new[a.id] == (sug[1] if sug else ""), a.name
        else:
            assert new[a.id] == kams[a.id], a.name
    assert new["bp:11"] == "Anna" and "bp:12" not in new  # districts without a KAM stay empty
