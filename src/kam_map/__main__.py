"""Start the app: ``python -m kam_map`` or the packaged executable."""

from __future__ import annotations

import sys
from importlib import resources


def main(argv: list[str] | None = None) -> int:
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from . import settings
    from .state import AppState
    from .ui.main_window import MainWindow

    argv = sys.argv if argv is None else argv
    if "--self-test" in argv:
        return self_test(argv[argv.index("--self-test") + 1:])
    if "--e2e" in argv:
        from .e2e import run

        rest = argv[argv.index("--e2e") + 1:]
        return run(rest[0], rest[1])
    app = QApplication(argv)
    app.setApplicationName(settings.APP_NAME)
    icon_file = resources.files("kam_map").joinpath("data/icon.png")
    icon = QIcon(str(icon_file)) if icon_file.is_file() else None
    if icon:
        app.setWindowIcon(icon)
    state = AppState(settings.load())
    win = MainWindow(state, icon)
    win.show()
    files = [a for a in argv[1:] if not a.startswith("-")]
    if files:
        win.open_file(files[0])
    return app.exec()


def self_test(args: list[str]) -> int:
    """Used by the release build: prove the packaged program has its data, fonts and Qt parts."""
    import os
    import tempfile
    from pathlib import Path

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["KAM_MAP_SETTINGS_DIR"] = tempfile.mkdtemp()
    from PySide6.QtWidgets import QApplication

    from . import render, settings
    from .geodata import load
    from .state import AppState
    from .ui.main_window import MainWindow

    out = Path(args[0]) if args else Path(tempfile.mkdtemp())
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    state = AppState(settings.Settings(language="en"), load())
    win = MainWindow(state)
    win.show()
    app.processEvents()
    geo = state.geo
    areas = list(geo.schemes["kisterseg"].areas) + list(geo.districts)
    assignment = {a.id: ("A" if i % 2 else "B") for i, a in enumerate(areas)}
    legend = [render.LegendEntry("A", "A", "#0B5CB5", "a"), render.LegendEntry("B", "B", "#F26B0F", "b")]
    for which in ("budapest", "hungary"):
        spec = render.MapSpec(which, list(geo.schemes["kisterseg"].areas) + list(geo.districts_coarse),
                              list(geo.districts if which == "budapest" else geo.districts_coarse),
                              assignment, legend, settings.MapStyle())
        for fmt in render.EXPORT_FORMATS:
            path = render.save(render.render(spec, geo), out / f"{which}.{fmt}", fmt, 1)
            if path.stat().st_size < 5000:
                return 1
    win.close()
    print(f"self-test ok: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
