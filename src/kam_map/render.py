"""Draw the territory maps with matplotlib.

The same Figure is shown in the app and saved to disk, so what the user sees
is what they get. Artists marked as "preview only" (change highlights, the
selected area) are hidden while saving.
"""

from __future__ import annotations

import math
import textwrap
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

import matplotlib

matplotlib.use("Agg", force=False)
from matplotlib import font_manager  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402

from .geodata import Area, GeoData  # noqa: E402
from .i18n import tr  # noqa: E402
from .settings import MapStyle  # noqa: E402

FONT = "Montserrat"
NO_KAM_COLOR = "#D9D9D9"
WATER = "#AEDCF5"
FIG_W, FIG_H, BASE_DPI = 15.36, 10.24, 100
EXPORT_FORMATS = ("png", "jpg", "pdf", "svg")

_fonts_ready = False


def _ensure_fonts() -> None:
    global _fonts_ready
    if _fonts_ready:
        return
    for f in resources.files("kam_map").joinpath("fonts").iterdir():
        if f.name.endswith(".ttf"):
            with resources.as_file(f) as p:
                font_manager.fontManager.addfont(str(p))
    _fonts_ready = True


@dataclass
class LegendEntry:
    kam: str
    name: str  # what is printed (display name)
    color: str
    body: str


@dataclass
class MapSpec:
    which: str  # "budapest" | "hungary"
    areas: list[Area]
    districts: list[Area]  # Budapest districts (also drawn as an inset on the national map)
    assignment: dict[str, str]  # area id -> KAM
    legend: list[LegendEntry]
    style: MapStyle
    language: str = "hu"
    changed: set[str] = field(default_factory=set)  # preview: areas changed by hand
    filled: set[str] = field(default_factory=set)  # preview: not in the file, filled from a neighbour
    selected: str | None = None  # preview: area under the edit popup


@dataclass
class RenderedMap:
    figure: Figure
    patches: dict[str, PathPatch]  # area id -> patch (for clicking)
    text_artists: list  # one per MapStyle.texts entry, same order
    legend_artists: dict[str, list]  # KAM -> artists (for clicking the legend)
    preview_only: list


def _path(polygons) -> MplPath:
    verts, codes = [], []
    for poly in polygons:
        for ring in poly:
            verts.extend(ring)
            codes.extend([MplPath.MOVETO] + [MplPath.LINETO] * (len(ring) - 2) + [MplPath.CLOSEPOLY])
    return MplPath(verts, codes)


def _bounds(areas: list[Area]):
    xs = [x for a in areas for poly in a.polygons for x, _ in poly[0]]
    ys = [y for a in areas for poly in a.polygons for _, y in poly[0]]
    return min(xs), min(ys), max(xs), max(ys)


def _draw_areas(ax, areas, assignment, colors, lw):
    patches = {}
    for a in areas:
        kam = assignment.get(a.id)
        p = PathPatch(_path(a.polygons), facecolor=colors.get(kam, NO_KAM_COLOR), edgecolor="white",
                      linewidth=lw, joinstyle="round", zorder=2)
        ax.add_patch(p)
        patches[a.id] = p
    return patches


def _draw_lines(ax, lines, **kw):
    for line in lines:
        xs, ys = zip(*line, strict=True)
        ax.plot(xs, ys, solid_capstyle="round", solid_joinstyle="round", **kw)


def _fit(ax, areas, pad=0.01):
    x0, y0, x1, y1 = _bounds(areas)
    dx, dy = (x1 - x0) * pad, (y1 - y0) * pad
    ax.set_xlim(x0 - dx, x1 + dx)
    ax.set_ylim(y0 - dy, y1 + dy)
    ax.set_aspect("equal")
    ax.set_axis_off()


def default_title(which: str, language: str) -> str:
    return tr("map.title.budapest" if which == "budapest" else "map.title.hungary", language)


