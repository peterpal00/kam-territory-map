"""Areas missing from the file are filled from their neighbour, never left as surprising grey holes.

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


def state_for(geo, rows) -> AppState:
    s = AppState(Settings(), geo)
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
