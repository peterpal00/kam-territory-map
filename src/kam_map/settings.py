"""User settings, saved as JSON so the next start looks the same.

Location (from platformdirs):
* Windows: %APPDATA%\\KAM Territory Map\\settings.json
* macOS:   ~/Library/Application Support/KAM Territory Map/settings.json

A broken or unreadable file is moved aside and the defaults are used, so a
bad file can never stop the app from starting.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from platformdirs import user_config_dir

APP_NAME = "KAM Territory Map"
SETTINGS_ENV = "KAM_MAP_SETTINGS_DIR"  # tests and portable use


@dataclass
class TextBox:
    """Extra text the user placed on a map (figure coordinates 0..1)."""

    text: str
    x: float
    y: float
    size: float = 18.0
    color: str = "#111111"
    bold: bool = True


@dataclass
class MapStyle:
    title: str = ""  # "" = default title in the current language
    subtitle: str = ""
    footer: str = ""
    show_labels: bool = True
    show_water: bool = True
    show_counties: bool = True
    texts: list[TextBox] = field(default_factory=list)


@dataclass
class Settings:
    language: str = "hu"
    region_column: str = ""
    kam_column: str = ""
    scheme: str = "auto"  # auto | kisterseg | jaras
    colors: dict[str, str] = field(default_factory=dict)  # folded KAM name -> colour
    display_names: dict[str, str] = field(default_factory=dict)  # KAM -> name shown in the legend
    legend_texts: dict[str, str] = field(default_factory=dict)  # "<map>|<KAM>" -> custom legend line
    aliases: dict[str, str] = field(default_factory=dict)  # value in file -> area id
    area_links: dict[str, str] = field(default_factory=dict)  # grey area id -> area id it follows ("" = grey)
    fill_mode: str = "official"  # official: missing areas stay grey | neighbour: filled from a neighbour
    budapest: MapStyle = field(default_factory=lambda: MapStyle(show_labels=True))
    hungary: MapStyle = field(default_factory=lambda: MapStyle(show_labels=False))
    export_format: str = "png"
    export_scale: int = 2
    last_dir: str = ""
    recent_files: list[str] = field(default_factory=list)

    def style(self, which: str) -> MapStyle:
        return self.budapest if which == "budapest" else self.hungary

    def add_recent(self, path: str) -> None:
        self.recent_files = [path] + [p for p in self.recent_files if p != path]
        self.recent_files = self.recent_files[:5]


def settings_dir() -> Path:
    override = os.environ.get(SETTINGS_ENV)
    return Path(override) if override else Path(user_config_dir(APP_NAME, appauthor=False))


def settings_path() -> Path:
    return settings_dir() / "settings.json"


def _style_from(d: dict, default: MapStyle) -> MapStyle:
    known = {f.name for f in fields(MapStyle)}
    values = {k: v for k, v in d.items() if k in known and k != "texts"}
    style = MapStyle(**{**asdict(default), **values, "texts": []})
    for t in d.get("texts", []):
        try:
            style.texts.append(TextBox(**{k: t[k] for k in t if k in TextBox.__dataclass_fields__}))
        except TypeError:
            continue
    return style


def from_dict(d: dict) -> Settings:
    base = Settings()
    known = {f.name for f in fields(Settings)}
    kwargs = {}
    for k, v in d.items():
        if k not in known:
            continue
        default = getattr(base, k)
        if k in ("budapest", "hungary"):
            if isinstance(v, dict):
                kwargs[k] = _style_from(v, default)
        elif type(v) is type(default):
            kwargs[k] = v
    s = Settings(**kwargs)
    if s.language not in ("hu", "en"):
        s.language = "hu"
    if s.scheme not in ("auto", "kisterseg", "jaras"):
        s.scheme = "auto"
    if s.fill_mode not in ("official", "neighbour"):
        s.fill_mode = "official"
    if s.export_format not in ("png", "jpg", "pdf", "svg"):
        s.export_format = "png"
    if s.export_scale not in (1, 2, 3):
        s.export_scale = 2
    return s


def load() -> Settings:
    path = settings_path()
    if not path.exists():
        return Settings()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("not an object")
        return from_dict(data)
    except (OSError, ValueError):
        try:
            path.replace(path.with_suffix(".broken.json"))
        except OSError:
            pass
        return Settings()


def save(s: Settings) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(s), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
