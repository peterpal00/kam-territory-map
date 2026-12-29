import pytest

from kam_map.matching import IssueKind, Matcher, Row, apply_decisions, detect_scheme, match_rows


def rows(*pairs):
    return [Row(i + 2, r, k) for i, (r, k) in enumerate(pairs)]


@pytest.fixture(scope="module")
def ks(geo):
    return Matcher(geo, "kisterseg")


def name_of(geo, area_id):
    return geo.area(area_id).name


def test_every_official_name_matches_itself(geo):
    for key, scheme in geo.schemes.items():
        m = Matcher(geo, key)
        for a in scheme.areas:
            assert m.lookup(a.name) == a.id, a.name
            assert m.lookup(a.name + (" kistérség" if key == "kisterseg" else " járás")) == a.id


@pytest.mark.parametrize(
    "written, official",
    [
        ("Bacsalmasi", "Bácsalmási"),
        ("Janoshalmi", "Jánoshalmai"),
        ("Kiskunfelegyhazi", "Kiskunfélegyházai"),
        ("Szeghalmi", "Szeghalomi"),
        ("Morahalmi", "Mórahalomi"),
        ("Petervasari", "Pétervásárai"),
        ("Baktaloranthazi", "Baktalórántházai"),
        ("Nyiregyhazi", "Nyíregyházai"),
        ("Kapuvari", "Kapuvár-Beledi"),
        ("Soproni", "Sopron-Fertődi"),
        ("Hodmezovasarhelyi", "Hódmezővásárhelyi"),
        ("SZEKESFEHERVARI", "Székesfehérvári"),
        ("  Gyori  ", "Győri"),
        ("Tatai", "Tatai"),
        ("Tatabanyai", "Tatabányai"),
        ("Baja", "Bajai"),
    ],
)
def test_loose_spellings(geo, ks, written, official):
    hit = ks.lookup(written)
    assert hit is not None, written
    assert name_of(geo, hit).replace("–", "-") == official


@pytest.mark.parametrize("written", ["Budapest XI-i", "XI. kerület", "Budapest 11", "Bp. XI."])
def test_budapest_spellings(ks, written):
    assert ks.lookup(written) == "bp:11"


def test_unknown_names_get_suggestions(geo, ks):
    assert ks.lookup("Szegedd") is None
    assert name_of(geo, ks.suggest("Szegedd")[0]) == "Szegedi"
    assert ks.suggest("Budapest XXIV-i") == []


def test_match_rows_reports_every_kind(geo):
    r = match_rows(geo, rows(
        ("Bajai", "Anna"),
        ("Budapest XI-i", "Bence"),
        ("Budapest XXIV-i", "Anna"),
        ("Szegedd", "Bence"),
        ("Pecsi", ""),
        ("", "Anna"),
        ("Bajai", "Bence"),  # conflict
        ("bajai", "anna"),  # same KAM, different case: silently fine
        ("Total Result", ""),
        ("", ""),  # blank line: ignored
    ))
    kinds = [i.kind for i in r.issues]
    assert kinds == [IssueKind.NO_SUCH_DISTRICT, IssueKind.UNKNOWN_REGION, IssueKind.EMPTY_KAM,
                     IssueKind.EMPTY_REGION, IssueKind.CONFLICT, IssueKind.SUMMARY_ROW]
    assert r.total_rows == 8
    assert r.matched_rows == 2
    assert r.assignments["bp:11"] == "Bence"
    assert r.kams == ["Anna", "Bence"]
    conflict = r.issues[4]
    assert conflict.other_kam == "Anna" and conflict.row.number == 8


def test_whole_budapest_fills_the_other_districts(geo):
    r = match_rows(geo, rows(("Budapest", "Anna"), ("Budapest XI-i", "Bence")))
    assert r.assignments["bp:11"] == "Bence"
    assert sum(1 for k, v in r.assignments.items() if k.startswith("bp:") and v == "Anna") == 22


def test_decisions_are_applied(geo):
    r = match_rows(geo, rows(("Bajai", "Anna"), ("Szegedd", "Bence"), ("Pecsi", ""), ("Bajai", "Bence")))
    unknown, empty, conflict = r.issues
    assert "kisterseg" in unknown.suggestions[0]
    unknown.choose_area = unknown.suggestions[0]
    empty.choose_kam = "Anna"
    conflict.choose_kam = "Bence"
    out = apply_decisions(r)
    assert out[unknown.suggestions[0]] == "Bence"
    assert out[empty.suggestions[0]] == "Anna"
    assert out[conflict.suggestions[0]] == "Bence"


def test_skipped_decisions_change_nothing(geo):
    r = match_rows(geo, rows(("Bajai", "Anna"), ("Szegedd", "Bence")))
    assert apply_decisions(r) == r.assignments


def test_aliases_win(geo):
    m = Matcher(geo, "kisterseg", {"Szegedd": "bp:5"})
    assert m.lookup("szegedd") == "bp:5"


def test_scheme_detection(geo):
    old_style = ["Bajai", "Sasdi", "Csepregi", "Lengyeltoti", "Polgari", "Budapest XI-i"]
    assert detect_scheme(geo, old_style) == "kisterseg"
    new_style = ["Hegyháti járás", "Cigándi járás", "Kunhegyesi járás", "Bólyi járás", "Szentlőrinci"]
    assert detect_scheme(geo, new_style) == "jaras"
    assert detect_scheme(geo, []) == "kisterseg"


def test_number_of_rows_can_change(geo):
    """Fewer rows than areas -> the rest is simply unassigned; nothing breaks."""
    r = match_rows(geo, rows(("Bajai", "Anna")))
    ids = [a.id for a in geo.schemes[r.scheme].areas]
    assert len(r.unassigned(ids)) == len(ids) - 1