def legend_body(which: str, kam: str, assignment: dict[str, str], areas: list[Area],
                districts: list[Area], language: str) -> str:
    if which == "budapest":
        ds = sorted((a for a in districts if assignment.get(a.id) == kam), key=lambda a: a.district or 0)
        return ", ".join(a.short for a in ds) or tr("legend.none", language)
    n_regions = sum(1 for a in areas if not a.is_district and assignment.get(a.id) == kam)
    n_bp = sum(1 for a in districts if assignment.get(a.id) == kam)
    parts = []
    if n_regions:
        parts.append(tr("legend.regions", language, n=n_regions))
    if n_bp:
        parts.append(tr("legend.districts", language, n=n_bp))
    return " + ".join(parts) or tr("legend.none", language)


def _legend(fig, entries: list[LegendEntry], rect, show_grey: bool, language: str, legend_artists):
    """Rounded box with one block per KAM. rect = (x, y, w, h) in figure fractions (max size)."""
    x, y, w, h = rect
    px_h = FIG_H * BASE_DPI
    n = max(1, len(entries))
    scale = 1.0 if n <= 3 else max(0.55, 3.4 / (n + 0.4))
    name_fs, body_fs = 26 * scale, 16 * scale
    wrap = int(24 / max(scale, 0.7))
    line_h = body_fs * 1.75  # points -> pixels at 100 dpi, with linespacing 1.25
    blocks = []
    for e in entries:
        body = textwrap.fill(e.body, wrap) if e.body else ""
        lines = body.count("\n") + 1 if body else 0
        blocks.append((e, body, 60 * scale + lines * line_h + 22 * scale))
    grey_h = 44 * scale if show_grey else 0
    total = sum(b[2] for b in blocks) + grey_h + 24 * scale
    max_px = h * px_h
    if total > max_px:  # shrink everything to fit
        k = max_px / total
        name_fs, body_fs, line_h = name_fs * k, body_fs * k, line_h * k
        blocks = [(e, b, hh * k) for e, b, hh in blocks]
        grey_h *= k
        scale *= k
        total = max_px
    top = (y + h / 2) * px_h + total / 2
    box = FancyBboxPatch((x, top / px_h - total / px_h), w, total / px_h,
                         boxstyle=f"round,pad=0,rounding_size={0.012}", transform=fig.transFigure,
                         facecolor="white", edgecolor="#8A8A8A", linewidth=2, zorder=10)
    fig.patches.append(box)
    cur = top - 18 * scale
    sw_w, sw_h = 0.052, 44 * scale / px_h
    for i, (e, body, bh) in enumerate(blocks):
        arts = []
        sw = FancyBboxPatch((x + 0.022, cur / px_h - sw_h), sw_w, sw_h, transform=fig.transFigure,
                            boxstyle="round,pad=0,rounding_size=0.006", facecolor=e.color,
                            edgecolor="none", zorder=11)
        fig.patches.append(sw)
        arts.append(sw)
        arts.append(fig.text(x + 0.022 + sw_w + 0.018, cur / px_h - sw_h / 2, e.name, fontsize=name_fs,
                             fontweight="heavy", family=FONT, va="center", ha="left", color="#111111",
                             zorder=12))
        if body:
            arts.append(fig.text(x + 0.022 + sw_w + 0.018, (cur - 52 * scale) / px_h - 0.004, body,
                                 fontsize=body_fs, fontweight="semibold", family=FONT, va="top",
                                 ha="left", color="#222222", linespacing=1.25, zorder=12))
        legend_artists[e.kam] = arts
        cur -= bh
        if i < len(blocks) - 1 or show_grey:
            fig.add_artist(Line2D([x + 0.02, x + w - 0.02], [(cur + 10 * scale) / px_h] * 2,
                                                   transform=fig.transFigure, color="#D0D0D0", lw=1.2,
                                                   zorder=11))
    if show_grey:
        g = FancyBboxPatch((x + 0.022, (cur - 6 * scale) / px_h - 22 * scale / px_h), sw_w * 0.6,
                           22 * scale / px_h, transform=fig.transFigure, facecolor=NO_KAM_COLOR,
                           boxstyle="round,pad=0,rounding_size=0.004", edgecolor="none", zorder=11)
        fig.patches.append(g)
        fig.text(x + 0.022 + sw_w * 0.6 + 0.014, (cur - 6 * scale) / px_h - 11 * scale / px_h,
                 tr("legend.no_kam", language), fontsize=body_fs * 0.95, fontweight="semibold", family=FONT,
                 va="center", ha="left", color="#555555", zorder=12)


