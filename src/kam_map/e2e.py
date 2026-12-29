"""End-to-end run of the real app: ``<program> --e2e <excel file> <output folder>``.

Opens the real main window on the real desktop, loads the Excel file the same
way a drop does, accepts the suggested fixes, opens both maps and saves them
through the same code as the "Save map" button. It also writes:

* ``screen_*.png``   pictures of the window at every step (for a human to look at)
* ``probe_*.png``    the maps without labels, rivers and borders, for exact colour checks
* ``manifest.json``  where each area is on the probe pictures, and the colour of each KAM

``tests/e2e/verify.py`` then checks the pictures against what the example file says.
The exit code is 0 only if every step worked.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import traceback
from dataclasses import replace
from pathlib import Path


def run(excel: str, out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    log = (out / "e2e.log").open("w", encoding="utf-8")

    def say(msg: str) -> None:
        log.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
        log.flush()

    try:
        return _run(Path(excel), out, say)
    except Exception:  # noqa: BLE001 - the log must say what went wrong
        say("FAILED\n" + traceback.format_exc())
        return 1
    finally:
        log.close()


def _run(excel: Path, out: Path, say) -> int:
    os.environ["KAM_MAP_SETTINGS_DIR"] = tempfile.mkdtemp(prefix="kam-e2e-")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from PySide6.QtWidgets import QApplication

    from . import __version__, render, settings, version_label
    from .matching import IssueKind
    from .state import AppState
    from .ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    say(f"version {__version__}, Qt platform: {app.platformName()}")
    state = AppState(settings.Settings(language="en"))
    win = MainWindow(state)
    win.resize(1360, 880)
    win.show()

    def pump(seconds: float = 0.3) -> None:
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.02)

    def screen(name: str) -> None:
        pump()
        if win.stack.currentIndex() == 2:
            win.map_page.view._redraw()
            pump()
        path = out / f"screen_{name}.png"
        if not win.grab().save(str(path)):
            raise RuntimeError(f"could not save {path}")
        say(f"screenshot {path.name}")

    screen("1_start")
    win.open_file(str(excel))
    if win.stack.currentIndex() != 1:
        raise RuntimeError("the file did not open: " + win.file_page.error.text())
    r = state.result
    say(f"sheet={state.sheet.name!r} region={state.region_col!r} kam={state.kam_col!r} scheme={state.scheme} "
        f"rows={r.total_rows} placed={r.matched_rows} issues={[i.kind.value for i in r.issues]}")
    screen("2_check")
    win.check_page._accept_all()
    win.go(2)
    screen("3_budapest")
    win.map_page.tabbar.setCurrentIndex(1)
    screen("4_hungary")

    manifest = {"version": __version__, "version_label": version_label("en"),
                "window_title": win.windowTitle(), "platform": app.platformName(), "kam_colors": {},
                "result": {"sheet": state.sheet.name, "region_column": state.region_col,
                           "kam_column": state.kam_col, "scheme": state.scheme, "rows": r.total_rows,
                           "placed": r.matched_rows, "issues": sorted(i.kind.value for i in r.issues),
                           "unknown_fixed": sum(1 for i in r.issues
                                                if i.kind == IssueKind.UNKNOWN_REGION and i.choose_area)},
                "maps": {}}
    manifest["kam_colors"] = {k: state.color(k) for k in state.kams()}
    for which in ("budapest", "hungary"):
        files = {}
        for fmt in ("png", "pdf"):
            state.settings.export_format, state.settings.export_scale = fmt, 1
            p = win.map_page._export(which, out / f"{which}.{fmt}")
            files[fmt] = p.name
            say(f"saved {p.name} ({p.stat().st_size} bytes)")
        # probe picture: same map, nothing drawn on top of the areas
        style = state.settings.style(which)
        bare = replace(style, show_labels=False, show_water=False, show_counties=False, texts=[])
        spec = replace(state.spec(which, preview=False), style=bare)
        rendered = render.render(spec, state.geo)
        FigureCanvasAgg(rendered.figure).draw()
        height = rendered.figure.bbox.height
        probes = []
        main_areas = spec.districts if which == "budapest" else [a for a in spec.areas if not a.is_district]
        for a in main_areas:
            ax = rendered.patches[a.id].axes
            x, y = ax.transData.transform(a.label)
            probes.append({"id": a.id, "name": a.name, "x": round(float(x)), "y": round(float(height - y))})
        probe = render.save(rendered, out / f"probe_{which}.png", "png", 1)
        manifest["maps"][which] = {"files": files, "probe": probe.name, "probes": probes}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    win.close()
    pump(0.1)
    say("OK")
    return 0
