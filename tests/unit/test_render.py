import re
from pathlib import Path

import pytest
from PIL import Image

from kam_map import i18n, render
from kam_map.settings import MapStyle, TextBox


def spec(geo, which="budapest", kams=3, **kw):
    names = [f"Person {i}" for i in range(kams)]
    districts = list(geo.districts if which == "budapest" else geo.districts_coarse)
    areas = list(geo.schemes["kisterseg"].areas) + list(geo.districts_coarse)
    assign = {a.id: names[i % kams] for i, a in enumerate(areas if which == "hungary" else districts)}
    legend = [render.LegendEntry(n, n, f"#{(i * 40) % 256:02x}5599", "I., II., III.") for i, n in enumerate(names)]
    return render.MapSpec(which, areas, districts, assign, legend, kw.pop("style", MapStyle()), **kw)


@pytest.mark.parametrize("which", ["budapest", "hungary"])
@pytest.mark.parametrize("fmt", render.EXPORT_FORMATS)
def test_save_every_format(tmp_path, geo, which, fmt):
    out = render.save(render.render(spec(geo, which), geo), tmp_path / f"m.{fmt}", fmt, 1)
    data = out.read_bytes()
    assert len(data) > 5000
    magic = {"png": b"\x89PNG", "jpg": b"\xff\xd8", "pdf": b"%PDF", "svg": b"<?xml"}[fmt]
    assert data.startswith(magic)


@pytest.mark.parametrize("scale", [1, 2, 3])
def test_png_size(tmp_path, geo, scale):
    out = render.save(render.render(spec(geo), geo), tmp_path / "m.png", "png", scale)
    assert Image.open(out).size == (1536 * scale, 1024 * scale)


def test_preview_highlights_are_not_saved(tmp_path, geo):
    plain = render.save(render.render(spec(geo), geo), tmp_path / "a.png", "png", 1)
    rendered = render.render(spec(geo, changed={"bp:17"}, selected="bp:10"), geo)
    assert len(rendered.preview_only) == 2
    marked = render.save(rendered, tmp_path / "b.png", "png", 1)
    assert Image.open(plain).tobytes() == Image.open(marked).tobytes()
    assert all(a.get_visible() for a in rendered.preview_only)  # still shown in the app


def test_texts_and_titles(geo):
    style = MapStyle(title="Custom title", subtitle="Sub", footer="Foot",
                     texts=[TextBox("Note", 0.5, 0.1, 20, "#ff0000")])
    r = render.render(spec(geo, style=style), geo)
    texts = [t.get_text() for t in r.figure.texts]
    assert {"Custom title", "Sub", "Foot", "Note"} <= set(texts)
    assert [t.get_text() for t in r.text_artists] == ["Note"]


def test_default_title_follows_language(geo):
    for lang, title in (("hu", "Budapest – KAM-területek"), ("en", "Budapest – KAM territories")):
        r = render.render(spec(geo, language=lang), geo)
        assert title in [t.get_text() for t in r.figure.texts]


def test_toggles_remove_layers(geo):
    full = render.render(spec(geo, "hungary", style=MapStyle(show_labels=True)), geo)
    bare = render.render(spec(geo, "hungary", style=MapStyle(show_labels=False, show_water=False,
                                                              show_counties=False)), geo)
    assert len(full.figure.axes[0].texts) > 150 and len(bare.figure.axes[0].texts) == 0
    assert len(bare.figure.axes[0].lines) == 0 < len(full.figure.axes[0].lines)


def test_many_people_still_fit(tmp_path, geo):
    r = render.render(spec(geo, "hungary", kams=12), geo)
    assert len(r.legend_artists) == 12
    render.save(r, tmp_path / "m.png", "png", 1)
    for arts in r.legend_artists.values():
        for a in arts:
            bb = a.get_window_extent()
            assert bb.y0 >= 0 and bb.y1 <= r.figure.bbox.height


def test_every_area_is_clickable(geo):
    r = render.render(spec(geo, "hungary"), geo)
    ids = {a.id for a in geo.schemes["kisterseg"].areas} | {d.id for d in geo.districts}
    assert ids <= set(r.patches)


def test_legend_body(geo):
    assign = {"bp:2": "A", "bp:1": "A", "bp:10": "B"}
    assert render.legend_body("budapest", "A", assign, [], list(geo.districts), "hu") == "I., II."
    areas = list(geo.schemes["kisterseg"].areas[:3])
    assign.update({a.id: "A" for a in areas})
    assert render.legend_body("hungary", "A", assign, areas, list(geo.districts), "en") == \
        "3 small regions + 2 Budapest districts"
    assert render.legend_body("hungary", "C", assign, areas, list(geo.districts), "en") == "—"


def test_every_text_has_both_languages():
    src = Path(render.__file__).parent
    used = set()
    for p in src.rglob("*.py"):
        used |= set(re.findall(r"""tr\(\s*["']([a-z0-9_.]+)["']""", p.read_text(encoding="utf-8")))
    used = {k for k in used if not k.endswith(".")}
    assert used - set(i18n.TEXTS) == set()
    for key, (en, hu) in i18n.TEXTS.items():
        assert en and hu, key
        assert set(re.findall(r"{\w+}", en)) == set(re.findall(r"{\w+}", hu)), key
