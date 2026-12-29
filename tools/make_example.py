"""Create examples/example_territories.xlsx: made-up data in the expected layout.

All names and numbers are invented. The file also contains a few rows with
typical mistakes, so the "Check data" step has something to show.

Usage:  uv run python tools/make_example.py
"""

from __future__ import annotations

import json
import random
import unicodedata
from pathlib import Path

import pandas as pd

from kam_map.geodata import load
from kam_map.names import ROMAN

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "examples" / "example_territories.xlsx"
EXPECTED = ROOT / "tests" / "e2e" / "example_expected.json"

KAMS = ["Anna", "Bence", "Csilla", "Dávid"]
BUDAPEST = {  # district -> KAM (invented split)
    "Anna": [1, 2, 3, 11, 12, 22],
    "Bence": [4, 13, 14, 15, 16],
    "Csilla": [5, 6, 7, 8, 9, 10],
    "Dávid": [17, 18, 19, 20, 21, 23],
}
LEFT_OUT = {"Gyulai", "Békési", "Tokaji", "Záhonyi", "Érdi", "Hévízi"}  # stay grey


def ascii_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).replace("–", "-")


def kam_for(x: float, y: float) -> str:
    if x < 18.3 * 0.68:
        return "Anna"
    if y < 46.9:
        return "Dávid"
    if x > 20.0 * 0.68:
        return "Bence"
    return "Csilla"


def main() -> None:
    rng = random.Random(42)
    geo = load()
    rows = []
    expected: dict[str, str | None] = {}
    for a in geo.schemes["kisterseg"].areas:
        if a.name in LEFT_OUT:
            expected[a.id] = None  # not in the file: must stay grey
            continue
        rows.append((ascii_name(a.name), kam_for(*a.label)))
        expected[a.id] = kam_for(*a.label)
    for kam, ds in BUDAPEST.items():
        for d in ds:
            rows.append((f"Budapest {ROMAN[d - 1]}-i", kam))
            expected[f"bp:{d}"] = kam
    # Areas left out of the file must show the KAM of the neighbour in the same county with the
    # longest shared border (geo.json lists neighbours in that order). Written out here on purpose,
    # independently of the app's own code.
    by_id = {a.id: a for a in geo.schemes["kisterseg"].areas}
    for area_id in [k for k, v in expected.items() if v is None]:
        a = by_id[area_id]
        same = [n for n in a.neighbours if by_id[n].county == a.county and expected.get(n)]
        expected[area_id] = expected[same[0]] if same else None
    rows.sort()
    # Typical mistakes
    rows.insert(40, ("Budapest XXIV-i", "Csilla"))  # no such district
    rows.insert(80, ("Szegedd", "Dávid"))  # typo
    rows.insert(120, ("Szolnoki", ""))  # empty KAM
    data = []
    for region, kam in rows:
        a, b = rng.randint(0, 90000), rng.randint(0, 60000)
        data.append({"Small Region": region, "Product A": a, "Product B": b, "TOTAL": a + b,
                     "Customers": rng.randint(0, 12), "KAM": kam})
    data.append({"Small Region": "Total Result", "Product A": None, "Product B": None,
                 "TOTAL": sum(d["TOTAL"] for d in data), "Customers": None, "KAM": ""})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
        pd.DataFrame(data).to_excel(xw, sheet_name="Small regions", index=False)
        pd.DataFrame({"KAM": KAMS, "Regions": [sum(1 for _, k in rows if k == n) for n in KAMS]}).to_excel(
            xw, sheet_name="Summary", index=False)
    EXPECTED.parent.mkdir(parents=True, exist_ok=True)
    EXPECTED.write_text(json.dumps({
        "_comment": "What the maps must show for examples/example_territories.xlsx. Written by tools/make_example.py "
                    "from the same rules that wrote the file, independently of the app's matching code.",
        "sheet": "Small regions", "region_column": "Small Region", "kam_column": "KAM", "scheme": "kisterseg",
        "issues": sorted(["no_such_district", "unknown_region", "empty_kam", "summary_row"]),
        "areas": expected,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {OUT} ({len(rows)} rows) and {EXPECTED}")


if __name__ == "__main__":
    main()
