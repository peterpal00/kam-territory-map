import pytest

from kam_map import names


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Budapest XI-i", 11),
        ("Budapest I-i", 1),
        ("Budapest XXIII-i", 23),
        ("budapest xxiii-i", 23),
        ("XI. kerület", 11),
        ("XI. ker.", 11),
        ("Budapest 11", 11),
        ("Bp. 11.", 11),
        ("Budapest 11. kerület", 11),
        ("Budapest II. kerület", 2),
        ("BUDAPEST VIII", 8),
        ("Budapest 05", 5),
        ("Budapest XXIV-i", None),
        ("Budapest 24", None),
        ("Budapest", None),
        ("Bajai", None),
        ("Szentendrei", None),
        ("", None),
        (None, None),
    ],
)
def test_budapest_district(text, expected):
    assert names.budapest_district(text) == expected


def test_fold_removes_accents_and_case():
    assert names.fold("  Hódmezővásárhelyi  KISTÉRSÉG ") == "hodmezovasarhelyi kisterseg"
    assert names.fold(float("nan")) == ""
    assert names.fold(None) == ""


def test_region_key_drops_kind_words():
    assert names.region_key("Bajai kistérség") == "bajai"
    assert names.region_key("Hegyháti járás") == "hegyhati"
    assert names.region_key("Sopron–Fertődi") == "sopronfertodi"


@pytest.mark.parametrize(
    "seat, written",
    [
        ("Jánoshalma", "janoshalmi"),
        ("Szeghalom", "szeghalmi"),
        ("Mórahalom", "morahalmi"),
        ("Pétervására", "petervasari"),
        ("Baktalórántháza", "baktaloranthazi"),
        ("Győr", "gyori"),
        ("Baja", "bajai"),
        ("Sopron", "soproni"),
    ],
)
def test_seat_variants(seat, written):
    assert written in names.seat_variants(seat)


def test_hyphenated_names_match_each_part():
    keys = names.name_variants("Kapuvár–Beledi", "Kapuvár")
    assert "kapuvari" in keys and "beledi" in keys


@pytest.mark.parametrize("text", ["Total Result", "(empty)", "Összesen", "TOTAL", "Grand total"])
def test_summary_rows(text):
    assert names.looks_like_summary(text)


@pytest.mark.parametrize("text", ["Budapest", "Budapesti kistérség", "BP"])
def test_whole_budapest(text):
    assert names.is_whole_budapest(text)


def test_not_whole_budapest():
    assert not names.is_whole_budapest("Budapest XI-i")
    assert not names.is_whole_budapest("Budaörsi")


def test_nonexistent_district_is_flagged():
    assert names.mentions_budapest_or_number("Budapest XXIV-i")
    assert not names.mentions_budapest_or_number("Bajai")
