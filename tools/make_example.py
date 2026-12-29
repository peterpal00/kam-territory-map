"""Create examples/example_territories.xlsx: made-up data in the expected layout.

All names and numbers are invented. The file also contains a few rows with
typical mistakes, so the "Check data" step has something to show.

Usage:  uv run python tools/make_example.py
"""

from __future__ import annotations

import random
import unicodedata
from pathlib import Path

import pandas as pd

from kam_map.geodata import load
from kam_map.names import ROMAN

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "examples" / "example_territories.xlsx"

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
    for a in geo.schemes["kisterseg"].areas:
        if a.name in LEFT_OUT:
            continue
        rows.append((ascii_name(a.name), kam_for(*a.label)))
    for kam, ds in BUDAPEST.items():
        for d in ds:
            rows.append((f"Budapest {ROMAN[d - 1]}-i", kam))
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
    print(f"wrote {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
