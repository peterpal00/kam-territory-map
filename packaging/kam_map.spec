# PyInstaller build description. Run through `make build`.
# Windows: one self-contained .exe.  macOS: a .app bundle (zipped by the Makefile).
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
NAME = "KAM Territory Map"
ICON = str(ROOT / "src" / "kam_map" / "data" / "icon.png")

datas = collect_data_files("kam_map", includes=["data/*", "fonts/*"])

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    datas=datas,
    hiddenimports=["python_calamine", "openpyxl", "matplotlib.backends.backend_agg",
                   "matplotlib.backends.backend_pdf", "matplotlib.backends.backend_svg"],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore",
              "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtMultimedia", "PySide6.QtPdf", "IPython",
              "shapely", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=NAME, console=False, icon=ICON,
              argv_emulation=True)
    coll = COLLECT(exe, a.binaries, a.datas, name=NAME)
    app = BUNDLE(
        coll,
        name=f"{NAME}.app",
        icon=ICON,
        bundle_identifier="io.github.peterpal00.kamterritorymap",
        info_plist={
            "CFBundleShortVersionString": "1.0.0",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
            "CFBundleDocumentTypes": [{
                "CFBundleTypeName": "Spreadsheet",
                "CFBundleTypeRole": "Viewer",
                "LSItemContentTypes": ["org.openxmlformats.spreadsheetml.sheet", "com.microsoft.excel.xls",
                                       "public.comma-separated-values-text",
                                       "org.oasis-open.opendocument.spreadsheet"],
            }],
        },
    )
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name=NAME, console=False, icon=ICON,
              upx=False, runtime_tmpdir=None)
