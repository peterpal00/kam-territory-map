"""Make the README screenshots from the real app, using the example file.

Usage:  QT_QPA_PLATFORM=offscreen uv run python tools/make_screenshots.py [language]
Writes docs/images/*.png. Uses a temporary settings folder, so your own
settings are not touched.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
EXAMPLE = ROOT / "examples" / "example_territories.xlsx"


def main() -> None:
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    os.environ["KAM_MAP_SETTINGS_DIR"] = tempfile.mkdtemp()
    from PySide6.QtWidgets import QApplication

    from kam_map import render, settings
    from kam_map.matching import IssueKind
    from kam_map.settings import TextBox
    from kam_map.state import AppState
    from kam_map.ui.main_window import MainWindow

    OUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    st = settings.Settings(language=lang)
    state = AppState(st)
    win = MainWindow(state)
    win.resize(1360, 880)
    win.show()

    def shot(name: str) -> None:
        for _ in range(5):
            app.processEvents()
        if win.stack.currentIndex() == 2:
            win.map_page.view._redraw()  # draw at the final widget size
            app.processEvents()
        win.grab().save(str(OUT / f"{name}.png"))
        print("wrote", name)

    shot(f"{lang}_1_choose_file")
    win.open_file(str(EXAMPLE))
    win.check_page.tabs.setCurrentIndex(0)
    shot(f"{lang}_2_check_data")
    win.check_page.tabs.setCurrentIndex(1)
    shot(f"{lang}_3_grey_areas")
    # accept the obvious suggestion so the maps are complete
    for issue in state.result.issues:
        if issue.kind == IssueKind.UNKNOWN_REGION and issue.suggestions:
            state.decide(issue, area=issue.suggestions[0])
    win.go(2)
    shot(f"{lang}_4_map_budapest")
    state.set_override("bp:17", state.kams()[1])
    win.map_page.redraw()
    shot(f"{lang}_5_manual_change")
    state.undo_override("bp:17")
    win.map_page.tabbar.setCurrentIndex(1)
    shot(f"{lang}_6_map_hungary")

    # Finished pictures, exactly as saved by the app.
    st.budapest.texts = []
    for which in ("budapest", "hungary"):
        r = render.render(state.spec(which, preview=False), state.geo)
        render.save(r, OUT / f"{lang}_result_{which}.png", "png", 1)
    st.budapest.subtitle = "Q1 2027" if lang == "en" else "2027. I. negyedév"
    st.budapest.texts = [TextBox("New office!" if lang == "en" else "Új iroda!", 0.80, 0.12, 22, "#D7263D")]
    r = render.render(state.spec("budapest", preview=False), state.geo)
    render.save(r, OUT / f"{lang}_result_budapest_texts.png", "png", 1)
    win.close()


if __name__ == "__main__":
    main()
