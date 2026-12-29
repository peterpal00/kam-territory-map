"""Draw the simplified installation pictures used in the README (docs/images/install_*.png).

They are drawings, not real screenshots: the wording follows the official
Microsoft and Apple messages, but the look differs between system versions.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from kam_map.render import FONT, _ensure_fonts  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "docs" / "images"
RED = "#E0006B"


def canvas(w=8.0, h=4.6, bg="#F2F3F5"):
    _ensure_fonts()
    fig = Figure(figsize=(w, h), dpi=110, facecolor=bg)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.set_axis_off()
    return fig, ax


def box(ax, x, y, w, h, fc, ec="none", r=0.12, lw=1.5, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z))


def text(ax, x, y, s, size=12, weight="semibold", color="#1B1F24", ha="left", va="center", z=5, **kw):
    ax.text(x, y, s, fontsize=size, fontweight=weight, color=color, ha=ha, va=va, family=FONT, zorder=z, **kw)


def button(ax, x, y, w, h, label, fc="#FFFFFF", color="#1B1F24", highlight=False):
    box(ax, x, y, w, h, fc, ec="#B9BEC7", r=0.08, z=3)
    text(ax, x + w / 2, y + h / 2, label, 11, "bold", color, ha="center")
    if highlight:
        box(ax, x - 0.08, y - 0.08, w + 0.16, h + 0.16, "none", ec=RED, r=0.12, lw=3.5, z=6)


def arrow(ax, x0, y0, x1, y1, label=""):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=26, lw=3.5, color=RED,
                                 zorder=7))
    if label:
        text(ax, x0, y0 - 0.28, label, 13, "heavy", RED, ha="center", z=8,
             bbox={"boxstyle": "round,pad=0.35", "fc": "white", "ec": RED, "lw": 2})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"install_{name}.png")
    print("wrote", name)


def windows_smartscreen():
    for step in (1, 2):
        fig, ax = canvas()
        box(ax, 0.4, 0.35, 7.2, 3.9, "#0067B8", r=0.05)
        text(ax, 0.8, 3.75, "Windows protected your PC", 20, "bold", "white")
        text(ax, 0.8, 3.15, "Microsoft Defender SmartScreen prevented an unrecognized app from", 10.5,
             "medium", "white")
        text(ax, 0.8, 2.85, "starting. Running this app might put your PC at risk.", 10.5, "medium", "white")
        if step == 1:
            ax.text(0.8, 2.35, "More info", fontsize=11.5, fontweight="bold", color="white", family=FONT,
                    va="center")
            ax.plot([0.8, 1.72], [2.22, 2.22], color="white", lw=1.2)
            box(ax, 0.66, 2.08, 1.2, 0.55, "none", ec=RED, r=0.08, lw=3.5, z=6)
            arrow(ax, 3.4, 1.5, 1.95, 2.2, "1. Click “More info”")
            button(ax, 6.05, 0.65, 1.25, 0.5, "Don't run", "#0067B8", "white")
        else:
            text(ax, 0.8, 2.35, "App:          KAM-Territory-Map-Windows.exe", 10.5, "medium", "white")
            text(ax, 0.8, 2.05, "Publisher:  Unknown publisher", 10.5, "medium", "white")
            button(ax, 4.6, 0.65, 1.3, 0.5, "Run anyway", "#0067B8", "white", highlight=True)
            button(ax, 6.05, 0.65, 1.25, 0.5, "Don't run", "#0067B8", "white")
            arrow(ax, 2.6, 1.3, 4.45, 0.92, "2. Click “Run anyway”")
        save(fig, f"windows_{step}")


def mac_blocked():
    fig, ax = canvas(8, 4.6)
    box(ax, 1.6, 0.3, 4.8, 4.0, "white", ec="#D0D5DD", r=0.25)
    box(ax, 3.6, 3.2, 0.8, 0.8, "#E9EDF3", r=0.15)
    text(ax, 4.0, 3.6, "KAM", 13, "heavy", "#0B5CB5", ha="center")
    text(ax, 4.0, 2.75, "“KAM Territory Map” Not Opened", 13.5, "bold", ha="center")
    for i, line in enumerate(["Apple could not verify “KAM Territory Map”", "is free of malware that may harm your",
                              "Mac or compromise your privacy."]):
        text(ax, 4.0, 2.3 - i * 0.28, line, 10, "medium", "#333", ha="center")
    button(ax, 2.0, 0.55, 1.85, 0.5, "Done", "#0A84FF", "white", highlight=True)
    button(ax, 4.15, 0.55, 1.85, 0.5, "Move to Trash")
    arrow(ax, 0.95, 2.2, 1.85, 0.95, "1. Click “Done”")
    save(fig, "mac_1")


def mac_settings():
    fig, ax = canvas(8, 4.6)
    box(ax, 0.3, 0.3, 7.4, 4.0, "white", ec="#D0D5DD", r=0.2)
    box(ax, 0.3, 0.3, 2.0, 4.0, "#EEF0F3", r=0.2)
    for i, item in enumerate(["Wi-Fi", "Bluetooth", "General", "Appearance", "Privacy & Security", "Desktop & Dock"]):
        y = 3.85 - i * 0.45
        if item == "Privacy & Security":
            box(ax, 0.42, y - 0.18, 1.76, 0.36, "#0A84FF", r=0.06, z=2)
            text(ax, 0.55, y, item, 10, "bold", "white")
        else:
            text(ax, 0.55, y, item, 10, "medium", "#333")
    text(ax, 2.6, 3.85, "Privacy & Security", 15, "bold")
    text(ax, 2.6, 3.25, "Security", 12, "bold")
    text(ax, 2.6, 2.8, "Allow applications from", 10, "medium", "#333")
    text(ax, 2.6, 2.2, "“KAM Territory Map” was blocked to protect your Mac.", 10, "semibold")
    button(ax, 5.9, 1.45, 1.5, 0.5, "Open Anyway", highlight=True)
    arrow(ax, 4.0, 1.2, 5.75, 1.6, "2. Click “Open Anyway”")
    text(ax, 0.55, 0.55, "Apple menu  ›  System Settings", 9, "semibold", "#5B6470")
    save(fig, "mac_2")


def mac_confirm():
    fig, ax = canvas(8, 4.0)
    box(ax, 1.6, 0.3, 4.8, 3.4, "white", ec="#D0D5DD", r=0.25)
    text(ax, 4.0, 3.15, "Open “KAM Territory Map”?", 13.5, "bold", ha="center")
    text(ax, 4.0, 2.65, "Enter your Mac login password if asked.", 10, "medium", "#333", ha="center")
    box(ax, 2.2, 1.65, 3.6, 0.45, "#F5F6F8", ec="#C9CED6", r=0.06)
    text(ax, 2.35, 1.87, "••••••••", 12, "bold", "#555")
    button(ax, 2.0, 0.55, 1.85, 0.5, "Cancel")
    button(ax, 4.15, 0.55, 1.85, 0.5, "Open Anyway", "#0A84FF", "white", highlight=True)
    arrow(ax, 7.1, 2.0, 6.15, 0.95, "3. Click again")
    save(fig, "mac_3")


def mac_chip():
    fig, ax = canvas(8, 2.6)
    for i, (title, line, _label, col) in enumerate([
        ("Chip   Apple M2", "→ download Apple Silicon", "Apple Silicon", "#12821F"),
        ("Processor   2,3 GHz Intel Core i5", "→ download Intel", "Intel", "#0B5CB5"),
    ]):
        x = 0.3 + i * 3.9
        box(ax, x, 0.3, 3.5, 2.0, "white", ec="#D0D5DD", r=0.15)
        text(ax, x + 0.25, 1.85, "About This Mac", 11, "bold", "#5B6470")
        text(ax, x + 0.25, 1.35, title, 11.5, "bold")
        text(ax, x + 0.25, 0.75, line, 12, "heavy", col)
    save(fig, "mac_chip")


if __name__ == "__main__":
    windows_smartscreen()
    mac_blocked()
    mac_settings()
    mac_confirm()
    mac_chip()