def render(spec: MapSpec, geo: GeoData) -> RenderedMap:
    _ensure_fonts()
    fig = Figure(figsize=(FIG_W, FIG_H), dpi=BASE_DPI, facecolor="white")
    style, lang = spec.style, spec.language
    colors = {e.kam: e.color for e in spec.legend}
    title = style.title or default_title(spec.which, lang)
    fig.text(0.5, 0.952, title, ha="center", va="center", fontsize=44 if spec.which == "budapest" else 38,
             fontweight="heavy", family=FONT, color="#111111")
    top = 0.89
    if style.subtitle:
        fig.text(0.5, 0.895, style.subtitle, ha="center", va="center", fontsize=24, fontweight="semibold",
                 family=FONT, color="#222222")
        top = 0.85
    bottom = 0.07 if style.footer else 0.035
    if style.footer:
        fig.text(0.5, 0.04, style.footer, ha="center", va="center", fontsize=22, fontweight="bold",
                 family=FONT, color="#111111")
    fig.text(0.995, 0.006, geo.attribution.split(";")[0] + " · KSH", ha="right", va="bottom", fontsize=7,
             family=FONT, fontweight="medium", color="#9A9A9A")

    preview_only = []
    legend_artists: dict[str, list] = {}
    if spec.which == "budapest":
        ax = fig.add_axes((0.02, bottom, 0.64, top - bottom))
        patches = _draw_areas(ax, spec.districts, spec.assignment, colors, lw=2.2)
        _fit(ax, spec.districts)
        if style.show_water:
            for r in geo.budapest_rivers:
                _draw_lines(ax, r["lines"], color=WATER, lw=13 if r["main"] else 6, zorder=3)
            _river_label(ax, geo)
        if style.show_labels:
            for a in spec.districts:
                size = _poly_size(a)
                fs = 22 if size > 0.035 else (17 if size > 0.02 else 12)
                ax.text(a.label[0], a.label[1], a.short, ha="center", va="center", fontsize=fs,
                        fontweight="heavy", family=FONT, color="white", zorder=5)
        legend_rect = (0.685, 0.14, 0.295, 0.72)
        greys = any(a.id not in spec.assignment for a in spec.districts)
    else:
        ax = fig.add_axes((0.01, bottom, 0.70, top - bottom))
        ax.set_anchor("S")  # sit low, the Budapest inset goes into the free space top left
        outer = [a for a in spec.areas if not a.is_district]
        patches = _draw_areas(ax, outer, spec.assignment, colors, lw=0.8)
        patches.update(_draw_areas(ax, spec.districts, spec.assignment, colors, lw=0.25))
        _fit(ax, outer + spec.districts)
        if style.show_counties:
            for c in geo.counties:
                for poly in c["polygons"]:
                    _draw_lines(ax, [poly[0]], color="#3A3A3A", lw=1.1, alpha=0.6, zorder=4)
        if style.show_water:
            for r in geo.rivers:
                _draw_lines(ax, r["lines"], color="#8FCFF0", lw=3.0 if r["main"] else 1.4, zorder=5)
            for lake in geo.lakes:
                ax.add_patch(PathPatch(_path(lake["polygons"]), facecolor="#8FCFF0", edgecolor="none",
                                       zorder=5))
        if style.show_labels:
            for a in outer:
                ax.text(a.label[0], a.label[1], a.short, ha="center", va="center", fontsize=5.4,
                        fontweight="bold", family=FONT, color="white", zorder=6)
        # Budapest inset, top left
        iax = fig.add_axes((0.025, 0.665, 0.16, 0.19))
        inset = _draw_areas(iax, spec.districts, spec.assignment, colors, lw=0.7)
        for k, p in inset.items():
            patches[k + "#inset"] = p
        _fit(iax, spec.districts)
        iax.set_title("Budapest", fontsize=14, fontweight="heavy", family=FONT)
        legend_rect = (0.725, 0.12, 0.265, 0.74)
        greys = any(a.id not in spec.assignment for a in outer + spec.districts)

    _legend(fig, spec.legend, legend_rect, greys, lang, legend_artists)

    # Preview-only highlights
    for area_id in spec.filled - spec.changed:
        p = patches.get(area_id)
        if p is not None:
            hl = PathPatch(p.get_path(), facecolor="none", edgecolor="#1B1F24", linewidth=1.3,
                           linestyle=(0, (1, 1.6)), zorder=7)
            p.axes.add_patch(hl)
            preview_only.append(hl)
    for area_id in spec.changed | ({spec.selected} if spec.selected else set()):
        for key in (area_id, area_id + "#inset"):
            p = patches.get(key)
            if p is None:
                continue
            sel = area_id == spec.selected
            hl = PathPatch(p.get_path(), facecolor="none", edgecolor="#FFD400" if sel else "#E0006B",
                           linewidth=4 if sel else 2.6, linestyle="-" if sel else (0, (3, 2)), zorder=8)
            p.axes.add_patch(hl)
            preview_only.append(hl)

    text_artists = []
    for t in style.texts:
        text_artists.append(fig.text(t.x, t.y, t.text, ha="center", va="center", fontsize=t.size,
                                     fontweight="heavy" if t.bold else "medium", family=FONT, color=t.color,
                                     zorder=20))
    return RenderedMap(fig, patches, text_artists, legend_artists, preview_only)


