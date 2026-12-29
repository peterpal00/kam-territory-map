"""Write the "updated list": the user's list brought up to the official areas, as an Excel file."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .i18n import tr
from .state import AppState

ADDED_FILL = PatternFill("solid", start_color="FFF4E0", end_color="FFF4E0")


def write_updated_list(state: AppState, path: str | Path) -> Path:
    path = Path(path)
    lang = state.lang
    region_col = state.region_col or "Small Region"
    kam_col = state.kam_col or "KAM"
    wb = Workbook()
    ws = wb.active
    ws.title = tr("updated.sheet", lang)
    ws.append([region_col, kam_col, tr("updated.note", lang)])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in state.updated_list():
        a = row["area"]
        name = f"Budapest {a.name}" if a.is_district else a.name
        note = tr("updated.added", lang) if row["added"] else ""
        ws.append([name, row["kam"], note])
        if row["added"]:
            for cell in ws[ws.max_row]:
                cell.fill = ADDED_FILL
    for i, width in enumerate((30, 22, 60), start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    wb.save(path)
    return path
