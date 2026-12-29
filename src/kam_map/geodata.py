"""Bundled map data: Budapest districts, small regions, counties, water."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import resources

from .names import name_variants

Ring = list[list[float]]
Polygon = list[Ring]  # exterior ring first, then holes


@dataclass(frozen=True)
class Area:
    """One colourable area on a map: a Budapest district or a small region."""

    id: str
    name: str  # official name, e.g. "Bajai" or "XI. kerület"
    short: str  # what is printed on the map, e.g. "Bajai" or "XI."
    seat: str
    county: str
    label: tuple[float, float]
    polygons: tuple = field(repr=False, compare=False)
    keys: frozenset[str] = field(repr=False, compare=False, default=frozenset())
    district: int | None = None
    neighbours: tuple[str, ...] = field(repr=False, compare=False, default=())

    @property
    def is_district(self) -> bool:
        return self.district is not None


@dataclass(frozen=True)
class Scheme:
    """A way of dividing Hungary outside Budapest (kistérség or járás)."""

    key: str
    label_en: str
    label_hu: str
    areas: tuple[Area, ...]


@dataclass(frozen=True)
class GeoData:
    schemes: dict[str, Scheme]
    districts: tuple[Area, ...]  # fine geometry, for the Budapest map
    districts_coarse: tuple[Area, ...]  # same ids, simpler geometry, for the national map
    budapest_outline: tuple
    budapest_rivers: tuple
    counties: tuple
    country: tuple
    rivers: tuple
    lakes: tuple
    attribution: str

    def area(self, area_id: str) -> Area:
        return self._index()[area_id]

    def _index(self) -> dict[str, Area]:
        idx = getattr(self, "_idx", None)
        if idx is None:
            idx = {a.id: a for a in self.districts}
            for s in self.schemes.values():
                idx.update({a.id: a for a in s.areas})
            object.__setattr__(self, "_idx", idx)
        return idx


def _area_from_unit(u: dict) -> Area:
    name = u["name"]
    return Area(
        id=u["id"], name=name, short=name, seat=u["seat"], county=u["county"],
        label=tuple(u["label"]), polygons=tuple(u["polygons"]),
        keys=frozenset(name_variants(name, u["seat"])),
        neighbours=tuple(u.get("neighbours", ())),
    )


@lru_cache(maxsize=1)
def load() -> GeoData:
    raw = json.loads(resources.files("kam_map").joinpath("data/geo.json").read_text(encoding="utf-8"))
    schemes = {
        key: Scheme(key, s["label_en"], s["label_hu"], tuple(_area_from_unit(u) for u in s["units"]))
        for key, s in raw["schemes"].items()
    }
    fine, coarse = [], []
    for d in raw["budapest"]["districts"]:
        common = dict(id=d["id"], name=d["name"], short=d["roman"] + ".", seat="Budapest",
                      county="Budapest", district=d["number"])
        fine.append(Area(label=tuple(d["label"]), polygons=tuple(d["polygons"]), **common))
        coarse.append(Area(label=tuple(d["label_coarse"]), polygons=tuple(d["polygons_coarse"]), **common))
    return GeoData(
        schemes=schemes,
        districts=tuple(fine),
        districts_coarse=tuple(coarse),
        budapest_outline=tuple(raw["budapest"]["outline"]),
        budapest_rivers=tuple(raw["budapest"]["rivers"]),
        counties=tuple(raw["counties"]),
        country=tuple(raw["country"]),
        rivers=tuple(raw["rivers"]),
        lakes=tuple(raw["lakes"]),
        attribution=raw["attribution"],
    )
