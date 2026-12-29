import json

from kam_map import settings
from kam_map.settings import Settings, TextBox


def test_defaults_when_no_file(isolated_settings):
    s = settings.load()
    assert s == Settings()
    assert s.language == "hu"


def test_round_trip(isolated_settings):
    s = Settings(language="en", region_column="Region X", kam_column="Owner")
    s.colors["anna"] = "#123456"
    s.aliases["szegedd"] = "kisterseg:3601"
    s.budapest.title = "My title"
    s.budapest.texts.append(TextBox("Hello", 0.2, 0.3, 20, "#ff0000", False))
    s.add_recent("/a.xlsx")
    settings.save(s)
    assert settings.settings_path().parent == isolated_settings
    assert settings.load() == s


def test_broken_file_is_moved_aside(isolated_settings):
    isolated_settings.mkdir(parents=True)
    settings.settings_path().write_text("{ not json", encoding="utf-8")
    assert settings.load() == Settings()
    assert (isolated_settings / "settings.broken.json").exists()


def test_unknown_and_wrong_values_are_ignored(isolated_settings):
    isolated_settings.mkdir(parents=True)
    settings.settings_path().write_text(json.dumps({
        "language": "de", "export_scale": 9, "export_format": "bmp", "scheme": "xyz",
        "colors": "not a dict", "future_option": 1, "kam_column": 5,
        "hungary": {"title": "T", "texts": [{"text": "a", "x": 0.1, "y": 0.2}, {"bad": 1}], "new": 1},
    }), encoding="utf-8")
    s = settings.load()
    assert (s.language, s.export_scale, s.export_format, s.scheme) == ("hu", 2, "png", "auto")
    assert s.colors == {} and s.kam_column == ""
    assert s.hungary.title == "T" and [t.text for t in s.hungary.texts] == ["a"]
    assert s.hungary.show_labels is False  # default kept


def test_recent_files_are_unique_and_short():
    s = Settings()
    for i in range(8):
        s.add_recent(f"/f{i}.xlsx")
    s.add_recent("/f3.xlsx")
    assert s.recent_files[0] == "/f3.xlsx" and len(s.recent_files) == 5
    assert len(set(s.recent_files)) == 5
