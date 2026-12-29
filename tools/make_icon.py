"""Draw the app icon (src/kam_map/data/icon.png) from the bundled map data."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch  # noqa: E402

from kam_map.geodata import load  # noqa: E402
from kam_map.render import _fit, _path  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "src" / "kam_map" / "data" / "icon.png"
COLORS = ["#0B5CB5", "#12821F", "#F26B0F", "#7B3FA0"]


def main() -> None:
    geo = load()
    fig = Figure(figsize=(10.24, 10.24), dpi=100)
    fig.patch.set_alpha(0)
    fig.patches.append(FancyBboxPatch((0.04, 0.04), 0.92, 0.92, boxstyle="round,pad=0,rounding_size=0.18",
                                      transform=fig.transFigure, facecolor="white", edgecolor="#D0D5DD",
                                      linewidth=6, zorder=-1))
    ax = fig.add_axes((0.1, 0.1, 0.8, 0.8))
    areas = list(geo.schemes["kisterseg"].areas)
    for a in areas:
        x, y = a.label
        k = (0 if x < 12.45 else 1) if y > 47.0 else (2 if x < 13.3 else 3)
        ax.add_patch(PathPatch(_path(a.polygons), facecolor=COLORS[k], edgecolor=COLORS[k], linewidth=1.5))
    for d in geo.districts_coarse:
        ax.add_patch(PathPatch(_path(d.polygons), facecolor=COLORS[1], edgecolor=COLORS[1], linewidth=1.5))
    _fit(ax, areas, pad=0.02)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, transparent=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
