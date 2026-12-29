import pytest

from kam_map.matching import Matcher
from kam_map.reader import ReadError, best_sheet, guess_columns, read_workbook
from tests.conftest import write_table

ROWS = [
    ["Small Region", "Product A", "TOTAL", "KAM"],
    ["Bajai", 10, 10, "Anna"],
    ["Budapest XI-i", 5, 5, "Bence"],
    ["Pécsi", 7, 7, "Anna"],
    ["Szegedi", 3, 3, "Csilla"],
]


@pytest.fixture(scope="module")
def lookup(geo):
    return Matcher(geo, "kisterseg").lookup


@pytest.mark.parametrize("suffix", [".xlsx", ".xlsm", ".ods", ".csv", ".xls"])
def test_all_formats(tmp_path, lookup, suffix):
    path = write_table(tmp_path / f"t{suffix}", ROWS)
    book = read_workbook(path)
    sheet = best_sheet(book, lookup)
    assert guess_columns(sheet, lookup) == ("Small Region", "KAM")
    rows = sheet.rows("Small Region", "KAM")
    assert [(r.number, r.region, r.kam) for r in rows][:2] == [(2, "Bajai", "Anna"), (3, "Budapest XI-i", "Bence")]
    assert rows[2].region == "Pécsi"  # accents survive every format (csv is cp1250 here)


def test_header_not_in_first_row(tmp_path, lookup):
    path = write_table(tmp_path / "t.xlsx", [["Report 2027 Q1", None, None, None], [None] * 4] + ROWS)
    sheet = read_workbook(path).sheets[0]
    assert sheet.header_row == 3
    assert sheet.rows("Small Region", "KAM")[0].number == 4


def test_renamed_columns_found_by_content(tmp_path, lookup):
    rows = [["Terület neve", "Összeg", "Felelős személy"]] + [[r[0], r[1], r[3]] for r in ROWS[1:]]
    sheet = read_workbook(write_table(tmp_path / "t.xlsx", rows)).sheets[0]
    assert guess_columns(sheet, lookup) == ("Terület neve", "Felelős személy")


def test_saved_preference_wins(tmp_path, lookup):
    rows = [["Small Region", "Old region", "KAM", "KAM 2026"]] + [[r[0], r[0], r[3], "X"] for r in ROWS[1:]]
    sheet = read_workbook(write_table(tmp_path / "t.xlsx", rows)).sheets[0]
    assert guess_columns(sheet, lookup, ["Old region"], ["KAM 2026"]) == ("Old region", "KAM 2026")


def test_case_and_spaces_in_header(tmp_path, lookup):
    rows = [["  small region ", "kam"]] + [[r[0], r[3]] for r in ROWS[1:]]
    sheet = read_workbook(write_table(tmp_path / "t.xlsx", rows)).sheets[0]
    assert guess_columns(sheet, lookup) == ("small region", "kam")


def test_best_sheet_skips_pivot_sheet(tmp_path, lookup):
    pivot = [[None, None], ["KAM", "Sum"], ["Anna", 3], ["Bence", 4], ["Total Result", 7]]
    path = write_table(tmp_path / "t.xlsx", ROWS, sheet="Data", extra_sheets={"Pivot": pivot})
    book = read_workbook(path)
    assert [s.name for s in book.sheets] == ["Pivot", "Data"]
    assert best_sheet(book, lookup).name == "Data"


def test_duplicate_headers_are_made_unique(tmp_path):
    rows = [["KAM", "KAM", "Small Region"], ["A", "B", "Bajai"]]
    sheet = read_workbook(write_table(tmp_path / "t.xlsx", rows)).sheets[0]
    assert sheet.columns == ["KAM", "KAM (2)", "Small Region"]


def test_numbers_are_text_without_decimals(tmp_path):
    rows = [["Small Region", "KAM"], ["Budapest 11", 7.0]]
    sheet = read_workbook(write_table(tmp_path / "t.xlsx", rows)).sheets[0]
    assert sheet.rows("Small Region", "KAM")[0].kam == "7"


@pytest.mark.parametrize(
    "name, content, code",
    [("missing.xlsx", None, "not_found"), ("notes.docx", b"x", "unsupported"),
     ("broken.xlsx", b"not a zip file", "broken"), ("empty.csv", b"", "empty")],
)
def test_friendly_errors(tmp_path, name, content, code):
    path = tmp_path / name
    if content is not None:
        path.write_bytes(content)
    with pytest.raises(ReadError) as exc:
        read_workbook(path)
    assert exc.value.code == code
