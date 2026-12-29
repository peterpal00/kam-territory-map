"""Check the output of ``<program> --e2e examples/example_territories.xlsx <folder>``.

Usage:  python tests/e2e/verify.py <folder>      (needs only Pillow)

Checks, independently of the app's own code:
1. the app read the right sheet and columns and reported the planted mistakes;
2. every area on the saved maps has the colour of the KAM the example file gives it
   (grey where the file has no row), measured on the pixels of the probe pictures;
3. the saved PNG and PDF files are real and full size;
4. the saved maps look like the reference pictures in docs/images (a few % of pixels may differ);
5. the window screenshots are real pictures, not empty frames.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = json.loads((ROOT / "tests" / "e2e" / "example_expected.json").read_text(encoding="utf-8"))
NO_KAM = "#D9D9D9"
REFERENCE = {"budapest": ROOT / "docs" / "images" / "en_result_budapest.png",
             "hungary": ROOT / "docs" / "images" / "en_result_hungary.png"}


def rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def close(a, b, tol=3) -> bool:
    return all(abs(x - y) <= tol for x, y in zip(a[:3], b[:3], strict=True))


def check(folder: Path) -> list[str]:
    errors: list[str] = []
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    res = manifest["result"]
    for key in ("sheet", "region_column", "kam_column", "scheme", "issues"):
        want = EXPECTED[key]
        got = res[key if key != "issues" else "issues"]
        if got != want:
            errors.append(f"{key}: expected {want!r}, got {got!r}")

    want_version = os.environ.get("KAM_EXPECTED_VERSION")  # set by the release workflow
    if want_version and manifest.get("version_label") != want_version:
        errors.append(f"the program says it is {manifest.get('version_label')!r}, expected {want_version!r}")
    if manifest.get("version_label", "") not in manifest.get("window_title", ""):
        errors.append("the window title does not show the version")

    colors = manifest["kam_colors"]
    if len(set(colors.values())) != len(colors):
        errors.append(f"two KAMs share a colour: {colors}")
    checked = 0
    for which, m in manifest["maps"].items():
        img = Image.open(folder / m["probe"]).convert("RGB")
        for p in m["probes"]:
            if p["id"] not in EXPECTED["areas"]:
                errors.append(f"{which}: unexpected area {p['id']} {p['name']}")
                continue
            kam = EXPECTED["areas"][p["id"]]
            want = rgb(NO_KAM if kam is None else colors[kam])
            got = img.getpixel((p["x"], p["y"]))
            checked += 1
            if not close(got, want):
                errors.append(f"{which}: {p['name']} should be {kam or 'grey'} {want}, pixel is {got}")
        png = Image.open(folder / m["files"]["png"])
        if png.size != (1536, 1024):
            errors.append(f"{which}.png has size {png.size}")
        if not (folder / m["files"]["pdf"]).read_bytes().startswith(b"%PDF"):
            errors.append(f"{which}.pdf is not a PDF")
        ref = Image.open(REFERENCE[which]).convert("RGB")
        diff = ImageChops.difference(ref, png.convert("RGB")).convert("L").point(lambda v: 255 if v > 48 else 0)
        share = sum(diff.histogram()[255:]) / (diff.width * diff.height)
        if share > 0.03:
            errors.append(f"{which}.png differs from the reference in {share:.1%} of the pixels")
        print(f"{which}: {len(m['probes'])} areas checked, {share:.2%} pixels differ from the reference")
    expected_probes = len(EXPECTED["areas"])
    if checked != expected_probes:
        errors.append(f"checked {checked} areas, expected {expected_probes}")

    for shot in sorted(folder.glob("screen_*.png")):
        im = Image.open(shot).convert("RGB")
        n_colors = len(im.getcolors(maxcolors=1 << 20) or [])
        if im.width < 1000 or im.height < 700 or n_colors < 50:
            errors.append(f"{shot.name} looks empty ({im.size}, {n_colors} colours)")
    if len(list(folder.glob("screen_*.png"))) != 4:
        errors.append("expected 4 window screenshots")
    return errors


def main() -> int:
    folder = Path(sys.argv[1])
    errors = check(folder)
    for e in errors:
        print("FAIL", e)
    print("E2E OK" if not errors else f"E2E FAILED ({len(errors)} problems)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
