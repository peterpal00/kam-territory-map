"""Read spreadsheets and find the region and KAM columns.

Handles .xlsx/.xlsm (openpyxl), .xls (xlrd), .ods (odfpy) and .csv/.txt
(any common delimiter and encoding). The header row does not have to be the
first row, and the right sheet is picked automatically.
"""

from __future__ import annotations

import csv
import io
import warnings
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import names
from .matching import Row

EXCEL_SUFFIXES = {".xlsx", ".xlsm", ".xls", ".ods"}
TEXT_SUFFIXES = {".csv", ".txt", ".tsv"}
SUPPORTED_SUFFIXES = EXCEL_SUFFIXES | TEXT_SUFFIXES

DEFAULT_REGION_NAMES = ["Small Region", "Small region", "Kistérség", "Region", "Régió", "Terület", "Járás",
                        "Kerület", "District", "Area"]
DEFAULT_KAM_NAMES = ["KAM", "Key Account Manager", "Account Manager", "Képviselő", "Felelős", "Owner",
                     "Manager", "Sales Rep"]


class ReadError(Exception):
    """A problem the user can understand (shown as-is in the app)."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail


@dataclass
class Sheet:
    name: str
    columns: list[str]
    data: pd.DataFrame  # all cells as text, header removed
    header_row: int  # 1-based row number of the header in the file
    row_numbers: list[int]  # 1-based row number in the file of every data row

    def rows(self, region_col: str, kam_col: str) -> list[Row]:
        pairs = zip(self.row_numbers, self.data[region_col], self.data[kam_col], strict=True)
        return [Row(n, _cell(r), _cell(k)) for n, r, k in pairs]


@dataclass
class Workbook:
    path: Path
    sheets: list[Sheet]

    def sheet(self, name: str) -> Sheet:
        return next(s for s in self.sheets if s.name == name)


def _cell(v: object) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        if pd.isna(v):
            return ""
        if v.is_integer():
            return str(int(v))
    s = str(v).strip()
    return "" if s.lower() == "nan" else s


def _read_text(path: Path) -> dict[str, pd.DataFrame]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if not text.strip():
        return {}
    try:
        dialect = csv.Sniffer().sniff(text[:20000], delimiters=",;\t|")
        sep = dialect.delimiter
    except csv.Error:
        sep = ";" if text.count(";") > text.count(",") else ","
    df = pd.read_csv(io.StringIO(text), sep=sep, header=None, dtype=str, keep_default_na=False,
                     skip_blank_lines=False, engine="python")
    return {path.stem: df}


def _read_excel(path: Path) -> dict[str, pd.DataFrame]:
    # calamine (Rust) reads .xlsx, .xlsm, .xls and .ods alike and copes with odd files well.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)  # pandas/calamine merged-cell notice
            return pd.read_excel(path, sheet_name=None, header=None, dtype=object, engine="calamine")
    except Exception:  # noqa: BLE001 - fall back to openpyxl for exotic .xlsx files
        if path.suffix.lower() not in (".xlsx", ".xlsm"):
            raise
        return pd.read_excel(path, sheet_name=None, header=None, dtype=object, engine="openpyxl")


def _header_row(df: pd.DataFrame) -> int:
    """0-based index of the most header-like row among the first 30."""
    best, best_score = 0, -1.0
    wanted = {names.fold(n) for n in DEFAULT_REGION_NAMES + DEFAULT_KAM_NAMES}
    for i in range(min(30, len(df))):
        cells = [_cell(v) for v in df.iloc[i].tolist()]
        texts = [c for c in cells if c and not _is_number(c)]
        if not texts:
            continue
        score = len(texts) + 10 * sum(1 for c in texts if names.fold(c) in wanted)
        if score > best_score:
            best, best_score = i, score
    return best


def _is_number(s: str) -> bool:
    try:
        float(s.replace(",", ".").replace(" ", ""))
        return True
    except ValueError:
        return False


def _make_sheet(name: str, df: pd.DataFrame) -> Sheet | None:
    df = df.dropna(how="all", axis=1).dropna(how="all", axis=0)
    if df.empty or df.shape[1] < 2:
        return None
    h = _header_row(df.reset_index(drop=True))
    header_cells = [_cell(v) for v in df.iloc[h].tolist()]
    columns, seen = [], {}
    for i, c in enumerate(header_cells):
        c = c or f"Column {i + 1}"
        if c in seen:
            seen[c] += 1
            c = f"{c} ({seen[c]})"
        else:
            seen[c] = 1
        columns.append(c)
    data = df.iloc[h + 1:].copy()
    numbers = [int(i) + 1 for i in data.index]
    data.columns = columns
    data = data.map(_cell).reset_index(drop=True)
    return Sheet(name=str(name), columns=columns, data=data, header_row=int(df.index[h]) + 1,
                 row_numbers=numbers)


def read_workbook(path: str | Path) -> Workbook:
    path = Path(path)
    suffix = path.suffix.lower()
    if not path.exists():
        raise ReadError("not_found", str(path))
    if suffix not in SUPPORTED_SUFFIXES:
        raise ReadError("unsupported", suffix or path.name)
    try:
        frames = _read_text(path) if suffix in TEXT_SUFFIXES else _read_excel(path)
    except PermissionError as exc:
        raise ReadError("locked", str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - every parser has its own error types
        raise ReadError("broken", f"{type(exc).__name__}: {exc}") from exc
    sheets = [s for name, df in frames.items() if (s := _make_sheet(name, df)) is not None]
    if not sheets:
        raise ReadError("empty")
    return Workbook(path, sheets)


# --------------------------------------------------------------------------- column guessing


def _by_name(columns: list[str], preferred: list[str]) -> str | None:
    folded = {names.fold(c): c for c in columns}
    for p in preferred:
        if names.fold(p) in folded:
            return folded[names.fold(p)]
    for p in preferred:  # "KAM name", "Small Region (HU)" ...
        fp = names.fold(p)
        for fc, c in folded.items():
            if len(fp) >= 3 and f" {fp} " in f" {fc} ":
                return c
    return None


def guess_columns(sheet: Sheet, lookup, region_pref: list[str] | None = None,
                  kam_pref: list[str] | None = None) -> tuple[str | None, str | None]:
    """Return (region column, KAM column).

    ``lookup`` is a callable returning an area id or None for a value; it is
    used when no column has a familiar name.
    """
    region = _by_name(sheet.columns, (region_pref or []) + DEFAULT_REGION_NAMES)
    kam = _by_name([c for c in sheet.columns if c != region], (kam_pref or []) + DEFAULT_KAM_NAMES)
    if region is None:
        best, best_hits = None, 0
        for c in sheet.columns:
            vals = [v for v in sheet.data[c].head(400) if v]
            hits = sum(1 for v in vals if lookup(v))
            if hits > best_hits:
                best, best_hits = c, hits
        region = best if best_hits >= 3 else None
    if kam is None:
        best, best_score = None, 0.0
        for c in sheet.columns:
            if c == region:
                continue
            vals = [v for v in sheet.data[c] if v]
            if len(vals) < 3 or any(_is_number(v) for v in vals[:50]):
                continue
            uniq = len(set(vals))
            if 1 <= uniq <= 40 and uniq < len(vals):
                score = len(vals) / uniq
                if score > best_score:
                    best, best_score = c, score
        kam = best
    return region, kam


def best_sheet(book: Workbook, lookup, region_pref=None, kam_pref=None) -> Sheet:
    """The sheet whose guessed region column matches the most areas."""
    def score(s: Sheet) -> tuple[int, int]:
        r, k = guess_columns(s, lookup, region_pref, kam_pref)
        hits = sum(1 for v in s.data[r] if v and lookup(v)) if r else 0
        return (hits + (1 if k else 0), len(s.data))

    return max(book.sheets, key=score)