def _poly_size(a: Area) -> float:
    ring = max((p[0] for p in a.polygons), key=len)
    xs = [x for x, _ in ring]
    ys = [y for _, y in ring]
    return min(max(xs) - min(xs), max(ys) - min(ys))


def _river_label(ax, geo: GeoData) -> None:
    main = next((r for r in geo.budapest_rivers if r["main"]), None)
    if not main:
        return
    ys = [y for line in main["lines"] for _, y in line]
    target = max(ys) - 0.16 * (max(ys) - min(ys))
    line, i = min(((ln, j) for ln in main["lines"] for j in range(len(ln))),
                  key=lambda t: abs(t[0][t[1]][1] - target))
    (x0, y0), (x1, y1) = line[max(i - 3, 0)], line[min(i + 3, len(line) - 1)]
    angle = math.degrees(math.atan2(y1 - y0, x1 - x0))
    if angle > 90:
        angle -= 180
    if angle < -90:
        angle += 180
    ax.text(line[i][0], line[i][1], "Duna", rotation=angle, ha="center", va="center", fontsize=13,
            fontweight="bold", family=FONT, color="#1C5D99", style="italic", zorder=4, rotation_mode="anchor")


def save(rendered: RenderedMap, path: str | Path, fmt: str, scale: int = 2) -> Path:
    path = Path(path)
    if fmt not in EXPORT_FORMATS:
        raise ValueError(fmt)
    for a in rendered.preview_only:
        a.set_visible(False)
    try:
        kwargs = {"format": "jpeg" if fmt == "jpg" else fmt, "dpi": BASE_DPI * scale, "facecolor": "white"}
        if fmt == "jpg":
            kwargs["pil_kwargs"] = {"quality": 95}
        rendered.figure.savefig(path, **kwargs)
    finally:
        for a in rendered.preview_only:
            a.set_visible(True)
    return path
