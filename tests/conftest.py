import os
from pathlib import Path

import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "Agg")

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "example_territories.xlsx"


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """Never read or write the real user settings."""
    d = tmp_path / "settings"
    monkeypatch.setenv("KAM_MAP_SETTINGS_DIR", str(d))
    return d


@pytest.fixture(scope="session")
def geo():
    from kam_map.geodata import load

    return load()


@pytest.fixture
def example_file():
    assert EXAMPLE.exists(), "run tools/make_example.py"
    return EXAMPLE


def write_table(path: Path, rows: list[list], sheet="Data", extra_sheets: dict | None = None) -> Path:
    """Write rows (first row = header) to xlsx/ods/csv/xls depending on the suffix."""
    df = pd.DataFrame(rows)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df.to_csv(path, header=False, index=False, sep=";", encoding="cp1250")
    elif suffix == ".xls":
        import xlwt

        wb = xlwt.Workbook()
        ws = wb.add_sheet(sheet)
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                ws.write(r, c, v)
        wb.save(str(path))
    else:
        engine = "odf" if suffix == ".ods" else "openpyxl"
        with pd.ExcelWriter(path, engine=engine) as xw:
            for name, extra in (extra_sheets or {}).items():
                pd.DataFrame(extra).to_excel(xw, sheet_name=name, header=False, index=False)
            df.to_excel(xw, sheet_name=sheet, header=False, index=False)
    return path
